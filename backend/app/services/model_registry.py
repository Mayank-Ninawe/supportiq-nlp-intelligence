"""Local-only inference registry for the trained SupportIQ classifiers.

Artifacts are loaded from the repository or explicit environment paths. No model
is downloaded at runtime. The registry is intentionally all-or-nothing for the
`both` selection so the API never silently substitutes a different model.
"""

from __future__ import annotations

import hashlib
import logging
import os
import threading
import time
from pathlib import Path
from typing import Any

logger = logging.getLogger("supportiq.models")
REPO_ROOT = Path(__file__).resolve().parents[3]


class ModelUnavailableError(RuntimeError):
    def __init__(self, unavailable_models: list[str], error_codes: dict[str, str]):
        self.unavailable_models = unavailable_models
        self.error_codes = error_codes
        super().__init__("One or more requested models are unavailable.")


class ModelInferenceError(RuntimeError):
    def __init__(self, model_id: str):
        self.model_id = model_id
        super().__init__(f"Inference failed for {model_id}.")


def _configured_path(env_name: str, default_relative: str) -> Path:
    raw = os.getenv(env_name, "").strip()
    value = Path(raw).expanduser() if raw else Path(default_relative)
    if not value.is_absolute():
        value = REPO_ROOT / value
    return value.resolve()


def _sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _sha256_directory(path: Path) -> str:
    """Fingerprint all files deterministically; used only once during load."""
    digest = hashlib.sha256()
    files = sorted(item for item in path.rglob("*") if item.is_file())
    for item in files:
        relative = item.relative_to(path).as_posix().encode("utf-8")
        digest.update(relative)
        digest.update(b"\0")
        with item.open("rb") as handle:
            for chunk in iter(lambda: handle.read(1024 * 1024), b""):
                digest.update(chunk)
    return digest.hexdigest()


class TfidfPredictor:
    """Adapter for the saved scikit-learn TF-IDF + LogisticRegression pipeline."""

    model_id = "tfidf"
    device = "cpu"

    def __init__(self, estimator: Any, model_version: str):
        if not callable(getattr(estimator, "predict", None)):
            raise TypeError("TF-IDF artifact does not expose predict().")
        self.estimator = estimator
        self.model_version = model_version
        self._lock = threading.RLock()

    def _classes(self) -> list[str]:
        classes = getattr(self.estimator, "classes_", None)
        if classes is None and hasattr(self.estimator, "named_steps"):
            steps = list(self.estimator.named_steps.values())
            if steps:
                classes = getattr(steps[-1], "classes_", None)
        return [str(value) for value in classes] if classes is not None else []

    def predict(self, text: str, top_k: int = 5) -> dict[str, Any]:
        started = time.perf_counter()
        with self._lock:
            try:
                classes = self._classes()
                probabilities: list[float] = []
                if callable(getattr(self.estimator, "predict_proba", None)):
                    raw = self.estimator.predict_proba([text])[0]
                    probabilities = [float(value) for value in raw]
                if classes and len(classes) == len(probabilities):
                    best_index = max(range(len(probabilities)), key=probabilities.__getitem__)
                    predicted = classes[best_index]
                else:
                    predicted = str(self.estimator.predict([text])[0])
            except Exception as exc:  # noqa: BLE001 - sanitized at the API boundary
                logger.warning(
                    "TF-IDF inference failed",
                    extra={"model_id": self.model_id, "error_type": type(exc).__name__},
                )
                raise ModelInferenceError(self.model_id) from exc

        ranked: list[dict[str, Any]] = []
        score: float | None = None
        if classes and len(classes) == len(probabilities):
            ranked = [
                {"intent": classes[index], "score": probabilities[index]}
                for index in sorted(range(len(probabilities)), key=probabilities.__getitem__, reverse=True)[:top_k]
            ]
            score = next((item["score"] for item in ranked if item["intent"] == predicted), None)

        return {
            "model_version": self.model_version,
            "intent": predicted,
            "score": score,
            "score_semantics": "uncalibrated_probability" if score is not None else "unavailable",
            "top_k": ranked,
            "latency_ms": round((time.perf_counter() - started) * 1000, 4),
            "device": self.device,
        }

    @property
    def intents(self) -> list[str]:
        return self._classes()


class DistilBertPredictor:
    """Adapter for the locally fine-tuned DistilBERT sequence classifier."""

    model_id = "distilbert"

    def __init__(
        self,
        tokenizer: Any,
        model: Any,
        torch_module: Any,
        device: Any,
        device_name: str,
        id_to_label: dict[int, str],
        model_version: str,
        max_length: int,
    ):
        if not id_to_label or any(label.startswith("LABEL_") for label in id_to_label.values()):
            raise ValueError("DistilBERT artifact is missing the trained intent label mapping.")
        self.tokenizer = tokenizer
        self.model = model
        self.torch = torch_module
        self.device_obj = device
        self.device = device_name
        self.id_to_label = id_to_label
        self.model_version = model_version
        self.max_length = max_length
        self._lock = threading.RLock()

    def predict(self, text: str, top_k: int = 5) -> dict[str, Any]:
        started = time.perf_counter()
        with self._lock:
            try:
                encoded = self.tokenizer(
                    text,
                    return_tensors="pt",
                    truncation=True,
                    padding=True,
                    max_length=self.max_length,
                )
                encoded = {key: value.to(self.device_obj) for key, value in encoded.items()}
                with self.torch.inference_mode():
                    logits = self.model(**encoded).logits
                    probabilities = self.torch.softmax(logits, dim=-1)[0].detach().cpu().tolist()
            except Exception as exc:  # noqa: BLE001 - sanitized at the API boundary
                logger.warning(
                    "DistilBERT inference failed",
                    extra={"model_id": self.model_id, "error_type": type(exc).__name__},
                )
                raise ModelInferenceError(self.model_id) from exc

        count = len(probabilities)
        if count != len(self.id_to_label):
            raise ModelInferenceError(self.model_id)
        ranked_indices = sorted(range(count), key=lambda index: float(probabilities[index]), reverse=True)[:top_k]
        ranked = [
            {"intent": self.id_to_label[index], "score": float(probabilities[index])}
            for index in ranked_indices
        ]
        best_index = ranked_indices[0]
        return {
            "model_version": self.model_version,
            "intent": self.id_to_label[best_index],
            "score": float(probabilities[best_index]),
            "score_semantics": "uncalibrated_probability",
            "top_k": ranked,
            "latency_ms": round((time.perf_counter() - started) * 1000, 4),
            "device": self.device,
        }

    @property
    def intents(self) -> list[str]:
        return [self.id_to_label[index] for index in sorted(self.id_to_label)]


class ModelRegistry:
    """Thread-safe, lazy loader for the two locally produced model artifacts."""

    MODEL_NAMES = {
        "tfidf": "TF-IDF + Logistic Regression",
        "distilbert": "Fine-tuned DistilBERT",
    }

    def __init__(self) -> None:
        self.tfidf_path = _configured_path(
            "SUPPORTIQ_TFIDF_MODEL_PATH", "ml/artifacts/tfidf_logreg_baseline.joblib"
        )
        self.distilbert_path = _configured_path(
            "SUPPORTIQ_DISTILBERT_MODEL_DIR", "ml/artifacts/distilbert_intent_classifier"
        )
        self.device_preference = os.getenv("SUPPORTIQ_DISTILBERT_DEVICE", "auto").strip().lower() or "auto"
        if self.device_preference not in {"auto", "cpu", "cuda"}:
            raise ValueError("SUPPORTIQ_DISTILBERT_DEVICE must be auto, cpu, or cuda.")
        try:
            self.max_length = int(os.getenv("SUPPORTIQ_MODEL_MAX_LENGTH", "128"))
        except ValueError as exc:
            raise ValueError("SUPPORTIQ_MODEL_MAX_LENGTH must be an integer.") from exc
        if not 32 <= self.max_length <= 512:
            raise ValueError("SUPPORTIQ_MODEL_MAX_LENGTH must be between 32 and 512.")

        self._lock = threading.RLock()
        self._slots: dict[str, dict[str, Any]] = {
            "tfidf": {"predictor": None, "status": "not_trained", "error_code": None},
            "distilbert": {"predictor": None, "status": "not_trained", "error_code": None},
        }

    def _load_tfidf(self) -> TfidfPredictor:
        if not self.tfidf_path.is_file():
            raise FileNotFoundError("TF-IDF artifact not found.")
        import joblib

        estimator = joblib.load(self.tfidf_path)
        if not callable(getattr(estimator, "predict_proba", None)):
            raise TypeError("TF-IDF artifact must expose predict_proba().")
        fingerprint = _sha256_file(self.tfidf_path)[:12]
        return TfidfPredictor(estimator, f"sha256:{fingerprint}")

    def _load_distilbert(self) -> DistilBertPredictor:
        if not self.distilbert_path.is_dir():
            raise FileNotFoundError("DistilBERT artifact directory not found.")

        import torch
        from transformers import AutoModelForSequenceClassification, AutoTokenizer

        if self.device_preference == "cuda" and not torch.cuda.is_available():
            raise RuntimeError("CUDA was requested but is not available.")
        device_name = (
            "cuda"
            if self.device_preference == "cuda"
            or (self.device_preference == "auto" and torch.cuda.is_available())
            else "cpu"
        )
        device = torch.device(device_name)
        tokenizer = AutoTokenizer.from_pretrained(
            str(self.distilbert_path), local_files_only=True, use_fast=True
        )
        model = AutoModelForSequenceClassification.from_pretrained(
            str(self.distilbert_path), local_files_only=True
        )
        raw_map = getattr(model.config, "id2label", None) or {}
        id_to_label = {int(index): str(label) for index, label in raw_map.items()}
        if len(id_to_label) != int(model.config.num_labels):
            raise ValueError("DistilBERT label mapping does not match num_labels.")
        model.to(device)
        model.eval()
        fingerprint = _sha256_directory(self.distilbert_path)[:12]
        return DistilBertPredictor(
            tokenizer=tokenizer,
            model=model,
            torch_module=torch,
            device=device,
            device_name=device_name,
            id_to_label=id_to_label,
            model_version=f"sha256:{fingerprint}",
            max_length=self.max_length,
        )

    def _ensure_loaded(self, model_id: str) -> Any | None:
        if model_id not in self._slots:
            raise ValueError(f"Unsupported model id: {model_id}")
        with self._lock:
            slot = self._slots[model_id]
            if slot["predictor"] is not None:
                return slot["predictor"]
            if slot["status"] == "load_failed":
                return None

            artifact_path = self.tfidf_path if model_id == "tfidf" else self.distilbert_path
            if not artifact_path.exists():
                slot["status"] = "not_trained"
                slot["error_code"] = "artifact_missing"
                return None

            slot["status"] = "trained"
            try:
                predictor = self._load_tfidf() if model_id == "tfidf" else self._load_distilbert()
                slot["predictor"] = predictor
                slot["status"] = "registered"
                slot["error_code"] = None
                return predictor
            except Exception as exc:  # noqa: BLE001 - never leak loader details to clients
                slot["status"] = "load_failed"
                slot["error_code"] = (
                    "dependency_missing"
                    if isinstance(exc, ImportError)
                    else "device_unavailable"
                    if "CUDA was requested" in str(exc)
                    else "artifact_load_failed"
                )
                logger.warning(
                    "SupportIQ model load failed",
                    extra={"model_id": model_id, "error_type": type(exc).__name__},
                )
                return None

    def load_all(self) -> list[dict[str, Any]]:
        for model_id in self._slots:
            self._ensure_loaded(model_id)
        return self.get_model_status(load=False)

    def get_model_status(self, load: bool = True) -> list[dict[str, Any]]:
        if load:
            return self.load_all()
        result: list[dict[str, Any]] = []
        for model_id, slot in self._slots.items():
            predictor = slot["predictor"]
            result.append(
                {
                    "id": model_id,
                    "name": self.MODEL_NAMES[model_id],
                    "status": slot["status"],
                    "available": predictor is not None,
                    "model_version": getattr(predictor, "model_version", None),
                    "device": getattr(predictor, "device", None),
                    "error_code": slot["error_code"],
                }
            )
        return result

    def get_intents(self) -> list[str]:
        # Both trained artifacts carry the same 27-class intent taxonomy.
        predictor = self._ensure_loaded("tfidf") or self._ensure_loaded("distilbert")
        return list(predictor.intents) if predictor is not None else []

    def predict_many(self, text: str, selection: str, top_k: int = 5) -> dict[str, dict[str, Any]]:
        requested = ["tfidf", "distilbert"] if selection == "both" else [selection]
        predictors = {model_id: self._ensure_loaded(model_id) for model_id in requested}
        unavailable = [model_id for model_id, predictor in predictors.items() if predictor is None]
        if unavailable:
            codes = {model_id: self._slots[model_id]["error_code"] or "model_unavailable" for model_id in unavailable}
            raise ModelUnavailableError(unavailable, codes)

        # Load all requested models first, then predict; `both` never returns a partial result.
        results: dict[str, dict[str, Any]] = {}
        for model_id, predictor in predictors.items():
            try:
                results[model_id] = predictor.predict(text, top_k=top_k)
            except ModelInferenceError:
                raise
            except Exception as exc:  # noqa: BLE001
                logger.warning(
                    "Unexpected model inference failure",
                    extra={"model_id": model_id, "error_type": type(exc).__name__},
                )
                raise ModelInferenceError(model_id) from exc
        return results


if os.getenv("SUPPORTIQ_RUNTIME_MODE", "").strip().lower() == "free_onnx":
    from app.services.model_registry_free import FreeModelRegistry
    _registry = FreeModelRegistry()
else:
    _registry = ModelRegistry()


def get_model_registry() -> ModelRegistry:
    """Return the process-wide registry; kept as a function for test injection."""
    return _registry

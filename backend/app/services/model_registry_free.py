"""Lightweight SupportIQ runtime: NumPy TF-IDF + ONNX Runtime DistilBERT."""

from __future__ import annotations

import hashlib
import json
import logging
import math
import os
import re
import threading
import time
import unicodedata
from collections import Counter
from pathlib import Path
from typing import Any

import numpy as np
import onnxruntime as ort
from tokenizers import Tokenizer

from app.services.model_registry import (
    ModelInferenceError,
    ModelUnavailableError,
)

logger = logging.getLogger("supportiq.models.free")

DEFAULT_ASSETS = Path(__file__).resolve().parents[2] / "runtime_assets"


def _sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest().upper()


def _softmax(logits: np.ndarray) -> np.ndarray:
    values = np.asarray(logits, dtype=np.float64)
    values = values - np.max(values)
    exp_values = np.exp(values)
    return exp_values / np.sum(exp_values)


class NumpyTfidfPredictor:
    model_id = "tfidf"
    device = "cpu"

    def __init__(self, model_path: Path):
        data = json.loads(model_path.read_text(encoding="utf-8"))

        if data.get("format") != "supportiq-tfidf-browser-v1":
            raise ValueError("Unexpected TF-IDF export format.")

        prep = data["preprocessing"]

        if prep.get("analyzer") != "word":
            raise ValueError("Unsupported TF-IDF analyzer.")

        if tuple(prep.get("ngram_range", [])) != (1, 1):
            raise ValueError("Unsupported TF-IDF ngram range.")

        if prep.get("strip_accents") != "unicode":
            raise ValueError("Unsupported accent preprocessing.")

        if prep.get("lowercase") is not True:
            raise ValueError("Expected lowercase TF-IDF preprocessing.")

        if prep.get("sublinear_tf") is not True:
            raise ValueError("Expected sublinear TF-IDF term frequency.")

        if prep.get("norm") != "l2":
            raise ValueError("Expected L2 TF-IDF normalization.")

        if prep.get("use_idf") is not True:
            raise ValueError("Expected IDF weighting.")

        token_pattern = prep.get("token_pattern")
        if not isinstance(token_pattern, str):
            raise ValueError("Missing TF-IDF token pattern.")

        self.pattern = re.compile(token_pattern)
        self.lowercase = bool(prep["lowercase"])
        self.binary = bool(prep.get("binary", False))
        self.classes = [str(value) for value in data["classes"]]
        self.vocabulary = {
            str(token): int(index)
            for token, index in data["vocabulary"].items()
        }

        self.idf = np.asarray(data["idf"], dtype=np.float64)
        self.coefficients = np.asarray(data["coefficients"], dtype=np.float64)
        self.intercept = np.asarray(data["intercept"], dtype=np.float64)

        feature_count = len(self.idf)

        if len(self.classes) != 27:
            raise ValueError("Expected 27 TF-IDF classes.")

        if self.coefficients.shape != (27, feature_count):
            raise ValueError("Invalid TF-IDF coefficient dimensions.")

        if self.intercept.shape != (27,):
            raise ValueError("Invalid TF-IDF intercept dimensions.")

        if len(self.vocabulary) != feature_count:
            raise ValueError("Invalid TF-IDF vocabulary dimensions.")

        self.sublinear_tf = bool(prep["sublinear_tf"])
        self.model_version = f"sha256:{_sha256_file(model_path)[:12]}"
        self._lock = threading.RLock()

    def _tokens(self, text: str) -> list[str]:
        normalized = unicodedata.normalize("NFKD", text)

        normalized = "".join(
            character
            for character in normalized
            if not unicodedata.combining(character)
        )

        if self.lowercase:
            normalized = normalized.lower()

        return self.pattern.findall(normalized)

    def predict(self, text: str, top_k: int = 5) -> dict[str, Any]:
        started = time.perf_counter()

        with self._lock:
            try:
                counts = Counter(self._tokens(text))
                features = np.zeros(len(self.idf), dtype=np.float64)

                for token, count in counts.items():
                    index = self.vocabulary.get(token)

                    if index is None:
                        continue

                    term_frequency = (
                        1.0 + math.log(count)
                        if self.sublinear_tf
                        else float(count)
                    )

                    if self.binary:
                        term_frequency = 1.0

                    features[index] = term_frequency * self.idf[index]

                norm = float(np.linalg.norm(features))
                if norm > 0.0:
                    features /= norm

                logits = self.coefficients @ features + self.intercept
                probabilities = _softmax(logits)

                ranking = sorted(
                    range(len(probabilities)),
                    key=lambda index: float(probabilities[index]),
                    reverse=True,
                )[:top_k]

            except Exception as exc:
                logger.warning(
                    "TF-IDF inference failed",
                    extra={"error_type": type(exc).__name__},
                )
                raise ModelInferenceError(self.model_id) from exc

        ranked = [
            {
                "intent": self.classes[index],
                "score": float(probabilities[index]),
            }
            for index in ranking
        ]

        best = ranking[0]

        return {
            "model_version": self.model_version,
            "intent": self.classes[best],
            "score": float(probabilities[best]),
            "score_semantics": "uncalibrated_probability",
            "top_k": ranked,
            "latency_ms": round((time.perf_counter() - started) * 1000, 4),
            "device": "cpu",
        }

    @property
    def intents(self) -> list[str]:
        return list(self.classes)


class OnnxDistilBertPredictor:
    model_id = "distilbert"
    device = "cpu"

    def __init__(self, assets_dir: Path):
        manifest = json.loads(
            (assets_dir / "manifest.json").read_text(encoding="utf-8")
        )

        self.model_path = assets_dir / "distilbert_int8_dynamic.onnx"
        tokenizer_path = assets_dir / "distilbert" / "tokenizer.json"
        labels_path = assets_dir / "distilbert" / "labels.json"
        config_path = assets_dir / "distilbert" / "config.json"

        labels_data = json.loads(labels_path.read_text(encoding="utf-8"))
        config = json.loads(config_path.read_text(encoding="utf-8"))

        self.labels = [str(value) for value in manifest["labels"]]
        exported_labels = [str(value) for value in labels_data["labels"]]

        if self.labels != exported_labels:
            raise ValueError("ONNX label ordering mismatch.")

        if len(self.labels) != 27 or manifest["class_count"] != 27:
            raise ValueError("Expected 27 DistilBERT labels.")

        if manifest["model_format"] != "ONNX dynamic INT8":
            raise ValueError("Unexpected DistilBERT model format.")

        if _sha256_file(self.model_path) != manifest["model_sha256"]:
            raise ValueError("ONNX model checksum mismatch.")

        if _sha256_file(tokenizer_path) != manifest["tokenizer_sha256"]:
            raise ValueError("Tokenizer checksum mismatch.")

        self.max_length = int(manifest["max_length"])

        if not 32 <= self.max_length <= 512:
            raise ValueError("Invalid tokenizer maximum sequence length.")

        if int(config["pad_token_id"]) != int(manifest["pad_token_id"]):
            raise ValueError("Tokenizer padding configuration mismatch.")

        self.tokenizer = Tokenizer.from_file(str(tokenizer_path))
        self.tokenizer.enable_truncation(max_length=self.max_length)

        options = ort.SessionOptions()
        options.intra_op_num_threads = 1
        options.inter_op_num_threads = 1
        options.execution_mode = ort.ExecutionMode.ORT_SEQUENTIAL
        options.graph_optimization_level = ort.GraphOptimizationLevel.ORT_ENABLE_BASIC
        options.enable_cpu_mem_arena = False
        options.enable_mem_pattern = False

        self.session = ort.InferenceSession(
            str(self.model_path),
            sess_options=options,
            providers=["CPUExecutionProvider"],
        )

        input_names = {item.name for item in self.session.get_inputs()}

        if input_names != {"input_ids", "attention_mask"}:
            raise ValueError("Unexpected ONNX model input contract.")

        if "CPUExecutionProvider" not in self.session.get_providers():
            raise RuntimeError("ONNX CPU provider is unavailable.")

        self.model_version = f"sha256:{manifest['model_sha256'][:12]}"
        self._lock = threading.RLock()

    def predict(self, text: str, top_k: int = 5) -> dict[str, Any]:
        started = time.perf_counter()

        with self._lock:
            try:
                encoded = self.tokenizer.encode(
                    text,
                    add_special_tokens=True,
                )

                input_ids = np.asarray(
                    [encoded.ids],
                    dtype=np.int64,
                )

                attention_mask = np.asarray(
                    [encoded.attention_mask],
                    dtype=np.int64,
                )

                logits = self.session.run(
                    None,
                    {
                        "input_ids": input_ids,
                        "attention_mask": attention_mask,
                    },
                )[0]

                logits = np.asarray(logits, dtype=np.float64)

                if logits.shape != (1, len(self.labels)):
                    raise ValueError("Unexpected ONNX output dimensions.")

                if not np.all(np.isfinite(logits)):
                    raise ValueError("ONNX returned non-finite logits.")

                probabilities = _softmax(logits[0])

                ranking = sorted(
                    range(len(probabilities)),
                    key=lambda index: float(probabilities[index]),
                    reverse=True,
                )[:top_k]

            except Exception as exc:
                logger.warning(
                    "DistilBERT inference failed",
                    extra={"error_type": type(exc).__name__},
                )
                raise ModelInferenceError(self.model_id) from exc

        ranked = [
            {
                "intent": self.labels[index],
                "score": float(probabilities[index]),
            }
            for index in ranking
        ]

        best = ranking[0]

        return {
            "model_version": self.model_version,
            "intent": self.labels[best],
            "score": float(probabilities[best]),
            "score_semantics": "uncalibrated_probability",
            "top_k": ranked,
            "latency_ms": round((time.perf_counter() - started) * 1000, 4),
            "device": "cpu",
        }

    @property
    def intents(self) -> list[str]:
        return list(self.labels)


class FreeModelRegistry:
    MODEL_NAMES = {
        "tfidf": "TF-IDF + Logistic Regression (NumPy runtime)",
        "distilbert": "Fine-tuned DistilBERT (INT8 ONNX CPU runtime)",
    }

    def __init__(self):
        configured = os.getenv("SUPPORTIQ_RUNTIME_ASSETS_DIR", "").strip()

        self.assets_dir = (
            Path(configured).expanduser().resolve()
            if configured
            else DEFAULT_ASSETS.resolve()
        )

        self.tfidf_path = self.assets_dir / "tfidf" / "model.json"
        self.distilbert_path = self.assets_dir / "distilbert_int8_dynamic.onnx"

        self._lock = threading.RLock()

        self._slots = {
            model_id: {
                "predictor": None,
                "status": (
                    "trained"
                    if (
                        self.tfidf_path.is_file()
                        if model_id == "tfidf"
                        else self.distilbert_path.is_file()
                    )
                    else "not_trained"
                ),
                "error_code": None,
            }
            for model_id in ("tfidf", "distilbert")
        }

    def _ensure_loaded(self, model_id: str):
        if model_id not in self._slots:
            raise ValueError(f"Unsupported model id: {model_id}")

        with self._lock:
            slot = self._slots[model_id]

            if slot["predictor"] is not None:
                return slot["predictor"]

            if slot["status"] == "load_failed":
                return None

            path = self.tfidf_path if model_id == "tfidf" else self.distilbert_path

            if not path.is_file():
                slot["status"] = "not_trained"
                slot["error_code"] = "artifact_missing"
                return None

            slot["status"] = "trained"

            try:
                if model_id == "tfidf":
                    predictor = NumpyTfidfPredictor(self.tfidf_path)
                else:
                    predictor = OnnxDistilBertPredictor(self.assets_dir)

                slot["predictor"] = predictor
                slot["status"] = "registered"
                slot["error_code"] = None

                return predictor

            except Exception as exc:
                slot["status"] = "load_failed"
                slot["error_code"] = (
                    "dependency_missing"
                    if isinstance(exc, ImportError)
                    else "artifact_load_failed"
                )

                logger.warning(
                    "Free model registry load failed",
                    extra={
                        "model_id": model_id,
                        "error_type": type(exc).__name__,
                    },
                )

                return None

    def load_all(self):
        for model_id in self._slots:
            self._ensure_loaded(model_id)

        return self.get_model_status(load=False)

    def get_model_status(self, load: bool = True):
        if load:
            return self.load_all()

        result = []

        for model_id, slot in self._slots.items():
            predictor = slot["predictor"]

            result.append({
                "id": model_id,
                "name": self.MODEL_NAMES[model_id],
                "status": slot["status"],
                "available": predictor is not None,
                "model_version": getattr(predictor, "model_version", None),
                "device": getattr(predictor, "device", None),
                "error_code": slot["error_code"],
            })

        return result

    def get_intents(self):
        predictor = (
            self._ensure_loaded("tfidf")
            or self._ensure_loaded("distilbert")
        )

        return list(predictor.intents) if predictor is not None else []

    def predict_many(self, text: str, selection: str, top_k: int = 5):
        requested = (
            ["tfidf", "distilbert"]
            if selection == "both"
            else [selection]
        )

        predictors = {
            model_id: self._ensure_loaded(model_id)
            for model_id in requested
        }

        unavailable = [
            model_id
            for model_id, predictor in predictors.items()
            if predictor is None
        ]

        if unavailable:
            codes = {
                model_id: (
                    self._slots[model_id]["error_code"]
                    or "model_unavailable"
                )
                for model_id in unavailable
            }

            raise ModelUnavailableError(unavailable, codes)

        results = {}

        for model_id, predictor in predictors.items():
            try:
                results[model_id] = predictor.predict(text, top_k=top_k)
            except ModelInferenceError:
                raise
            except Exception as exc:
                logger.warning(
                    "Unexpected free runtime inference failure",
                    extra={
                        "model_id": model_id,
                        "error_type": type(exc).__name__,
                    },
                )
                raise ModelInferenceError(model_id) from exc

        return results
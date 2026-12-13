#!/usr/bin/env python3
"""Fair local CPU/GPU inference benchmark for existing SupportIQ models.

Measures model load time, warm single-request latency, batch throughput,
working-set memory on Windows, CUDA peak allocated memory, and artifact size.
It does not retrain or modify models.
"""
from __future__ import annotations

import argparse
import csv
import ctypes
import gc
import json
import os
import platform
import statistics
import sys
import time
from pathlib import Path
from typing import Any, Callable

import joblib
import numpy as np
import torch

ROOT = Path(__file__).resolve().parents[2]
DATA_DIR = ROOT / "data" / "processed"
TFIDF_ARTIFACT = ROOT / "ml" / "artifacts" / "tfidf_logreg_baseline.joblib"
DISTIL_ARTIFACT = ROOT / "ml" / "artifacts" / "distilbert_intent_classifier"
DISTIL_META = ROOT / "reports" / "model_evaluation_distilbert" / "model_metadata.json"
REPORT_DIR = ROOT / "reports" / "model_comparison"


def read_csv(path: Path) -> list[dict[str, str]]:
    with path.open("r", encoding="utf-8-sig", newline="") as handle:
        return list(csv.DictReader(handle))


def artifact_size_bytes(path: Path) -> int:
    if path.is_file():
        return path.stat().st_size
    return sum(item.stat().st_size for item in path.rglob("*") if item.is_file())


def percentile_summary(values: list[float]) -> dict[str, float]:
    array = np.asarray(values, dtype=np.float64)
    if array.size == 0:
        raise ValueError("Cannot summarize an empty latency list")
    return {
        "p50_ms": float(np.percentile(array, 50)),
        "p95_ms": float(np.percentile(array, 95)),
        "p99_ms": float(np.percentile(array, 99)),
        "mean_ms": float(np.mean(array)),
        "min_ms": float(np.min(array)),
        "max_ms": float(np.max(array)),
    }


def process_memory_mb() -> dict[str, float | None | str]:
    """Return current and peak process working set on Windows when available.

    Explicit Win32 ctypes signatures are important on 64-bit Windows. Without
    them, HANDLE values can be truncated by ctypes' default c_int conversion.
    """
    if os.name != "nt":
        return {
            "working_set_mb": None,
            "peak_working_set_mb": None,
            "error": "Windows process memory API is unavailable on this platform.",
        }

    try:
        from ctypes import wintypes

        class PROCESS_MEMORY_COUNTERS(ctypes.Structure):
            _fields_ = [
                ("cb", wintypes.DWORD),
                ("PageFaultCount", wintypes.DWORD),
                ("PeakWorkingSetSize", ctypes.c_size_t),
                ("WorkingSetSize", ctypes.c_size_t),
                ("QuotaPeakPagedPoolUsage", ctypes.c_size_t),
                ("QuotaPagedPoolUsage", ctypes.c_size_t),
                ("QuotaPeakNonPagedPoolUsage", ctypes.c_size_t),
                ("QuotaNonPagedPoolUsage", ctypes.c_size_t),
                ("PagefileUsage", ctypes.c_size_t),
                ("PeakPagefileUsage", ctypes.c_size_t),
            ]

        kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
        psapi = ctypes.WinDLL("psapi", use_last_error=True)
        kernel32.GetCurrentProcess.argtypes = []
        kernel32.GetCurrentProcess.restype = wintypes.HANDLE
        psapi.GetProcessMemoryInfo.argtypes = [
            wintypes.HANDLE,
            ctypes.POINTER(PROCESS_MEMORY_COUNTERS),
            wintypes.DWORD,
        ]
        psapi.GetProcessMemoryInfo.restype = wintypes.BOOL

        counters = PROCESS_MEMORY_COUNTERS()
        counters.cb = ctypes.sizeof(counters)
        process_handle = kernel32.GetCurrentProcess()
        ok = psapi.GetProcessMemoryInfo(
            process_handle, ctypes.byref(counters), counters.cb
        )
        if not ok:
            error_code = ctypes.get_last_error()
            raise ctypes.WinError(error_code)

        mib = 1024 * 1024
        return {
            "working_set_mb": counters.WorkingSetSize / mib,
            "peak_working_set_mb": counters.PeakWorkingSetSize / mib,
            "error": None,
        }
    except Exception as exc:
        return {
            "working_set_mb": None,
            "peak_working_set_mb": None,
            "error": f"{type(exc).__name__}: {exc}",
        }

def sync_device(device: torch.device) -> None:
    if device.type == "cuda":
        torch.cuda.synchronize(device)


def benchmark_single(
    predict_one: Callable[[str], Any], texts: list[str], device: torch.device,
    repeats: int, warmup: int,
) -> dict[str, float]:
    for index in range(warmup):
        predict_one(texts[index % len(texts)])
    sync_device(device)
    durations: list[float] = []
    for index in range(repeats):
        text = texts[index % len(texts)]
        sync_device(device)
        started = time.perf_counter()
        predict_one(text)
        sync_device(device)
        durations.append((time.perf_counter() - started) * 1000.0)
    return percentile_summary(durations)


def benchmark_batches(
    predict_batch: Callable[[list[str]], Any], texts: list[str], device: torch.device,
    batch_sizes: list[int], rounds: int,
) -> list[dict[str, Any]]:
    results: list[dict[str, Any]] = []
    for batch_size in batch_sizes:
        # Warm one batch at the requested shape before recording runs.
        predict_batch(texts[:min(batch_size, len(texts))])
        sync_device(device)
        round_durations: list[float] = []
        for _ in range(rounds):
            started = time.perf_counter()
            for start in range(0, len(texts), batch_size):
                predict_batch(texts[start:start + batch_size])
            sync_device(device)
            round_durations.append(time.perf_counter() - started)
        per_sample_ms = [duration * 1000.0 / len(texts) for duration in round_durations]
        throughput = [len(texts) / duration for duration in round_durations]
        results.append({
            "batch_size": batch_size,
            "samples_per_round": len(texts),
            "rounds": rounds,
            "median_total_seconds": float(statistics.median(round_durations)),
            "median_ms_per_sample": float(statistics.median(per_sample_ms)),
            "median_samples_per_second": float(statistics.median(throughput)),
            "round_total_seconds": [float(value) for value in round_durations],
        })
        print(
            f"  batch={batch_size}: {statistics.median(throughput):.2f} samples/s "
            f"({statistics.median(per_sample_ms):.3f} ms/sample)", flush=True
        )
    return results


def distil_predictor(model: Any, tokenizer: Any, device: torch.device, labels: list[str], max_length: int):
    def predict_batch(texts: list[str]) -> list[str]:
        encoded = tokenizer(
            texts, padding=True, truncation=True, max_length=max_length,
            return_tensors="pt",
        )
        encoded = {key: value.to(device) for key, value in encoded.items()}
        with torch.inference_mode():
            logits = model(**encoded).logits
            ids = torch.argmax(logits, dim=1).detach().cpu().tolist()
        return [labels[int(index)] for index in ids]

    def predict_one(text: str) -> str:
        return predict_batch([text])[0]

    return predict_one, predict_batch


def run_tfidf(texts: list[str], args: argparse.Namespace) -> list[dict[str, Any]]:
    print("\n=== TF-IDF CPU BENCHMARK ===", flush=True)
    started = time.perf_counter()
    model = joblib.load(TFIDF_ARTIFACT)
    load_seconds = time.perf_counter() - started
    predict_batch = lambda values: model.predict(values).tolist()
    predict_one = lambda value: predict_batch([value])[0]
    device = torch.device("cpu")
    single = benchmark_single(predict_one, texts, device, args.single_repeats, args.warmup)
    artifact_mb = artifact_size_bytes(TFIDF_ARTIFACT) / (1024 * 1024)
    batches = benchmark_batches(predict_batch, texts, device, args.batch_sizes, args.batch_repeats)
    memory = process_memory_mb()
    rows = []
    for batch in batches:
        rows.append({
            "model": "TF-IDF + Logistic Regression", "device": "cpu",
            "model_load_seconds": load_seconds, "single_request_repeats": args.single_repeats,
            "single_p50_ms": single["p50_ms"], "single_p95_ms": single["p95_ms"],
            "single_p99_ms": single["p99_ms"], "single_mean_ms": single["mean_ms"],
            "batch_size": batch["batch_size"], "samples_per_round": batch["samples_per_round"],
            "batch_rounds": batch["rounds"], "batch_median_ms_per_sample": batch["median_ms_per_sample"],
            "batch_median_samples_per_second": batch["median_samples_per_second"],
            "working_set_mb_after_benchmarks": memory["working_set_mb"],
            "process_peak_working_set_mb_cumulative": memory["peak_working_set_mb"],
            "memory_measurement_error": memory["error"],
            "cuda_peak_allocated_mb": None, "artifact_size_mb": artifact_mb,
        })
    del model
    gc.collect()
    return rows


def run_distil_device(texts: list[str], labels: list[str], device_name: str, args: argparse.Namespace) -> list[dict[str, Any]]:
    device = torch.device(device_name)
    print(f"\n=== DISTILBERT {device.type.upper()} BENCHMARK ===", flush=True)
    if device.type == "cuda":
        torch.cuda.empty_cache()
        torch.cuda.reset_peak_memory_stats(device)

    from transformers import AutoModelForSequenceClassification, AutoTokenizer

    started = time.perf_counter()
    tokenizer = AutoTokenizer.from_pretrained(DISTIL_ARTIFACT, local_files_only=True)
    model = AutoModelForSequenceClassification.from_pretrained(
        DISTIL_ARTIFACT, local_files_only=True
    ).to(device)
    model.eval()
    load_seconds = time.perf_counter() - started

    if device.type == "cuda":
        torch.cuda.synchronize(device)
        torch.cuda.reset_peak_memory_stats(device)

    predict_one, predict_batch = distil_predictor(
        model, tokenizer, device, labels, args.max_length
    )
    single = benchmark_single(predict_one, texts, device, args.single_repeats, args.warmup)
    cuda_peak = (
        torch.cuda.max_memory_allocated(device) / (1024 * 1024)
        if device.type == "cuda" else None
    )
    artifact_mb = artifact_size_bytes(DISTIL_ARTIFACT) / (1024 * 1024)
    batches = benchmark_batches(predict_batch, texts, device, args.batch_sizes, args.batch_repeats)
    memory = process_memory_mb()

    # Re-read peak after batch benchmarking; this captures the measured workload.
    if device.type == "cuda":
        torch.cuda.synchronize(device)
        cuda_peak = torch.cuda.max_memory_allocated(device) / (1024 * 1024)

    rows = []
    for batch in batches:
        rows.append({
            "model": "DistilBERT", "device": device.type,
            "model_load_seconds": load_seconds, "single_request_repeats": args.single_repeats,
            "single_p50_ms": single["p50_ms"], "single_p95_ms": single["p95_ms"],
            "single_p99_ms": single["p99_ms"], "single_mean_ms": single["mean_ms"],
            "batch_size": batch["batch_size"], "samples_per_round": batch["samples_per_round"],
            "batch_rounds": batch["rounds"], "batch_median_ms_per_sample": batch["median_ms_per_sample"],
            "batch_median_samples_per_second": batch["median_samples_per_second"],
            "working_set_mb_after_benchmarks": memory["working_set_mb"],
            "process_peak_working_set_mb_cumulative": memory["peak_working_set_mb"],
            "memory_measurement_error": memory["error"],
            "cuda_peak_allocated_mb": cuda_peak, "artifact_size_mb": artifact_mb,
        })

    del model, tokenizer, predict_one, predict_batch
    gc.collect()
    if device.type == "cuda":
        torch.cuda.empty_cache()
    return rows


def run(args: argparse.Namespace) -> dict[str, Any]:
    REPORT_DIR.mkdir(parents=True, exist_ok=True)
    test_rows = read_csv(DATA_DIR / "test.csv")
    if not test_rows or "instruction" not in test_rows[0]:
        raise ValueError("Processed test.csv has no instruction column")
    rng = np.random.default_rng(args.seed)
    order = rng.permutation(len(test_rows))
    selected = order[:min(args.samples, len(test_rows))]
    texts = [test_rows[int(index)]["instruction"] for index in selected]

    with DISTIL_META.open("r", encoding="utf-8") as handle:
        metadata = json.load(handle)
    labels = metadata["labels"]

    torch.set_num_threads(args.torch_threads)
    print(f"Benchmark sample count: {len(texts)}; devices: CPU and available CUDA", flush=True)
    rows = run_tfidf(texts, args)
    rows.extend(run_distil_device(texts, labels, "cpu", args))
    if torch.cuda.is_available():
        rows.extend(run_distil_device(texts, labels, "cuda", args))
    else:
        print("CUDA unavailable; GPU benchmark skipped.", flush=True)

    columns = [
        "model", "device", "model_load_seconds", "single_request_repeats",
        "single_p50_ms", "single_p95_ms", "single_p99_ms", "single_mean_ms",
        "batch_size", "samples_per_round", "batch_rounds",
        "batch_median_ms_per_sample", "batch_median_samples_per_second",
        "working_set_mb_after_benchmarks", "process_peak_working_set_mb_cumulative",
        "memory_measurement_error",
        "cuda_peak_allocated_mb", "artifact_size_mb",
    ]
    with (REPORT_DIR / "benchmark_results.csv").open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=columns)
        writer.writeheader()
        writer.writerows(rows)

    metadata_out = {
        "status": "completed",
        "platform": platform.platform(),
        "python_version": sys.version,
        "torch_version": torch.__version__,
        "cuda_runtime": torch.version.cuda,
        "cuda_available": torch.cuda.is_available(),
        "gpu_name": torch.cuda.get_device_name(0) if torch.cuda.is_available() else None,
        "torch_threads": args.torch_threads,
        "seed": args.seed,
        "test_rows_available": len(test_rows),
        "benchmark_rows_sampled": len(texts),
        "single_request_repeats": args.single_repeats,
        "warmup_requests": args.warmup,
        "batch_sizes": args.batch_sizes,
        "batch_repeats": args.batch_repeats,
        "max_sequence_length": args.max_length,
        "timing_scope": "includes tokenization and model inference; GPU timing synchronizes CUDA",
        "memory_scope": "Current Windows process working set at the end of each model benchmark; process peak working set is a run-cumulative high-water mark; PyTorch CUDA peak allocated memory is measured for each DistilBERT device run",
        "limitations": [
            "This is a local single-process benchmark, not a production load test.",
            "No concurrent requests, network, API serialization, or server queueing is measured.",
            "CPU/GPU results are hardware- and software-environment-specific.",
        ],
    }
    (REPORT_DIR / "benchmark_metadata.json").write_text(json.dumps(metadata_out, indent=2) + "\n", encoding="utf-8")
    result = {"status": "completed", "benchmark_rows": len(rows), "reports_directory": str(REPORT_DIR)}
    print(json.dumps(result, indent=2))
    return result


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--samples", type=int, default=512)
    parser.add_argument("--single-repeats", type=int, default=100)
    parser.add_argument("--warmup", type=int, default=10)
    parser.add_argument("--batch-repeats", type=int, default=2)
    parser.add_argument("--batch-sizes", type=int, nargs="+", default=[1, 8, 32])
    parser.add_argument("--max-length", type=int, default=128)
    parser.add_argument("--torch-threads", type=int, default=4)
    parser.add_argument("--seed", type=int, default=42)
    args = parser.parse_args()
    if min(args.samples, args.single_repeats, args.warmup, args.batch_repeats, args.torch_threads) < 1:
        parser.error("All counts and thread settings must be positive")
    if any(value < 1 for value in args.batch_sizes):
        parser.error("Batch sizes must be positive")
    try:
        run(args)
    except Exception as exc:
        print(f"ERROR: {type(exc).__name__}: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

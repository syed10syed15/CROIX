#!/usr/bin/env python3
from __future__ import annotations

import argparse
import asyncio
import json
import os
import sys
import time
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "apps" / "api"))

from app.ai.model_router import ModelTask, model_router
from app.math.verifier import verify_math


ANSWER_SCHEMA = {
    "type": "object",
    "additionalProperties": False,
    "properties": {"final_answer": {"type": "string"}},
    "required": ["final_answer"],
}


def load_items(path: Path):
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def offline_verifier(items):
    correct_ok = 0
    wrong_total = 0
    wrong_rejected = 0
    domain = defaultdict(lambda: {"correct": 0, "wrong_total": 0, "wrong_rejected": 0, "n": 0})
    for item in items:
        kind = item["kind"]
        expected = item["expected"]
        good = verify_math(expected, expected, kind=kind).passed
        correct_ok += int(good)
        d = domain[item["domain"]]
        d["correct"] += int(good); d["n"] += 1
        for wrong in item.get("common_wrong_answers", []):
            wrong_total += 1; d["wrong_total"] += 1
            rejected = not verify_math(wrong, expected, kind=kind).passed
            wrong_rejected += int(rejected); d["wrong_rejected"] += int(rejected)
    accept = correct_ok / max(1, len(items))
    reject = wrong_rejected / max(1, wrong_total)
    return {
        "verifier_correct_accept_rate": round(accept, 4),
        "verifier_wrong_reject_rate": round(reject, 4),
        "verifier_combined_score": round((accept + reject) / 2, 4),
        "domain_breakdown": {
            k: {
                "correct_accept_rate": round(v["correct"] / max(1, v["n"]), 4),
                "wrong_reject_rate": round(v["wrong_rejected"] / max(1, v["wrong_total"]), 4),
            } for k, v in domain.items()
        },
    }


async def live_model(items, engine: str, limit: int | None):
    rows = []
    for item in items[:limit or len(items)]:
        tone = {
            "curious": "Reason carefully from concepts, but return only the final answer in the JSON field.",
            "exam": "Use the fastest reliable exam method, but return only the final answer in the JSON field.",
            "rescue": "Answer immediately and accurately; return only the final answer in the JSON field.",
        }[engine]
        started = time.perf_counter()
        try:
            data, generation, decision = await model_router.generate_structured(
                ModelTask.BATCH,
                system_prompt=f"You are Xeno {engine.title()}Engine benchmark mode. {tone}",
                user_prompt=item["prompt"],
                schema=ANSWER_SCHEMA,
                schema_name="xeno_benchmark_answer",
            )
            latency = (time.perf_counter() - started) * 1000
            result = verify_math(str(data["final_answer"]), item["expected"], kind=item["kind"])
            rows.append({"id": item["id"], "passed": result.passed, "latency_ms": round(latency, 1), "provider": generation.provider, "model": generation.model})
        except Exception as exc:
            rows.append({"id": item["id"], "passed": False, "error": str(exc)})
    ok = sum(1 for r in rows if r["passed"])
    lat = [r["latency_ms"] for r in rows if "latency_ms" in r]
    return {"accuracy": round(ok / max(1, len(rows)), 4), "avg_latency_ms": round(sum(lat) / max(1, len(lat)), 1), "rows": rows}


def compare_baseline(metrics, baseline):
    failures = []
    for key, minimum in baseline.get("minimums", {}).items():
        if metrics.get(key, 0) < minimum:
            failures.append(f"{key}={metrics.get(key)} < {minimum}")
    return failures


async def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", default=str(ROOT / "benchmarks" / "xeno_math_v1.jsonl"))
    ap.add_argument("--live", action="store_true", help="Also call configured model providers")
    ap.add_argument("--limit", type=int)
    ap.add_argument("--output", default=str(ROOT / "benchmarks" / "latest-report.json"))
    ap.add_argument("--fail-on-regression", action="store_true")
    args = ap.parse_args()

    items = load_items(Path(args.data))
    report = {"benchmark": Path(args.data).stem, "items": len(items), "offline": offline_verifier(items)}
    if args.live:
        report["live_cross_engine"] = {}
        for engine in ("curious", "exam", "rescue"):
            report["live_cross_engine"][engine] = await live_model(items, engine, args.limit)

    baseline = json.loads((ROOT / "benchmarks" / "baseline.json").read_text())
    failures = compare_baseline(report["offline"], baseline)
    report["regression_failures"] = failures
    Path(args.output).write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps(report, indent=2))
    if args.fail_on_regression and failures:
        raise SystemExit(2)


if __name__ == "__main__":
    asyncio.run(main())

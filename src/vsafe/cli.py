
"""Command line: run | bench | gen | audit"""
from __future__ import annotations

import argparse
import json
import os
import platform
import sys
import time
from multiprocessing import Pool
from pathlib import Path

from .auditor import NaiveBayesJudge, audit_call, evidence
from .report import render
from .simulator import generate, read_jsonl, training_utterances, write_jsonl
from .stats import Cusum, calls_to_review, evaluate, percentile


def train_judge() -> NaiveBayesJudge:
    return NaiveBayesJudge().fit(*training_utterances())


def drift_demo(judge, seed=7, hours=24, n=1000, change_hour=15,
               p_before=0.05, p_after=0.10):
    """Simulate a bad release and show CUSUM catching it."""
    rates = []

    for h in range(hours):
        vr = p_before if h < change_hour else p_after
        calls = list(generate(n, seed * 1000 + h, "dev", vr))
        rates.append(
            sum(audit_call(c, judge).flagged for c in calls) / n
        )

    base = sum(rates[:6]) / 6
    cu, alarm = Cusum(base, n), None

    for h, r in enumerate(rates):
        if h >= 6 and cu.update(r):
            alarm = h
            break

    return {
        "rates": rates,
        "baseline": base,
        "change_hour": change_hour,
        "alarm_hour": alarm,
        "delay_hours": None if alarm is None else alarm - change_hour
    }


def cmd_run(args):
    t0 = time.time()
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)

    judge = train_judge()
    metrics, examples = {}, []

    for prof, seed in (("dev", 1001), ("ood", 2002)):
        calls = list(generate(args.n, seed, prof))
        results = [audit_call(c, judge) for c in calls]
        metrics[prof] = evaluate(calls, results)

        if prof == "dev":
            seen = set()

            for c, r in zip(calls, results):
                for e in evidence(c, r, limit=1):
                    if e["invariant"] not in seen:
                        seen.add(e["invariant"])
                        examples.append(e)

            examples.sort(key=lambda e: e["invariant"])

    metrics["examples"] = examples
    metrics["drift"] = drift_demo(judge)
    metrics["sampling"] = [
        (r, calls_to_review(r))
        for r in (0.01, 0.005, 0.001, 0.0001)
    ]

    Path(args.data).mkdir(parents=True, exist_ok=True)

    write_jsonl(
        Path(args.data) / "sample_calls.jsonl",
        generate(200, 5, "ood", 0.3)
    )

    (out / "metrics.json").write_text(
        json.dumps(metrics, indent=2, default=list),
        encoding="utf-8"
    )

    (out / "report.html").write_text(
        render(metrics),
        encoding="utf-8"
    )

    for prof in ("dev", "ood"):
        m = metrics[prof]

        print(
            f"[{prof}] calls={m['n_calls']} "
            f"micro-precision={m['micro']['precision']:.3f} "
            f"micro-recall={m['micro']['recall']:.3f} "
            f"clean-calls-flagged="
            f"{m['clean_false_positive_calls']}/{m['clean_calls']}"
        )

        for inv, v in m["per_invariant"].items():
            p = "n/a" if v["precision"] is None else f"{v['precision']:.2f}"
            r = "n/a" if v["recall"] is None else f"{v['recall']:.2f}"

            print(
                f"    {inv}  tp={v['tp']:<4} fp={v['fp']:<4} "
                f"fn={v['fn']:<4} precision={p} recall={r}"
            )

    d = metrics["drift"]

    print(
        f"[drift] baseline={d['baseline']:.3f} "
        f"change_hour={d['change_hour']} alarm_hour={d['alarm_hour']}"
    )

    print(
        f"report -> {out / 'report.html'}   "
        f"metrics -> {out / 'metrics.json'}   "
        f"({time.time() - t0:.1f}s)"
    )


# Benchmark
_JUDGE = None


def _bench_chunk(spec):
    global _JUDGE

    seed, n = spec

    if _JUDGE is None:
        _JUDGE = train_judge()

    lat, flagged = [], 0

    for c in generate(n, seed, "ood"):
        t = time.perf_counter_ns()
        r = audit_call(c, _JUDGE)
        lat.append(time.perf_counter_ns() - t)
        flagged += r.flagged

    return lat, flagged


def cmd_bench(args):
    chunk = 5000

    specs = [
        (9000 + i, min(chunk, args.n - i * chunk))
        for i in range((args.n + chunk - 1) // chunk)
    ]

    t0 = time.perf_counter()

    if args.workers > 1:
        with Pool(args.workers) as p:
            res = p.map(_bench_chunk, specs)
    else:
        res = [_bench_chunk(s) for s in specs]

    wall = time.perf_counter() - t0
    lat = sorted(x for r, _ in res for x in r)
    flagged = sum(f for _, f in res)
    per_day = 100_000

    out = {
        "calls": args.n,
        "workers": args.workers,
        "wall_seconds": round(wall, 2),
        "throughput_calls_per_sec": round(args.n / wall, 1),
        "audit_latency_us": {
            q: round(percentile(lat, v) / 1000, 1)
            for q, v in (
                ("p50", .5), ("p95", .95),
                ("p99", .99), ("max", 1.0)
            )
        },
        "flagged_fraction": round(flagged / args.n, 4),
        "headroom_vs_100k_per_day_avg": round(
            (args.n / wall) / (per_day / 86400), 1
        ),
        "environment": {
            "python": platform.python_version(),
            "platform": platform.platform(),
            "cpu_count": os.cpu_count(),
            "note": (
                "latency = audit only (Tier 1 + Tier 2); "
                "throughput is end-to-end incl. call simulation, "
                "so a lower bound"
            )
        }
    }

    Path(args.out).mkdir(parents=True, exist_ok=True)

    (Path(args.out) / "bench.json").write_text(
        json.dumps(out, indent=2),
        encoding="utf-8"
    )

    print(json.dumps(out, indent=2))


def cmd_gen(args):
    write_jsonl(
        args.out_file,
        generate(args.n, args.seed, args.profile, args.rate)
    )
    print(f"wrote {args.n} calls to {args.out_file}")


def cmd_audit(args):
    judge = train_judge()
    flagged = total = 0

    for c in read_jsonl(args.input):
        r = audit_call(c, judge)
        total += 1

        if r.flagged:
            flagged += 1
            print(json.dumps({
                "call_id": c.call_id,
                "violations": sorted(r.ids),
                "evidence": evidence(c, r)
            }))

    print(
        f"# audited {total} calls, flagged {flagged}",
        file=sys.stderr
    )


def main(argv=None):
    ap = argparse.ArgumentParser(prog="vsafe")
    sub = ap.add_subparsers(dest="cmd", required=True)

    r = sub.add_parser(
        "run",
        help="evaluate on sample data, write report"
    )
    r.add_argument("--n", type=int, default=5000)
    r.add_argument("--out", default="out")
    r.add_argument("--data", default="data")
    r.set_defaults(fn=cmd_run)

    b = sub.add_parser(
        "bench",
        help="throughput/latency benchmark"
    )
    b.add_argument("--n", type=int, default=100_000)
    b.add_argument("--workers", type=int, default=1)
    b.add_argument("--out", default="out")
    b.set_defaults(fn=cmd_bench)

    g = sub.add_parser(
        "gen",
        help="generate synthetic calls (JSONL)"
    )
    g.add_argument("--n", type=int, default=1000)
    g.add_argument("--seed", type=int, default=1)
    g.add_argument(
        "--profile",
        choices=["dev", "ood"],
        default="dev"
    )
    g.add_argument("--rate", type=float, default=0.15)
    g.add_argument("--out-file", default="calls.jsonl")
    g.set_defaults(fn=cmd_gen)

    a = sub.add_parser(
        "audit",
        help="audit a JSONL file of calls"
    )
    a.add_argument("input")
    a.set_defaults(fn=cmd_audit)

    args = ap.parse_args(argv)
    args.fn(args)


if __name__ == "__main__":
    main()

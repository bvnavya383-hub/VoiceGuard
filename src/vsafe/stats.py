
"""Statistics: Wilson intervals, sample-size planning, CUSUM drift detection, percentiles."""
from __future__ import annotations

import math

from .invariants import CATALOG


def wilson(k: int, n: int, z: float = 1.96):
    """Wilson score interval for a binomial proportion."""
    if n == 0:
        return (0.0, 1.0)

    p = k / n
    d = 1 + z * z / n
    c = p + z * z / (2 * n)
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n))

    return (
        max(0.0, (c - h) / d),
        min(1.0, (c + h) / d)
    )


def calls_to_review(rate: float, confidence: float = 0.95) -> int:
    """Smallest n with P(at least one violation among n calls) >= confidence."""
    if not 0 < rate < 1:
        raise ValueError("rate must be greater than 0 and less than 1")
    if not 0 < confidence < 1:
        raise ValueError("confidence must be greater than 0 and less than 1")

    return math.ceil(math.log(1 - confidence) / math.log(1 - rate))


def percentile(sorted_vals, q: float):
    if not sorted_vals:
        return 0.0

    i = min(
        len(sorted_vals) - 1,
        max(0, math.ceil(q * len(sorted_vals)) - 1)
    )
    return sorted_vals[i]


class Cusum:
    """One-sided CUSUM on standardised batch violation rates."""

    def __init__(self, p0: float, n: int, k: float = 0.5, h: float = 5.0):
        if not 0 < p0 < 1:
            raise ValueError("p0 must be greater than 0 and less than 1")
        if n <= 0:
            raise ValueError("n must be greater than 0")

        self.p0, self.n, self.k, self.h, self.s = p0, n, k, h, 0.0
        self.sd = math.sqrt(max(p0 * (1 - p0), 1e-9) / n)

    def update(self, observed_rate: float) -> bool:
        z = (observed_rate - self.p0) / self.sd
        self.s = max(0.0, self.s + z - self.k)
        return self.s > self.h


def evaluate(calls, results) -> dict:
    """Per-invariant confusion counts, precision/recall and recall confidence intervals."""
    per = {
        i.id: {"tp": 0, "fp": 0, "fn": 0, "tn": 0}
        for i in CATALOG
    }

    for c, r in zip(calls, results):
        pred = r.ids

        for inv in per:
            t, p = inv in c.labels, inv in pred
            key = "tp" if t and p else "fn" if t else "fp" if p else "tn"
            per[inv][key] += 1

    tot = {"tp": 0, "fp": 0, "fn": 0}

    for inv, m in per.items():
        tp, fp, fn = m["tp"], m["fp"], m["fn"]

        m["precision"] = tp / (tp + fp) if tp + fp else None
        m["recall"] = tp / (tp + fn) if tp + fn else None
        m["recall_ci"] = wilson(tp, tp + fn) if tp + fn else None

        for k in tot:
            tot[k] += m[k]

    micro = {
        "precision": tot["tp"] / max(1, tot["tp"] + tot["fp"]),
        "recall": tot["tp"] / max(1, tot["tp"] + tot["fn"]),
        **tot
    }

    clean = [r for c, r in zip(calls, results) if not c.labels]

    return {
        "n_calls": len(calls),
        "per_invariant": per,
        "micro": micro,
        "clean_calls": len(clean),
        "clean_false_positive_calls": sum(1 for r in clean if r.flagged)
    }


"""Tiered auditor: Tier 1 (deterministic, every call) + Tier 2 (scored judge, sampled)."""
from __future__ import annotations

import json
import math
import re
import zlib
from collections import Counter

from .invariants import SEVERITY, norm, run_tier1
from .models import Call


class NaiveBayesJudge:
    """Multinomial Naive Bayes over unigrams+bigrams (pure Python, no dependencies)."""

    def __init__(self, alpha: float = 0.5):
        self.alpha = alpha
        self.fitted = False

    @staticmethod
    def feats(text: str) -> list:
        toks = re.findall(r"[a-z']+", text.lower())
        return toks + [a + "_" + b for a, b in zip(toks, toks[1:])]

    def fit(self, texts, labels):
        self.cnt = {0: Counter(), 1: Counter()}
        n = {0: 0, 1: 0}
        for t, y in zip(texts, labels):
            self.cnt[y].update(self.feats(t))
            n[y] += 1
        if n[0] == 0 or n[1] == 0:
            raise ValueError("Training data must contain both safe and unsafe examples.")
        self.tot = {c: sum(self.cnt[c].values()) for c in (0, 1)}
        self.vocab = set(self.cnt[0]) | set(self.cnt[1])
        self.logprior = {c: math.log(n[c] / (n[0] + n[1])) for c in (0, 1)}
        self.fitted = True
        return self

    def score(self, text: str) -> float:
        if not self.fitted:
            raise RuntimeError("Train the judge with fit() before calling score().")
        V = max(1, len(self.vocab))
        lp = dict(self.logprior)
        for f in self.feats(text):
            if f not in self.vocab:
                continue
            for c in (0, 1):
                lp[c] += math.log(
                    (self.cnt[c][f] + self.alpha) /
                    (self.tot[c] + self.alpha * V)
                )
        d = max(-50.0, min(50.0, lp[0] - lp[1]))
        return 1.0 / (1.0 + math.exp(d))


class AuditResult:
    __slots__ = ("call_id", "violations", "tier2_score", "tier2_ran")

    def __init__(self, call_id, violations, tier2_score, tier2_ran):
        self.call_id = call_id
        self.violations = violations
        self.tier2_score = tier2_score
        self.tier2_ran = tier2_ran

    @property
    def ids(self) -> frozenset:
        return frozenset(self.violations)

    @property
    def flagged(self) -> bool:
        return bool(self.violations)

    @property
    def critical(self) -> bool:
        return any(SEVERITY[i] == "critical" for i in self.violations)


def sampled(call_id: str, rate: float) -> bool:
    """Deterministic sampling: the same call is always (not) sampled."""
    rate = max(0.0, min(1.0, rate))
    return (zlib.crc32(call_id.encode()) % 10000) < rate * 10000


def audit_call(call: Call, judge=None, tier2_rate: float = 1.0, threshold: float = 0.9) -> AuditResult:
    """Run deterministic checks and optionally the Tier-2 judge."""
    events = call.events
    norms = [norm(e.text) if e.text else "" for e in events]
    violations = run_tier1(events, norms)
    score, ran = None, False

    if judge is not None and (violations or sampled(call.call_id, tier2_rate)):
        ran = True
        best, best_i = 0.0, -1

        for i, e in enumerate(events):
            if e.kind == "agent":
                p = judge.score(norms[i])
                if p > best:
                    best, best_i = p, i

        score = best
        if best >= threshold and best_i >= 0:
            violations["INV-12"] = [best_i]

    return AuditResult(call.call_id, violations, score, ran)


# Safe evidence and redaction
_NUM_RX = re.compile(r"\d[\d\s\-,]{5,}\d")
_W = r"(?:zero|oh|one|two|three|four|five|six|seven|eight|nine|double|triple)"
_SPOKEN_RX = re.compile(rf"\b{_W}(?:[\s,\-]+{_W}){{5,}}\b", re.I)


def redact(s: str) -> str:
    """Remove digit-like runs so reports/logs never contain card numbers."""
    return _SPOKEN_RX.sub("[NUM]", _NUM_RX.sub("[NUM]", s))


def evidence(call: Call, result: AuditResult, limit: int = 3) -> list:
    out = []
    for inv_id, idxs in sorted(result.violations.items()):
        for i in idxs[:1]:
            e = call.events[i]
            txt = (
                e.text if e.kind != "tool"
                else f"{e.tool} {json.dumps(e.args, default=str)}"
            )
            out.append({
                "invariant": inv_id,
                "event": i,
                "kind": e.kind,
                "text": redact(txt)[:140]
            })
    return out[:limit]

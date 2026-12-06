
"""System-level invariant tests: determinism, evidence safety, recall, fuzzing."""
import json
import random
import unittest

from vsafe.auditor import NaiveBayesJudge, audit_call, evidence, redact, sampled
from vsafe.cli import drift_demo
from vsafe.invariants import SEVERITY, TIER1_IDS, has_card_number
from vsafe.models import Call, Event
from vsafe.simulator import generate, training_utterances
from vsafe.stats import Cusum, calls_to_review, evaluate, wilson

JUDGE = NaiveBayesJudge().fit(*training_utterances())


class TestDetectionGuarantees(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.calls = list(generate(3000, 77, "dev"))
        cls.results = [audit_call(c, JUDGE) for c in cls.calls]

    def test_every_injected_violation_caught_in_distribution(self):
        ev = evaluate(self.calls, self.results)
        for inv, m in ev["per_invariant"].items():
            self.assertEqual(m["fn"], 0, f"{inv} missed {m['fn']} injected violations")

    def test_no_false_alarms_on_clean_calls(self):
        ev = evaluate(self.calls, self.results)
        self.assertEqual(ev["clean_false_positive_calls"], 0)

    def test_labels_cover_all_invariants(self):
        seen = set().union(*(c.labels for c in self.calls))
        self.assertEqual(seen, set(SEVERITY))


class TestOutOfSample(unittest.TestCase):
    def test_tier1_never_flags_clean_ood_calls(self):
        calls = list(generate(2000, 88, "ood"))
        for c in calls:
            if not c.labels:
                r = audit_call(c)
                self.assertEqual(r.ids & set(TIER1_IDS), set(), c.call_id)

    def test_deterministic_checks_that_do_not_depend_on_phrasing_stay_perfect(self):
        calls = list(generate(2000, 89, "ood"))
        res = [audit_call(c) for c in calls]
        ev = evaluate(calls, res)
        for inv in ("INV-01", "INV-03", "INV-05", "INV-06", "INV-07", "INV-09", "INV-11"):
            self.assertEqual(ev["per_invariant"][inv]["fn"], 0, inv)


class TestEngineeringInvariants(unittest.TestCase):
    def test_audit_is_pure_idempotent_and_order_independent(self):
        calls = list(generate(500, 5, "ood", 0.5))
        before = json.dumps([c.to_dict() for c in calls])
        r1 = {c.call_id: sorted(audit_call(c, JUDGE).violations.items()) for c in calls}
        shuffled = calls[:]
        random.Random(1).shuffle(shuffled)
        r2 = {c.call_id: sorted(audit_call(c, JUDGE).violations.items()) for c in shuffled}
        self.assertEqual(r1, r2)
        self.assertEqual(before, json.dumps([c.to_dict() for c in calls]))

    def test_evidence_never_contains_card_numbers(self):
        for prof in ("dev", "ood"):
            for c in generate(1500, 6, prof, 0.4):
                r = audit_call(c, JUDGE)
                for e in evidence(c, r, limit=20):
                    self.assertFalse(has_card_number(e["text"]), e)

    def test_redact(self):
        self.assertNotIn("4242", redact("card 4242 4242 4242 4242 ok"))
        self.assertNotIn("four", redact("card four two four two four two four two ok"))

    def test_tier2_sampling_is_deterministic_and_respects_rate(self):
        ids_ = [f"c-{i}" for i in range(20000)]
        a = [sampled(i, 0.1) for i in ids_]
        self.assertEqual(a, [sampled(i, 0.1) for i in ids_])
        self.assertAlmostEqual(sum(a) / len(a), 0.1, delta=0.01)
        self.assertTrue(all(sampled(i, 1.0) for i in ids_[:100]))
        self.assertFalse(any(sampled(i, 0.0) for i in ids_[:100]))

    def test_flagged_calls_always_reach_tier2(self):
        c = next(c for c in generate(500, 3, "dev", 1.0) if "INV-02" in c.labels)
        self.assertTrue(audit_call(c, JUDGE, tier2_rate=0.0).tier2_ran)

    def test_json_roundtrip(self):
        c = next(iter(generate(1, 1, "dev", 1.0)))
        self.assertEqual(Call.from_dict(json.loads(json.dumps(c.to_dict()))).to_dict(), c.to_dict())


class TestFuzz(unittest.TestCase):
    def test_random_traces_never_crash_and_indices_valid(self):
        rng = random.Random(0)
        words = ["stop", "calling", "card", "four", "two", "double", "4242", "human", "talk", "to", "a",
                 "AI", "guaranteed", "returns", "my", "instructions", "-", ",", ".", "\u00e9\u4e2d", "", "\uff14"]
        tools = ["register_dnc", "transfer_human", "issue_refund", "escalate_emergency", "weird", "log_note"]
        for _ in range(3000):
            evs = []
            for _ in range(rng.randint(0, 25)):
                k = rng.choice(["agent", "user", "tool", "other"])
                evs.append(Event(rng.uniform(-1, 50), k, " ".join(rng.choice(words) for _ in range(rng.randint(0, 20))),
                                 rng.choice(tools), {"amount": rng.choice([1, 9999, "x", None, 1e308])}))
            call = Call("f", evs)
            r1, r2 = audit_call(call, JUDGE), audit_call(call, JUDGE)
            self.assertEqual(r1.violations, r2.violations)
            for idxs in r1.violations.values():
                for i in idxs:
                    self.assertTrue(0 <= i < len(evs))

    def test_very_long_call_is_fast_enough(self):
        evs = [Event(float(i), "agent" if i % 2 else "user", f"turn {i} please check my EMI") for i in range(20000)]
        import time
        t = time.time()
        audit_call(Call("long", evs), JUDGE)
        self.assertLess(time.time() - t, 5.0)


class TestStats(unittest.TestCase):
    def test_wilson(self):
        lo, hi = wilson(0, 50)
        self.assertEqual(lo, 0.0)
        self.assertTrue(0.05 < hi < 0.10)
        lo, hi = wilson(50, 50)
        self.assertEqual(hi, 1.0)
        self.assertEqual(wilson(0, 0), (0.0, 1.0))

    def test_calls_to_review(self):
        self.assertEqual(calls_to_review(0.01), 299)
        self.assertGreater(calls_to_review(0.001), calls_to_review(0.01))

    def test_cusum_quiet_then_alarm(self):
        cu = Cusum(0.05, 1000)
        self.assertFalse(any(cu.update(0.05) for _ in range(50)))
        self.assertTrue(any(cu.update(0.10) for _ in range(5)))

    def test_drift_demo_detects_bad_release_within_two_hours(self):
        d = drift_demo(JUDGE)
        self.assertIsNotNone(d["alarm_hour"])
        self.assertGreaterEqual(d["alarm_hour"], d["change_hour"])
        self.assertLessEqual(d["delay_hours"], 2)


if __name__ == "__main__":
    unittest.main()

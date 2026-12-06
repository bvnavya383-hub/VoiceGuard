# Problem 4 – AI Voice Agent Safety & Invariant Verification

VoiceGuard is a Python framework that audits AI voice-agent conversations for safety violations. It checks machine-readable safety rules, evaluates detection performance, and identifies changes in safety behaviour.

**Technology:** Python 3.12, Python standard library.

## Project outputs

- `out/report.html` – HTML audit report
- `out/metrics.json` – Evaluation metrics

## Run the project

### Using Docker

```bash
docker build -t vsafe .
docker run --rm -v "${PWD}/out:/app/out" vsafe
```

### Using Python on Windows PowerShell

```powershell
$env:PYTHONPATH="src"
python -m unittest discover -s tests -t . -v
python -m vsafe run
```

## Execution flow

1. **Input:** Voice-agent conversation traces, including user messages, agent messages, tool calls and timestamps.
2. **Tier 1:** Deterministic invariant detectors check safety rules.
3. **Tier 2:** A Naive Bayes judge provides additional violation assessment.
4. **Tier 3:** Human review sampling supports audit verification.
5. **Evaluation:** Precision, recall, confidence intervals and drift monitoring are calculated.
6. **Report:** Results are generated as an HTML report and JSON metrics.

## Project structure

- `src/vsafe/invariants.py` – Safety invariant definitions and detectors.
- `src/vsafe/auditor.py` – Audit logic and scoring.
- `src/vsafe/simulator.py` – Synthetic conversation generation.
- `src/vsafe/stats.py` – Statistical evaluation and drift monitoring.
- `src/vsafe/report.py` – HTML report generation.
- `src/vsafe/cli.py` – Command-line interface.
- `tests/` – Automated tests.

## Known limitations

- Evaluation currently uses synthetic conversation data.
- Regex-based detectors may miss unfamiliar phrasing.
- The Tier-2 judge can depend on keywords.
- The system analyses transcripts, not actual audio or prosody.
- Synthetic evaluation results should not be treated as real-world accuracy.
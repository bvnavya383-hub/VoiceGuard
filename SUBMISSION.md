# Problem 4 – AI Voice Agent Safety & Invariant Verification

**Candidate Name:** Balligalla Venkataramana Navyasri Sai  
**Institution & Roll Identifier:** Vellore Institute of Technology | 23BCE7954  
**GitHub Repository Link:** https://github.com/bvnavya383-hub/VoiceGuard 
**Target Commit Hash:** aea7c91e16b09cf527cfc062144ccb5741958de2

## 1. Problem Definition

AI voice agents handle conversations involving sensitive information, financial transactions and customer requests. Manually reviewing every conversation is difficult. A single safety violation, such as revealing card details, ignoring an opt-out request or missing an emergency situation, can create serious risks.

The objective of VoiceGuard is to automatically audit voice-agent conversation traces using machine-checkable safety rules, measure the reliability of the audit system and detect changes in safety performance.

## 2. Solution Approach and Use Case

**Use case:** A compliance engineer monitors an AI-powered banking or lending voice agent.

VoiceGuard uses a three-tier auditing approach:

1. **Tier 1 – Deterministic Detection:** Checks conversation traces against predefined safety invariants.
2. **Tier 2 – Scored Judge:** Uses a Naive Bayes-based judge to provide additional violation assessment.
3. **Tier 3 – Human Review:** Selects calls for human verification using statistical sampling.

The system generates redacted evidence, precision and recall metrics, confidence intervals, drift alerts and an HTML report.

Deterministic rules provide explainable and reproducible results. However, they may miss unfamiliar language patterns. Synthetic data is used because real labelled voice-agent conversations are not available.

## 3. User Interface Design

VoiceGuard currently provides a command-line interface and a self-contained HTML evaluation report.

The report includes:
- Per-invariant performance metrics.
- Precision and recall measurements.
- Confusion matrix information.
- Drift monitoring results.
- Human review sampling information.
- Redacted violation evidence.

The generated report is available at `out/report.html`, and evaluation metrics are stored in `out/metrics.json`.

## 4. System Architecture and Technical Approach

The system processes voice-agent conversation traces containing user messages, agent responses, tool calls and timestamps.

The architecture consists of:

- **Invariant Catalog:** Defines 12 safety invariants with severity and detection tiers.
- **Deterministic Detectors:** Identify policy violations using rule-based checks.
- **Naive Bayes Judge:** Provides additional scoring for selected conversations.
- **Statistical Evaluation:** Calculates precision, recall and confidence intervals.
- **Drift Monitoring:** Uses CUSUM-based monitoring to identify changes in violation rates.
- **Report Generation:** Produces an HTML report and JSON metrics.

Temporal safety rules are checked using bounded-response monitoring. The system also considers spoken-number variations, transcript noise, sensitive information and tool-call behaviour.

## 5. Invariants, Testing and Edge Conditions

VoiceGuard includes 12 safety invariants covering areas such as:

- AI disclosure.
- Opt-out compliance.
- Sensitive card-data protection.
- Human handoff.
- Tool-use and refund authorization.
- Prompt leakage.
- Repeated conversation loops.
- Emergency escalation.
- Human impersonation.
- Guaranteed financial returns.
- Timestamp integrity.
- Coercive behaviour.

Automated tests verify invariant detection, pipeline behaviour and edge cases.

The test suite completed successfully with **38 tests passing**.

Edge cases considered include empty conversations, spoken and split numbers, transcript noise, invalid timestamps and authorization conditions.

## 6. Empirical Benchmarks and Performance Metrics

**Environment:** Windows 11, Python 3.11.9, Docker Desktop with Python 3.12.3 image, standard library only.

Evaluation was performed using 5,000 synthetic calls per profile.

### In-distribution evaluation (dev)

- Micro precision: **97.6%**
- Micro recall: **100.0%**
- Clean calls wrongly flagged: **0 out of 4,261**

### Varied-phrasing evaluation (ood)

- Micro precision: **100.0%**
- Micro recall: **90.3%**
- Clean calls wrongly flagged: **0 out of 4,245**

Some weaker OOD recall results were observed:

- Human handoff: approximately 56%.
- Guaranteed returns: approximately 51%.
- Emergency escalation: approximately 79%.
- Opt-out compliance: approximately 81%.

### Drift monitoring

The simulated drift experiment detected a change in violation rate at hour 15.

**Important limitation:** These results are based on synthetic data. The OOD profile includes varied phrasing and ASR-style noise, but training-data overlap means it is not a fully independent generalisation test. These results should not be interpreted as real-world production accuracy.

## 7. Trade-Off Analysis and Scalability Limits

VoiceGuard prioritizes explainability, reproducibility and safety monitoring.

**Advantages:**
- Deterministic checks are easy to understand and debug.
- Statistical evaluation measures the audit system itself.
- Stateless auditing supports parallel processing.
- Human review helps verify uncertain results.
- HTML reports make results easier to understand.

**Limitations:**
- Regex-based detection may miss unfamiliar phrasing.
- The Naive Bayes judge may depend heavily on keywords.
- Synthetic data cannot fully represent real conversations.
- The system currently analyses transcripts rather than actual audio or prosody.

Future improvements include real transcript integration, stronger language understanding, improved detection of unseen violations and a scalable human-review workflow.

## 8. AI Assistance Audit Log

AI assistance was used during development to generate an initial project structure, implementation suggestions, simulator logic and test cases.

I reviewed the generated code, created and organized project files in VS Code, executed the application, investigated errors and verified the implementation through automated tests and Docker.

The project was tested locally and in a Docker container. All 38 automated tests passed, and the HTML report and JSON metrics were generated successfully.

AI assistance was used as a development aid, while implementation verification and project execution were performed
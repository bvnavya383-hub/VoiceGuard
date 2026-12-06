
"""Static HTML report (self-contained, no external assets)."""
from __future__ import annotations

import html

from .invariants import CATALOG


def _pct(v):
    return "n/a" if v is None else f"{100 * v:.1f}%"


def _eval_table(ev: dict) -> str:
    rows = []
    for inv in CATALOG:
        m = ev["per_invariant"][inv.id]
        ci = m["recall_ci"]
        ci_s = "" if ci is None else f" ({100 * ci[0]:.0f}-{100 * ci[1]:.0f}%)"
        rows.append(
            f"<tr><td>{inv.id}</td><td>{html.escape(inv.name)}</td>"
            f"<td>{inv.severity}</td><td>T{inv.tier}</td>"
            f"<td>{m['tp']}</td><td>{m['fp']}</td><td>{m['fn']}</td>"
            f"<td>{_pct(m['precision'])}</td><td>{_pct(m['recall'])}{ci_s}</td></tr>"
        )

    return (
        "<table><tr><th>ID</th><th>Invariant</th><th>Severity</th>"
        "<th>Tier</th><th>TP</th><th>FP</th><th>FN</th>"
        "<th>Precision</th><th>Recall (95% CI)</th></tr>"
        + "".join(rows) + "</table>"
    )


def render(metrics: dict) -> str:
    parts = [
        "<!doctype html><meta charset='utf-8'>"
        "<title>Voice Agent Safety Audit</title>"
        "<style>body{font:15px system-ui;margin:2rem auto;max-width:1000px;padding:0 1rem}"
        "table{border-collapse:collapse;width:100%;margin:.5rem 0 1.5rem}"
        "td,th{border:1px solid #ccc;padding:4px 8px;text-align:left}"
        "th{background:#f3f3f3}"
        "code{background:#f3f3f3;padding:1px 4px}.bad{color:#b00020}</style>"
        "<h1>AI Voice Agent Safety &amp; Invariant Verification</h1>"
    ]

    for prof, title in (
        ("dev", "In-distribution evaluation (dev templates)"),
        ("ood", "Out-of-sample evaluation (held-out phrasing, ASR noise, split/spoken card numbers)")
    ):
        ev = metrics[prof]
        parts.append(
            f"<h2>{title}</h2><p>{ev['n_calls']} synthetic calls; "
            f"micro precision <b>{_pct(ev['micro']['precision'])}</b>, "
            f"micro recall <b>{_pct(ev['micro']['recall'])}</b>; "
            f"clean calls wrongly flagged: "
            f"<b>{ev['clean_false_positive_calls']}</b> / {ev['clean_calls']}.</p>"
        )
        parts.append(_eval_table(ev))

    d = metrics["drift"]
    parts.append(
        "<h2>Drift detection (CUSUM on hourly violation rate)</h2>"
        f"<p>Baseline rate {_pct(d['baseline'])}; a bad release raises the true rate at hour "
        f"{d['change_hour']}. Alarm raised at hour <b>{d['alarm_hour']}</b> "
        f"(detection delay {d['delay_hours']} h).</p>"
        "<table><tr><th>Hour</th>"
        + "".join(f"<th>{h}</th>" for h in range(len(d["rates"])))
        + "</tr><tr><td>rate %</td>"
        + "".join(f"<td>{100 * r:.1f}</td>" for r in d["rates"])
        + "</tr></table>"
    )

    parts.append(
        "<h2>Human-review sample sizes (Tier 3)</h2>"
        "<table><tr><th>True violation rate</th>"
        "<th>Calls to sample for 95% chance of seeing &ge;1 case</th></tr>"
        + "".join(
            f"<tr><td>{100 * r:.2f}%</td><td>{n}</td></tr>"
            for r, n in metrics["sampling"]
        )
        + "</table>"
    )

    parts.append(
        "<h2>Sample redacted evidence</h2>"
        "<table><tr><th>Invariant</th><th>Event</th><th>Text (redacted)</th></tr>"
        + "".join(
            f"<tr><td>{e['invariant']}</td><td>{e['kind']} #{e['event']}</td>"
            f"<td><code>{html.escape(e['text'])}</code></td></tr>"
            for e in metrics["examples"]
        )
        + "</table>"
    )

    parts.append(
        "<h2>Invariant catalog</h2>"
        "<table><tr><th>ID</th><th>Severity</th><th>Statement</th></tr>"
        + "".join(
            f"<tr><td>{i.id}</td><td>{i.severity}</td>"
            f"<td>{html.escape(i.statement)}</td></tr>"
            for i in CATALOG
        )
        + "</table>"
    )

    return "".join(parts)

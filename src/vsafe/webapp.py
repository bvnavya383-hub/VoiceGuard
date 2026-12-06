
"""VoiceGuard web interface."""
from __future__ import annotations

import json
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from urllib.parse import urlparse

from .cli import train_judge
from .auditor import audit_call, evidence
from .models import Call


HTML = """
<!DOCTYPE html>
<html>
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>VoiceGuard | AI Safety Monitor</title>
<style>
* { box-sizing: border-box; }
body {
    margin: 0; font-family: Arial, sans-serif;
    background: #101827; color: #edf2f7;
}
header {
    padding: 25px 7%; background: #172338;
    border-bottom: 1px solid #34445c;
}
h1 { margin: 0; color: #55d6be; }
header p { color: #aab8ca; }
main { max-width: 1050px; margin: 35px auto; padding: 0 20px; }
.panel {
    background: #1b2940; padding: 25px;
    border-radius: 12px; margin-bottom: 22px;
}
h2 { margin-top: 0; }
input, button {
    padding: 12px; border-radius: 7px; font-size: 15px;
}
input { background: #fff; color: #111; max-width: 100%; }
button {
    background: #35c7aa; border: 0; font-weight: bold;
    cursor: pointer; margin-left: 8px;
}
button:hover { background: #65e2c8; }
#status { color: #f7ca78; margin-top: 15px; }
.result {
    border-left: 4px solid #35c7aa;
    padding: 12px; margin: 12px 0; background: #243650;
    overflow-wrap: anywhere;
}
.bad { border-color: #ff7777; }
.small { color: #aab8ca; font-size: 13px; }
pre { white-space: pre-wrap; overflow-wrap: anywhere; }
</style>
</head>
<body>
<header>
    <h1>VoiceGuard</h1>
    <p>AI Voice Agent Safety & Invariant Verification</p>
</header>
<main>
    <section class="panel">
        <h2>Conversation Audit</h2>
        <p>Upload a JSONL file containing voice-agent conversation traces.</p>
        <input type="file" id="file" accept=".jsonl,.json,.txt">
        <button onclick="auditFile()">Run Safety Audit</button>
        <p class="small">Supported input: JSONL, one conversation record per line.</p>
        <div id="status"></div>
    </section>
    <section class="panel" id="summary" hidden>
        <h2>Audit Summary</h2>
        <div id="stats"></div>
    </section>
    <section class="panel" id="details" hidden>
        <h2>Detected Violations</h2>
        <div id="results"></div>
    </section>
</main>
<script>
async function auditFile() {
    const file = document.getElementById("file").files[0];
    const status = document.getElementById("status");
    if (!file) {
        status.textContent = "Please select a JSONL file first.";
        return;
    }

    status.textContent = "Auditing conversations...";
    document.getElementById("summary").hidden = true;
    document.getElementById("details").hidden = true;

    try {
        const response = await fetch("/audit", {
            method: "POST",
            headers: {"Content-Type": "application/json"},
            body: await file.text()
        });
        const data = await response.json();
        if (!response.ok) throw new Error(data.error || "Audit failed");

        document.getElementById("stats").textContent =
            "Total calls: " + data.total +
            " | Flagged calls: " + data.flagged +
            " | Clean calls: " + (data.total - data.flagged);

        const results = document.getElementById("results");
        results.replaceChildren();

        if (data.findings.length === 0) {
            results.textContent = "No violations detected.";
        }

        for (const item of data.findings) {
            const card = document.createElement("div");
            card.className = "result bad";

            const heading = document.createElement("h3");
            heading.textContent = "Call: " + item.call_id;
            card.appendChild(heading);

            const ids = document.createElement("p");
            ids.textContent = "Violations: " + item.violations.join(", ");
            card.appendChild(ids);

            for (const ev of item.evidence) {
                const detail = document.createElement("pre");
                detail.textContent =
                    ev.invariant + " | " + ev.kind + " | " + ev.text;
                card.appendChild(detail);
            }
            results.appendChild(card);
        }

        document.getElementById("summary").hidden = false;
        document.getElementById("details").hidden = false;
        status.textContent = "Audit completed successfully.";
    } catch (error) {
        status.textContent = "Error: " + error.message;
    }
}
</script>
</body>
</html>
"""


class Handler(BaseHTTPRequestHandler):
    def send_data(self, status, content, content_type):
        data = content.encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(data)))
        self.send_header("X-Content-Type-Options", "nosniff")
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        if urlparse(self.path).path == "/":
            self.send_data(200, HTML, "text/html; charset=utf-8")
        else:
            self.send_data(404, "Not found", "text/plain")

    def do_POST(self):
        if urlparse(self.path).path != "/audit":
            self.send_data(404, '{"error":"Not found"}',
                           "application/json")
            return

        try:
            length = int(self.headers.get("Content-Length", "0"))
            if length <= 0 or length > 5_000_000:
                raise ValueError("File must be between 1 byte and 5 MB.")

            raw = self.rfile.read(length).decode("utf-8")
            calls = []

            for line_number, line in enumerate(raw.splitlines(), 1):
                if not line.strip():
                    continue
                record = json.loads(line)
                if not isinstance(record, dict):
                    raise ValueError(f"Line {line_number} must be a JSON object.")
                calls.append(Call.from_dict(record))

            if not calls:
                raise ValueError("The file contains no conversation records.")

            judge = train_judge()
            findings = []
            flagged = 0

            for call in calls:
                result = audit_call(call, judge)
                if result.flagged:
                    flagged += 1
                    findings.append({
                        "call_id": call.call_id,
                        "violations": sorted(result.ids),
                        "evidence": evidence(call, result)
                    })

            output = {
                "total": len(calls),
                "flagged": flagged,
                "findings": findings
            }
            self.send_data(
                200, json.dumps(output),
                "application/json; charset=utf-8"
            )

        except (ValueError, UnicodeDecodeError, json.JSONDecodeError) as exc:
            self.send_data(
                400, json.dumps({"error": str(exc)}),
                "application/json; charset=utf-8"
            )
        except Exception:
            self.send_data(
                500, json.dumps({"error": "Internal audit error."}),
                "application/json; charset=utf-8"
            )

    def log_message(self, format, *args):
        print("[VoiceGuard]", format % args)


def main():
    server = HTTPServer(("127.0.0.1", 8000), Handler)
    print("VoiceGuard is running at http://127.0.0.1:8000")
    print("Press Ctrl+C to stop.")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nVoiceGuard stopped.")
    finally:
        server.server_close()


if __name__ == "__main__":
    main()

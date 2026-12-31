#!/usr/bin/env python3
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import gzip, pathlib, sqlite3

PORT = 8090
DB = pathlib.Path.home() / "projects/GIT-BASH/astra_datalab.db"
NAV = '<div style="position:sticky;top:0;z-index:9999;display:flex;flex-wrap:wrap;gap:6px;align-items:center;padding:8px 12px;background:#090d16;border-bottom:1px solid #1e3a5f;font-family:monospace;font-size:11px"><b style="color:#38bdf8;margin-right:6px">ASTRA VDC //</b><a href="http://localhost:8321" style="color:#c084fc;text-decoration:none;padding:3px 7px;border:1px solid #4c1d95;border-radius:5px">:8321 3D-MESH</a><a href="http://localhost:8350" style="color:#38bdf8;text-decoration:none;padding:3px 7px;border:1px solid #1e3a5f;border-radius:5px">:8350 VDC-ALPHA</a><a href="http://localhost:8350/?twin=beta" style="color:#38bdf8;text-decoration:none;padding:3px 7px;border:1px solid #1e3a5f;border-radius:5px">:8355 VDC-BETA</a><a href="http://localhost:8366" style="color:#4ade80;text-decoration:none;padding:3px 7px;border:1px solid #14532d;border-radius:5px">:8366 GFX+SAT</a><a href="http://localhost:8435" style="color:#fb7185;text-decoration:none;padding:3px 7px;border:1px solid #881337;border-radius:5px">:8435 SEC+SQLVM</a><a href="http://localhost:8090/forensic" style="color:#fbbf24;text-decoration:none;padding:3px 7px;border:1px solid #b45309;border-radius:5px;background:#1e293b;font-weight:bold;box-shadow:0 0 8px #fbbf24">:8090 FORENSIC</a></div>'

class ForensicHandler(BaseHTTPRequestHandler):
    def log_message(self, *a): pass
    def do_GET(self):
        if self.path.startswith('/api/v1163/nasa_compute'):
            import sys, json
            sys.path.insert(0, os.path.expanduser('~/projects/GIT-BASH'))
            from v1163_radhard_sbc2_athena import get_nasa_compute_telemetry
            payload = json.dumps(get_nasa_compute_telemetry()).encode('utf-8')
            self.send_response(200)
            self.send_header('Content-Type', 'application/json')
            self.end_headers()
            self.wfile.write(payload)
            return
        if self.path.startswith('/api/v1163/athena_audit'):
            import sys, json
            sys.path.insert(0, os.path.expanduser('~/projects/GIT-BASH'))
            from v1163_radhard_sbc2_athena import get_athena_wal_audit
            payload = json.dumps(get_athena_wal_audit(12)).encode('utf-8')
            self.send_response(200)
            self.send_header('Content-Type', 'application/json')
            self.end_headers()
            self.wfile.write(payload)
            return

        con = sqlite3.connect(str(DB), timeout=10.0)
        has = lambda t: bool(con.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name=?", (t,)).fetchone())
        receipts = con.execute("SELECT ts, workflow, receipt_sha256, summary FROM wf_execution_receipts ORDER BY id DESC LIMIT 12").fetchall() if has("wf_execution_receipts") else []
        traps = con.execute("SELECT ts, exit_code, cwd, cmd FROM shell_catcher_events ORDER BY id DESC LIMIT 12").fetchall() if has("shell_catcher_events") else []
        sweeps = con.execute("SELECT ts, restarted, sc_status, net_status, io_status FROM overnight_sweeps ORDER BY id DESC LIMIT 10").fetchall() if has("overnight_sweeps") else []
        hp_hits = con.execute("SELECT ts, src_ip, src_port, payload FROM honeypot_hits ORDER BY id DESC LIMIT 8").fetchall() if has("honeypot_hits") else []
        con.close()

        r_rows = "".join(f"<tr style='border-bottom:1px solid #1e293b'><td>{r[0]}</td><td><b>{r[1]}</b></td><td><code style='color:#38bdf8'>{r[2]}</code></td><td>{r[3][:85]}</td></tr>" for r in receipts) or "<tr><td colspan='4'>No receipts yet</td></tr>"
        t_rows = "".join(f"<tr style='border-bottom:1px solid #1e293b'><td>{t[0]}</td><td style='color:#fb7185'><b>{t[1]}</b></td><td><code>{t[2]}</code></td><td><code>{t[3]}</code></td></tr>" for t in traps) or "<tr><td colspan='4'>Zero exit traps</td></tr>"
        s_rows = "".join(f"<tr style='border-bottom:1px solid #1e293b'><td>{s[0]}</td><td>{s[1]}</td><td>{s[2]}</td><td style='color:#4ade80'>{s[3]}</td><td>{s[4]}</td></tr>" for s in sweeps) or "<tr><td colspan='5'>No sweeps yet</td></tr>"
        h_rows = "".join(f"<tr style='border-bottom:1px solid #1e293b'><td>{h[0]}</td><td><b>{h[1]}</b></td><td>{h[2]}</td><td><code>{h[3]}</code></td></tr>" for h in hp_hits) or "<tr><td colspan='4'>Zero external probes</td></tr>"

        html = f"""<!doctype html><html><head><meta name="viewport" content="width=device-width,initial-scale=1"><meta http-equiv="refresh" content="12"><title>ASTRA FORENSIC VAULT :8090</title></head>
<body style="margin:0;background:#020617;color:#f8fafc;font-family:monospace">{NAV}<div style="padding:14px">
<div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:10px"><b style="color:#fbbf24;font-size:14px">ASTRA FORENSIC VAULT &amp; MERKLE RECEIPT LEDGER // :8090</b><span style="color:#4ade80;font-size:11px">GZIP HTML STREAM | ZERO RAW JSON</span></div>
<div style="background:#0f172a;border:1px solid #1e3a5f;border-radius:8px;padding:10px;margin-bottom:10px"><b style="color:#4ade80">SHA-256 WORKFLOW EXECUTION RECEIPTS ({len(receipts)})</b><table style="width:100%;font-size:11px;margin-top:6px;border-collapse:collapse"><thead><tr style="color:#94a3b8;text-align:left"><th>TIME</th><th>WORKFLOW</th><th>SHA-256</th><th>SUMMARY</th></tr></thead><tbody>{r_rows}</tbody></table></div>
<div style="background:#0f172a;border:1px solid #1e3a5f;border-radius:8px;padding:10px;margin-bottom:10px"><b style="color:#38bdf8">SENTINEL NIGHT-GUARD &amp; HEALTH SWEEPS ({len(sweeps)})</b><table style="width:100%;font-size:11px;margin-top:6px;border-collapse:collapse"><thead><tr style="color:#94a3b8;text-align:left"><th>TIME</th><th>RESTARTED</th><th>AST GUARD</th><th>NETWORK</th><th>FLASH I/O</th></tr></thead><tbody>{s_rows}</tbody></table></div>
<div style="display:grid;grid-template-columns:repeat(auto-fit,minmax(280px,1fr));gap:10px">
<div style="background:#0f172a;border:1px solid #881337;border-radius:8px;padding:10px"><b style="color:#fb7185">SHELL CATCHER NON-ZERO EXIT TRAPS</b><table style="width:100%;font-size:11px;margin-top:6px;border-collapse:collapse"><thead><tr style="color:#94a3b8;text-align:left"><th>TIME</th><th>EXIT</th><th>CWD</th><th>COMMAND</th></tr></thead><tbody>{t_rows}</tbody></table></div>
<div style="background:#0f172a;border:1px solid #065f46;border-radius:8px;padding:10px"><b style="color:#10b981">HONEYPOT :8499 PROBE LEDGER</b><table style="width:100%;font-size:11px;margin-top:6px;border-collapse:collapse"><thead><tr style="color:#94a3b8;text-align:left"><th>TIME</th><th>SRC IP</th><th>PORT</th><th>PAYLOAD</th></tr></thead><tbody>{h_rows}</tbody></table></div>
</div></div></body></html>""".encode("utf-8")
        gz = gzip.compress(html, compresslevel=6)
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Encoding", "gzip")
        self.send_header("Content-Length", str(len(gz)))
        self.end_headers()
        self.wfile.write(gz)

ThreadingHTTPServer(("0.0.0.0", PORT), ForensicHandler).serve_forever()


def load_v1108_forensic_merkle():
    import json
    p = Path.home() / "projects/GIT-BASH/telemetry/forensic_merkle_8090.json"
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else {"status": "PENDING"}


from pathlib import Path

base = Path.home() / "projects/GIT-BASH/mcp-servers"

# 1. Add reset_rf_baseline() to rf_anomaly_guard.py
guard_p = base / "rf_anomaly_guard.py"
gtxt = guard_p.read_text()
if "reset_rf_baseline" not in gtxt:
    fn = '''
def reset_rf_baseline() -> dict:
    BASELINE_FILE.unlink(missing_ok=True)
    ALERT_FILE.unlink(missing_ok=True)
    return evaluate_rf_anomalies(auto_email=False)
'''
    guard_p.write_text(gtxt.replace('if __name__ == "__main__":', fn + '\nif __name__ == "__main__":'))

# 2. Wire POST /api/rf_lock in mesh_3d.py
m3d = base / "mesh_3d.py"
mtxt = m3d.read_text()
if "/api/rf_lock" not in mtxt:
    mtxt = mtxt.replace(
        "from rf_anomaly_guard import evaluate_rf_anomalies",
        "from rf_anomaly_guard import evaluate_rf_anomalies, reset_rf_baseline",
    )
    mtxt = mtxt.replace(
        'if self.path == "/api/fsk_modem":',
        'if self.path == "/api/rf_lock": return self.send_raw(json.dumps(reset_rf_baseline()).encode(), "application/json")\n        if self.path == "/api/fsk_modem":',
    )
    m3d.write_text(mtxt)

# 3. Add RF_LOCK button to hud_3d.html and handler to hud.js
html_p = base / "hud_3d.html"
htxt = html_p.read_text()
if 'id="rf-lk"' not in htxt:
    htxt = htxt.replace(
        '<button id="fsk-rx" style="border-color:#7ef9ff;color:#7ef9ff">FSK_RX</button>',
        '<button id="fsk-rx" style="border-color:#7ef9ff;color:#7ef9ff">FSK_RX</button> <button id="rf-lk" style="border-color:#ff9100;color:#ff9100">RF_LOCK</button>',
    )
    html_p.write_text(htxt)

js_p = base / "hud.js"
jtxt = js_p.read_text()
if "rf-lk" not in jtxt:
    js_btn = """
document.getElementById('rf-lk').onclick = async () => {
  const st = document.getElementById('st');
  st.textContent = 'RF_LOCK...';
  const j = await api('/api/rf_lock', {});
  document.getElementById('tp').textContent = 'RF_BASELINE_LOCKED';
  document.getElementById('txt').value = JSON.stringify(j, null, 2);
  st.textContent = `RF_${j.known_count ?? 0}_OK`;
  poll();
};
"""
    jtxt = jtxt.replace("function draw()", js_btn + "\nfunction draw()")
    js_p.write_text(jtxt)

print("RF_LOCK_BUTTON_AND_ENDPOINT_PATCHED")

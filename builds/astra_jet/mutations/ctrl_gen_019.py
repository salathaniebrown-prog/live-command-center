import os

def _alstra_html_ui():
    p = os.path.expanduser("~/live-command-center/pc_ui.html")
    return open(p, "rb").read() if os.path.exists(p) else b"<h1>HUD MISSING</h1>"
# Auto-generated Astra/Alstra Jet Control Law (GEN-019)
GENOME = {
    "kp_pitch": 0.52,
    "kd_pitch": 0.25,
    "kp_roll": 0.56,
    "kd_roll": 0.26,
    "thrust_trim": 0.55,
    "thermal_derate": 0.85
}
TELEMETRY_SNAPSHOT = {
    "ts": 1795362798.6561472,
    "source": "astra-alstra-bus",
    "gw_8090_ok": false,
    "ing_8088_ok": false,
    "workers": "11/12",
    "host": {
        "ram_pct": 87.14,
        "load_1m": 4.991
    },
    "turbulence": 1.0,
    "thermal_pressure": 0.8714
}
FITNESS = 99.743

def compute_control(pitch_err: float, pitch_rate: float, roll_err: float, roll_rate: float, temp_ratio: float) -> dict:
    derate = 0.88 if temp_ratio > GENOME["thermal_derate"] else 1.0
    elevator = (GENOME["kp_pitch"] * pitch_err) - (GENOME["kd_pitch"] * pitch_rate)
    aileron = (GENOME["kp_roll"] * roll_err) - (GENOME["kd_roll"] * roll_rate)
    thrust = max(0.1, min(1.0, GENOME["thrust_trim"] * derate))
    return {"elevator": round(elevator, 5), "aileron": round(aileron, 5), "thrust": round(thrust, 5)}

#!/usr/bin/env python3
"""Auto-mutated Astra Jet Control Law — GEN-012"""
GEN_ID = "GEN-012"
PARAMS = {
  "kp_pitch": 0.5835,
  "kd_pitch": 0.0671,
  "kp_roll": 0.4912,
  "kd_roll": 0.2406,
  "thrust_trim": 0.7414,
  "thermal_derate": 0.8006,
  "target_alt_ft": 38000.0,
  "target_mach": 1.65
}

def compute_control(state: dict, disturbance: dict) -> dict:
    p = PARAMS
    alt_err = (p["target_alt_ft"] - state["alt_ft"]) / 4000.0
    mach_err = p["target_mach"] - state["mach"]
    pitch_cmd = max(-15.0, min(15.0, (alt_err * p["kp_pitch"] * 10.0) - (state["pitch"] * p["kd_pitch"]) + disturbance.get("pitch_gust", 0.0)))
    roll_cmd = max(-30.0, min(30.0, -(state["roll"] * p["kp_roll"]) + disturbance.get("roll_gust", 0.0) * (1.0 - p["kd_roll"])))
    throttle = max(0.25, min(1.0, p["thrust_trim"] + (mach_err * 0.45)))
    if state.get("mem_mb", 600) < 420 or state.get("temp_c", 45.0) > 65.0:
        throttle = min(throttle, p["thermal_derate"])
    return {
        "pitch_cmd": round(pitch_cmd, 4),
        "roll_cmd": round(roll_cmd, 4),
        "throttle": round(throttle, 4),
    }

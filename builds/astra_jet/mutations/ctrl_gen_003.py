#!/usr/bin/env python3
"""Auto-mutated Astra Jet Control Law — GEN-003"""
GEN_ID = "GEN-003"
PARAMS = {
  "kp_pitch": 0.5386,
  "kd_pitch": 0.0524,
  "kp_roll": 0.4746,
  "kd_roll": 0.2874,
  "thrust_trim": 0.7204,
  "thermal_derate": 0.8764,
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

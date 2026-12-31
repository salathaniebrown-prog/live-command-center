#!/usr/bin/env python3
"""Closed-Loop Fused Astra+Alstra Control Law — C0"""
GEN_ID = "GEN-3712"
PARAMS = {
  "kp_pitch": 0.3885,
  "kd_pitch": 0.2573,
  "kp_roll": 0.5756,
  "kd_roll": 0.3895,
  "thrust_trim": 0.8251,
  "thermal_derate": 0.7628
}

def step_control(state: dict, stick: dict, pods: list, hazard: float) -> dict:
    p = PARAMS
    pod_gain = 0.75 + 0.25 * (sum(1 for x in pods if x) / 4.0)
    target_pitch = stick.get("pitch", 0.0) * 12.0
    target_roll = stick.get("roll", 0.0) * 24.0
    pitch_cmd = max(-15.0, min(15.0, (target_pitch - state["pitch"]) * p["kp_pitch"] * pod_gain - state["pitch"] * p["kd_pitch"] * (1.0 + hazard * 0.4)))
    roll_cmd = max(-30.0, min(30.0, (target_roll - state["roll"]) * p["kp_roll"] * pod_gain - state["roll"] * p["kd_roll"] * (1.0 + hazard * 0.4)))
    thr = max(0.15, min(1.0, (p["thrust_trim"] * 0.55) + (stick.get("thrust", p["thrust_trim"]) * 0.45)))
    if state.get("ram_pct", 0.0) > 84.0 or state.get("temp_c", 40.0) > 65.0:
        thr = min(thr, p["thermal_derate"])
    return {"pitch_cmd": round(pitch_cmd, 4), "roll_cmd": round(roll_cmd, 4), "throttle": round(thr, 4)}

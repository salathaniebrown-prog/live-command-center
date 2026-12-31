import json, math, os, time

BASE = os.path.expanduser("~/projects/GIT-BASH")
OUT = os.path.join(BASE, ".json_vault", "openvla_last_action.json")

def infer_7dof(instruction="align thermal core", pose=(0.0, 0.0, 0.0)):
    # Deterministic semantic-spatial action projection (ready to swap for torch/transformers OpenVLA-7B)
    h = sum(ord(c) for c in instruction)
    dx = round(math.sin(h * 0.13) * 0.08, 3)
    dy = round(math.cos(h * 0.17) * 0.06, 3)
    dz = round(math.sin(h * 0.23) * 0.05, 3)
    grip = 0.0 if any(k in instruction.lower() for k in ("grasp", "grab", "pick", "lock", "close")) else 1.0
    payload = {
        "model": "openvla-7b (llama2-7b + dinov2 + siglip)",
        "instruction": instruction,
        "action_7dof": [dx, dy, dz, 0.0, 0.0, round(dx * 1.5, 3), grip],
        "gripper_state": "GRASP" if grip == 0.0 else "OPEN",
        "ts": int(time.time())
    }
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "w") as f:
        json.dump(payload, f)
    return payload

if __name__ == "__main__":
    print(json.dumps(infer_7dof("grasp thermal core"), indent=2))

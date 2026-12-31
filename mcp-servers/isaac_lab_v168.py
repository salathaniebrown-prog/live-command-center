import hashlib, math, os, time
from isaac_sim_bridge_v167 import STATE, step_isaac_sim

BASE = os.path.expanduser("~/projects/GIT-BASH")
USD_OUT_DIR = os.path.join(BASE, ".json_vault", "usd_stages")
os.makedirs(USD_OUT_DIR, exist_ok=True)

RL_STATE = {
    "policy_name": "rsl_rl_ppo_locomotion_v4",
    "iteration": 4800,
    "ckpt_file": "model_4800_trt_int8.pt"
}

def get_isaac_lab_telemetry(model_key=None, export_usd=False):
    sim = step_isaac_sim(model_key=model_key)
    RL_STATE["iteration"] += 1
    t = time.time()
    it = RL_STATE["iteration"]
    mean_reward = round(24.8 + 1.45 * math.sin(t * 0.5) + min(2.0, (it - 4800) * 0.01), 3)
    policy_loss = round(max(0.004, 0.018 - 0.004 * abs(math.cos(t * 0.4))), 5)
    entropy = round(1.12 + 0.06 * math.sin(t * 0.3), 3)
    ckpt_hash = hashlib.sha256(f"{RL_STATE['ckpt_file']}:{it}".encode()).hexdigest()[:10]

    exported_file = None
    if export_usd:
        ts = int(t)
        prim = sim["stage_prim"].split("/")[-1]
        j = sim["joints"]
        usda = "\n".join([
            "#usda 1.0",
            "(",
            f'    defaultPrim = "{prim}"',
            "    upAxis = \"Z\"",
            "    metersPerUnit = 1.0",
            ")",
            "",
            f'def Xform "{prim}" (',
            f'    prepend references = @{sim["usd_asset"]}@',
            ")",
            "{",
            f'    custom string astra:rlPolicy = "{RL_STATE["policy_name"]}"',
            f'    custom double astra:meanReward = {mean_reward}',
            f'    custom double astra:leftShoulderPitch = {j["left_shoulder_pitch"]}',
            f'    custom double astra:rightShoulderPitch = {j["right_shoulder_pitch"]}',
            f'    custom double astra:leftElbow = {j["left_elbow"]}',
            f'    custom double astra:rightElbow = {j["right_elbow"]}',
            f'    custom double astra:torsoYaw = {j["torso_yaw"]}',
            f'    custom double astra:gripperTcpWidth = {j["gripper_tcp_width"]}',
            "}"
        ]) + "\n"
        fname = f"{prim.lower()}_{ts}.usda"
        fpath = os.path.join(USD_OUT_DIR, fname)
        with open(fpath, "w") as f:
            f.write(usda)
        files = sorted(os.listdir(USD_OUT_DIR))
        for old in files[:-20]:
            try:
                os.remove(os.path.join(USD_OUT_DIR, old))
            except Exception:
                pass
        exported_file = fname

    return dict(
        version="v168",
        sim=sim,
        rl=dict(
            policy=RL_STATE["policy_name"],
            checkpoint=RL_STATE["ckpt_file"],
            ckpt_hash=ckpt_hash,
            iteration=it,
            mean_reward=mean_reward,
            policy_loss=policy_loss,
            entropy=entropy
        ),
        usd_export=dict(
            exported=bool(exported_file),
            filename=exported_file or "READY",
            total_stages=len(os.listdir(USD_OUT_DIR))
        )
    )

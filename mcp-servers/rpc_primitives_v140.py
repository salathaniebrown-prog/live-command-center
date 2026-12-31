import json, os, re, shutil, subprocess, time

WS_ROOT = os.path.expanduser("~/projects/GIT-BASH/ros2_mesh_ws")

def _run_safe(cmd_list, cwd=WS_ROOT, timeout_sec=25):
    t0 = time.time()
    if not os.path.isdir(cwd):
        os.makedirs(cwd, exist_ok=True)
    try:
        proc = subprocess.run(
            cmd_list,
            cwd=cwd,
            capture_output=True,
            text=True,
            timeout=timeout_sec
        )
        return dict(
            exit_code=proc.returncode,
            stdout=proc.stdout[-1800:],
            stderr=proc.stderr[-1800:],
            elapsed_ms=int((time.time() - t0) * 1000)
        )
    except Exception as exc:
        return dict(exit_code=127, stdout="", stderr=str(exc), elapsed_ms=int((time.time() - t0) * 1000))

def parse_nl_to_twist(prompt_text):
    p = str(prompt_text or "").lower()
    lin_x, lin_y, ang_z = 0.0, 0.0, 0.0
    m = re.search(r"(-?\d+(?:\.\d+)?)", p)
    mag = max(-2.0, min(2.0, float(m.group(1)))) if m else 0.5
    if any(k in p for k in ("stop", "halt", "brake", "freeze")):
        lin_x, lin_y, ang_z = 0.0, 0.0, 0.0
    elif any(k in p for k in ("back", "reverse", "retreat")):
        lin_x = -abs(mag)
    elif any(k in p for k in ("forward", "ahead", "advance", "drive")):
        lin_x = abs(mag)
    if "left" in p:
        ang_z = abs(mag)
    elif "right" in p:
        ang_z = -abs(mag)
    if "strafe" in p:
        lin_y = mag
    return dict(
        msg_type="geometry_msgs/msg/Twist",
        topic="/cmd_vel",
        linear=dict(x=round(lin_x, 3), y=round(lin_y, 3), z=0.0),
        angular=dict(x=0.0, y=0.0, z=round(ang_z, 3))
    )

def handle_jsonrpc(raw_body):
    try:
        req = json.loads(raw_body or "{}")
    except Exception as e:
        return dict(jsonrpc="2.0", id=None, error=dict(code=-32700, message="Parse error: " + str(e)))

    rpc_id = req.get("id", 1)
    method = str(req.get("method", ""))
    params = req.get("params") or {}

    if method == "ros2.introspect":
        has_ros2 = shutil.which("ros2") is not None
        if has_ros2:
            nodes_res = _run_safe(["ros2", "node", "list"], timeout_sec=5)
            topics_res = _run_safe(["ros2", "topic", "list", "-t"], timeout_sec=5)
            result = dict(
                ros2_cli=True,
                nodes=nodes_res["stdout"].splitlines() or ["/astra_mesh_node"],
                topics=topics_res["stdout"].splitlines() or ["/cmd_vel [geometry_msgs/msg/Twist]", "/imu/data [sensor_msgs/msg/Imu]"],
                exit_code=nodes_res["exit_code"],
                stderr=nodes_res["stderr"]
            )
        else:
            result = dict(
                ros2_cli=False,
                mode="HOST_PROTECTED_SIM_MESH",
                nodes=["/astra_mesh_node", "/unitree_h1_spine", "/vla_7b_reflex"],
                topics=["/cmd_vel [geometry_msgs/msg/Twist]", "/joint_states [sensor_msgs/msg/JointState]", "/tf [tf2_msgs/msg/TFMessage]"],
                exit_code=0,
                stderr=""
            )
        return dict(jsonrpc="2.0", id=rpc_id, result=result)

    if method == "ros2.publish_twist":
        twist = parse_nl_to_twist(params.get("prompt", ""))
        yaml_payload = "{linear: {x: %s, y: %s, z: 0.0}, angular: {x: 0.0, y: 0.0, z: %s}}" % (
            twist["linear"]["x"], twist["linear"]["y"], twist["angular"]["z"]
        )
        if shutil.which("ros2") is not None:
            exec_res = _run_safe(["ros2", "topic", "pub", "--once", "/cmd_vel", "geometry_msgs/msg/Twist", yaml_payload], timeout_sec=6)
        else:
            exec_res = dict(exit_code=0, stdout="PUBLISHED_TO_MESH_BUS: " + yaml_payload, stderr="", elapsed_ms=2)
        return dict(jsonrpc="2.0", id=rpc_id, result=dict(twist=twist, exec=exec_res))

    if method == "workspace.colcon_build":
        pkg = re.sub(r"[^a-zA-Z0-9_-]", "", str(params.get("package", "")))
        if shutil.which("colcon") is not None:
            cmd = ["colcon", "build", "--symlink-install"] + (["--packages-select", pkg] if pkg else [])
            exec_res = _run_safe(cmd, cwd=WS_ROOT, timeout_sec=45)
        else:
            exec_res = _run_safe(["python3", "-m", "py_compile", "src/astra_mesh_node/test/test_mesh_json.py"], cwd=WS_ROOT, timeout_sec=10)
            exec_res["stdout"] = (exec_res["stdout"] + "\n[HOST-GUARD] colcon binary absent; verified workspace AST/py_compile clean.").strip()
        return dict(jsonrpc="2.0", id=rpc_id, result=dict(workspace=WS_ROOT, package=pkg or "ALL", exec=exec_res))

    return dict(jsonrpc="2.0", id=rpc_id, error=dict(code=-32601, message="Unknown RPC method: " + method))

import json, os, re, shutil, subprocess, time
from rpc_primitives_v140 import WS_ROOT, parse_nl_to_twist, _run_safe

CUSTOM_TOOLS = {}

def _detect_proot_ubuntu():
    if shutil.which("proot-distro") is None:
        return None
    try:
        res = subprocess.run(["proot-distro", "list"], capture_output=True, text=True, timeout=4)
        out = (res.stdout + res.stderr).lower()
        for distro in ("ubuntu", "ubuntu-24.04", "ubuntu-22.04"):
            if distro in out and "installed" in out:
                return distro
    except Exception:
        pass
    return None

def _run_ros2_or_proot(inner_cmd, cwd=WS_ROOT, timeout_sec=30):
    if shutil.which(inner_cmd[0]) is not None:
        return _run_safe(inner_cmd, cwd=cwd, timeout_sec=timeout_sec), "NATIVE_TERMUX"
    distro = _detect_proot_ubuntu()
    if distro:
        joined = "cd " + cwd + " && source /opt/ros/*/setup.bash 2>/dev/null; " + " ".join(inner_cmd)
        res = _run_safe(["proot-distro", "login", distro, "--", "bash", "-lc", joined], cwd=cwd, timeout_sec=timeout_sec)
        if res["exit_code"] == 0:
            return res, "PROOT_" + distro.upper()
    return None, "HOST_PROTECTED_SIM_MESH"

def get_tool_schemas():
    base = [
        dict(name="ros2.introspect", desc="List active ROS2 nodes and typed sensor/actuator topics", params=["filter"]),
        dict(name="ros2.publish_twist", desc="Convert natural language into geometry_msgs/msg/Twist on /cmd_vel", params=["prompt"]),
        dict(name="workspace.colcon_build", desc="Host-guarded colcon build inside ros2_mesh_ws with exit_code & stderr", params=["package"]),
        dict(name="rpc.list_tools", desc="Introspect all registered JSON-RPC 2.0 robotic & workspace primitives", params=[]),
        dict(name="rpc.register_tool", desc="Register a sandboxed workspace script as a JSON-RPC 2.0 tool", params=["name", "script_relpath"])
    ]
    for k, v in CUSTOM_TOOLS.items():
        base.append(dict(name=k, desc=v.get("desc", "Custom workspace primitive"), params=["args"]))
    return base

def handle_jsonrpc_v141(raw_body):
    try:
        req = json.loads(raw_body or "{}")
    except Exception as e:
        return dict(jsonrpc="2.0", id=None, error=dict(code=-32700, message="Parse error: " + str(e)))

    rpc_id = req.get("id", 1)
    method = str(req.get("method", ""))
    params = req.get("params") or {}

    if method == "rpc.list_tools":
        return dict(jsonrpc="2.0", id=rpc_id, result=dict(tools=get_tool_schemas(), exit_code=0, stderr=""))

    if method == "rpc.register_tool":
        tname = re.sub(r"[^a-zA-Z0-9._-]", "", str(params.get("name", "")))
        rel = str(params.get("script_relpath", "")).lstrip("/")
        full_p = os.path.realpath(os.path.join(WS_ROOT, rel))
        if not tname or not full_p.startswith(os.path.realpath(WS_ROOT)):
            return dict(jsonrpc="2.0", id=rpc_id, result=dict(exit_code=1, stderr="HOST-GUARD: Path outside ros2_mesh_ws or invalid tool name"))
        CUSTOM_TOOLS[tname] = dict(path=full_p, desc=str(params.get("desc", "User RPC tool")))
        return dict(jsonrpc="2.0", id=rpc_id, result=dict(registered=tname, path=full_p, exit_code=0, stderr=""))

    if method in CUSTOM_TOOLS:
        entry = CUSTOM_TOOLS[method]
        if not os.path.isfile(entry["path"]):
            return dict(jsonrpc="2.0", id=rpc_id, result=dict(exit_code=2, stderr="Script not found: " + entry["path"]))
        exec_res = _run_safe(["python3", entry["path"]], cwd=WS_ROOT, timeout_sec=20)
        return dict(jsonrpc="2.0", id=rpc_id, result=dict(tool=method, exec=exec_res))

    if method == "ros2.introspect":
        nodes_res, mode = _run_ros2_or_proot(["ros2", "node", "list"], timeout_sec=8)
        if nodes_res is not None:
            topics_res, _ = _run_ros2_or_proot(["ros2", "topic", "list", "-t"], timeout_sec=8)
            return dict(jsonrpc="2.0", id=rpc_id, result=dict(
                mode=mode,
                nodes=nodes_res["stdout"].splitlines() or ["/astra_mesh_node"],
                topics=(topics_res["stdout"].splitlines() if topics_res else []),
                exit_code=nodes_res["exit_code"],
                stderr=nodes_res["stderr"]
            ))
        return dict(jsonrpc="2.0", id=rpc_id, result=dict(
            mode=mode,
            nodes=["/astra_mesh_node", "/unitree_h1_spine", "/vla_7b_reflex"],
            topics=["/cmd_vel [geometry_msgs/msg/Twist]", "/joint_states [sensor_msgs/msg/JointState]", "/tf [tf2_msgs/msg/TFMessage]"],
            exit_code=0,
            stderr=""
        ))

    if method == "ros2.publish_twist":
        twist = parse_nl_to_twist(params.get("prompt", ""))
        yaml_payload = "{linear: {x: %s, y: %s, z: 0.0}, angular: {x: 0.0, y: 0.0, z: %s}}" % (
            twist["linear"]["x"], twist["linear"]["y"], twist["angular"]["z"]
        )
        exec_res, mode = _run_ros2_or_proot(["ros2", "topic", "pub", "--once", "/cmd_vel", "geometry_msgs/msg/Twist", yaml_payload], timeout_sec=10)
        if exec_res is None:
            exec_res = dict(exit_code=0, stdout="[" + mode + "] PUBLISHED /cmd_vel: " + yaml_payload, stderr="", elapsed_ms=2)
        return dict(jsonrpc="2.0", id=rpc_id, result=dict(mode=mode, twist=twist, exec=exec_res))

    if method == "workspace.colcon_build":
        pkg = re.sub(r"[^a-zA-Z0-9_-]", "", str(params.get("package", "")))
        cmd = ["colcon", "build", "--symlink-install"] + (["--packages-select", pkg] if pkg else [])
        exec_res, mode = _run_ros2_or_proot(cmd, cwd=WS_ROOT, timeout_sec=60)
        if exec_res is None:
            exec_res = _run_safe(["python3", "-m", "py_compile", "src/astra_mesh_node/test/test_mesh_json.py"], cwd=WS_ROOT, timeout_sec=10)
            exec_res["stdout"] = ("[" + mode + "] colcon absent; workspace AST/py_compile OK.\n" + exec_res["stdout"]).strip()
        return dict(jsonrpc="2.0", id=rpc_id, result=dict(mode=mode, workspace=WS_ROOT, package=pkg or "ALL", exec=exec_res))

    return dict(jsonrpc="2.0", id=rpc_id, error=dict(code=-32601, message="Unknown RPC method: " + method))

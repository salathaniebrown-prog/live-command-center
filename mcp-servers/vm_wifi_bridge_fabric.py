
_prev_net_rpc = handle_wifi_bridge_rpc
def handle_wifi_bridge_rpc(method, params=None):
    if method == "net.host_script":
        sp = pathlib.Path.home() / "projects/GIT-BASH/mcp-servers/setup_br0_vbox_usb_wifi.sh"
        return {"ok": True, "path": str(sp), "script": sp.read_text() if sp.exists() else ""}
    return _prev_net_rpc(method, params)

_prev_net_rpc = handle_wifi_bridge_rpc
def handle_wifi_bridge_rpc(method, params=None):
    if method == "net.host_script":
        sp = pathlib.Path.home() / "projects/GIT-BASH/mcp-servers/setup_br0_vbox_usb_wifi.sh"
        return {"ok": True, "path": str(sp), "script": sp.read_text() if sp.exists() else ""}
    return _prev_net_rpc(method, params)

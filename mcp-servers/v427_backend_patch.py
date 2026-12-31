import pathlib

p = pathlib.Path.home() / "projects/GIT-BASH/mcp-servers/chronicles_v13_8355.py"
txt = p.read_text()

if "/api/v13/mission_bus" not in txt:
    bus_fn = '''
def v427_handle_get(path, query_dict):
    if path != "/api/v13/mission_bus":
        return None
    import urllib.request, urllib.parse, json, sqlite3, subprocess, os, time
    from concurrent.futures import ThreadPoolExecutor

    root = os.path.expanduser("~/projects/GIT-BASH")
    prefix_tmp = os.path.join(os.environ.get("PREFIX", "/data/data/com.termux/files/usr"), "tmp")
    db_path = os.path.join(root, "astra_v343_worlds.db")

    fleet = [
        ("8355", "Chronicles V13", "mcp-servers/chronicles_v13_8355.py"),
        ("8350", "Master Cmd", "mcp-servers/astra_master_8350.py"),
        ("8340", "Nexus NB-07", "mcp-servers/nexus_nb07_8340.py"),
        ("8335", "Exec Lab", "mcp-servers/astra_lab_8335.py"),
        ("8330", "UE6 / NDFC", "mcp-servers/ue6_datacenter_8330.py"),
        ("8325", "HyperMesh", "mcp-servers/hypermesh_8325.py"),
        ("8321", "Mesh 3D", "mcp-servers/mesh_3d.py"),
        ("8310", "ROS2 RPC", "git_bash_mcp.py"),
    ]

    heal = query_dict.get("heal", "0") == "1"
    directive = query_dict.get("directive", "").strip()

    def probe(item):
        port, label, script = item
        url = f"http://localhost:{port}/"
        online = False
        try:
            with urllib.request.urlopen(url, timeout=0.45) as r:
                online = r.status < 500
        except Exception:
            online = False
        respawned = False
        if not online and heal:
            full_script = os.path.join(root, script)
            if os.path.exists(full_script):
                log_f = os.path.join(prefix_tmp, f"astra_bus_{port}.log")
                subprocess.Popen(
                    ["nohup", "python3", "-u", full_script],
                    stdout=open(log_f, "a"),
                    stderr=subprocess.STDOUT,
                    start_new_session=True,
                )
                respawned = True
        return {"port": port, "label": label, "online": online, "respawned": respawned}

    with ThreadPoolExecutor(max_workers=8) as ex:
        nodes = list(ex.map(probe, fleet))

    forwarded = []
    if directive:
        ts = time.strftime("%Y-%m-%d %H:%M:%S")
        try:
            con = sqlite3.connect(db_path, timeout=2.0)
            con.execute("CREATE TABLE IF NOT EXISTS v427_mission_bus (id INTEGER PRIMARY KEY AUTOINCREMENT, ts TEXT, directive TEXT, online_count INTEGER)")
            up_cnt = sum(1 for n in nodes if n["online"])
            con.execute("INSERT INTO v427_mission_bus (ts, directive, online_count) VALUES (?, ?, ?)", (ts, directive, up_cnt))
            con.commit()
            con.close()
        except Exception:
            pass
        q_enc = urllib.parse.quote(directive)
        for target_url in (
            f"http://localhost:8325/api/pulse?cmd={q_enc}",
            f"http://localhost:8350/api/master/ping?msg={q_enc}",
            f"http://localhost:8330/api/dc/ping?msg={q_enc}",
            f"http://localhost:8088/api/ping?msg={q_enc}",
        ):
            try:
                with urllib.request.urlopen(target_url, timeout=0.35) as r:
                    if r.status < 500:
                        forwarded.append(target_url.split("/api")[0])
            except Exception:
                pass

    return 200, json.dumps({
        "ok": True,
        "ts": time.strftime("%H:%M:%S"),
        "online": sum(1 for n in nodes if n["online"]),
        "total": len(nodes),
        "nodes": nodes,
        "directive": directive,
        "forwarded": forwarded,
    })
'''
    txt = txt.replace("class ", bus_fn + "\nclass ", 1)
    hook = '''
        _v427_res = v427_handle_get(parsed.path, dict(urllib.parse.parse_qsl(parsed.query)))
        if _v427_res is not None:
            self.send_response(_v427_res[0])
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            self.wfile.write(_v427_res[1].encode())
            return
'''
    txt = txt.replace("parsed = urllib.parse.urlparse(self.path)", "parsed = urllib.parse.urlparse(self.path)\n" + hook, 1)
    p.write_text(txt)
    print("PATCHED_BACKEND_V427")
else:
    print("ALREADY_PATCHED_BACKEND_V427")

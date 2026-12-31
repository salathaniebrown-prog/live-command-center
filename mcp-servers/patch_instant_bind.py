from pathlib import Path

m3d = Path.home() / "projects/GIT-BASH/mcp-servers/mesh_3d.py"
txt = m3d.read_text()

old_main = """if __name__ == "__main__":
    ensure_keys()
    generate_client_config()
    snap()
    threading.Thread(target=lambda: ThreadingHTTPServer(("0.0.0.0", MIRROR_PORT), ReadOnlyHandler).serve_forever(), daemon=True).start()
    ThreadingHTTPServer(("127.0.0.1", PORT), H).serve_forever()"""

new_main = """class FastHTTPServer(ThreadingHTTPServer):
    allow_reuse_address = True

if __name__ == "__main__":
    ensure_keys()
    generate_client_config()
    threading.Thread(target=snap, daemon=True).start()
    threading.Thread(target=lambda: FastHTTPServer(("0.0.0.0", MIRROR_PORT), ReadOnlyHandler).serve_forever(), daemon=True).start()
    FastHTTPServer(("127.0.0.1", PORT), H).serve_forever()"""

if old_main in txt:
    m3d.write_text(txt.replace(old_main, new_main))
    print("INSTANT_BIND_PATCHED_OK")
else:
    print("MAIN_ALREADY_CUSTOMIZED")

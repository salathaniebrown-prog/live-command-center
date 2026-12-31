from pathlib import Path

m3d = Path.home() / "projects/GIT-BASH/mcp-servers/mesh_3d.py"
txt = m3d.read_text()

idx = txt.find('if __name__ == "__main__":')
if idx != -1:
    fast_main = '''class FastHTTPServer(ThreadingHTTPServer):
    allow_reuse_address = True

if __name__ == "__main__":
    ensure_keys()
    generate_client_config()
    threading.Thread(target=snap, daemon=True).start()
    threading.Thread(target=lambda: FastHTTPServer(("0.0.0.0", MIRROR_PORT), ReadOnlyHandler).serve_forever(), daemon=True).start()
    FastHTTPServer(("127.0.0.1", PORT), H).serve_forever()
'''
    m3d.write_text(txt[:idx] + fast_main)
    print("FORCE_FAST_BIND_OK")

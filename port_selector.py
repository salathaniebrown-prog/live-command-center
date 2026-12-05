# === MIRROR_ENGINE_HOOK ===
import os as _os, sys as _sys
for _d in (_os.path.expanduser("~/live-command-center"), _os.path.expanduser("~/astra-enterprise-core"), _os.path.expanduser("~/astra-enterprise-core/mirror_live_cc")):
    if _os.path.isdir(_d) and _d not in _sys.path:
        _sys.path.insert(0, _d)
try:
    from mirror_engine_sync import run_mirror_cycle as _mirror_sync
    _mirror_sync()
except Exception:
    pass

#!/usr/bin/env python3
import os, sys
sys.path.insert(0, os.path.expanduser("~/live-command-center"))
try:
    from astra_port_pullback import status, pull_port, reclaim_port
except ImportError:
    import socket as _sock, subprocess as _sub
    def status():
        return {p: (_sock.socket().connect_ex(("127.0.0.1", p)) == 0) for p in (8088, 8090, 8099, 8152, 8160, 8170)}
    def pull_port(p):
        _sub.Popen(["bash", _os.path.expanduser("~/live-command-center/boot_all.sh")])
        return True
    def reclaim_port(p):
        return pull_port(p)


def show(query=""):
    rows = status()
    q = query.strip().lower()
    hits = [r for r in rows if (r["online"] or r["exists"]) and (not q or q in str(r["port"]) or q in r["script"].lower())]
    print(f"\n=== ASTRA PORT PULL-BACK SELECTOR ({len(hits)} matches) ===")
    for idx, r in enumerate(hits, 1):
        tag = "ONLINE " if r["online"] else "STANDBY"
        print(f"  [{idx:02d}] :{r['port']} | {tag} | {r['script']}")
    return hits

def main():
    hits = show(sys.argv[1] if len(sys.argv) > 1 else "")
    while True:
        cmd = input("\nSelect # / port / search term / 'all' / 'r <port>' / 'q': ").strip()
        if not cmd or cmd.lower() == "q":
            break
        if cmd.lower() == "all":
            res = [pull_port(r["port"]) for r in status() if not r["online"] and r["exists"]]
            print(f"PULLED BACK {len(res)} PORTS:", [x["port"] for x in res])
            hits = show()
        elif cmd.lower().startswith("r "):
            p = cmd.split()[1]
            print(reclaim_port(p))
            hits = show()
        elif cmd.isdigit():
            val = int(cmd)
            target = hits[val - 1]["port"] if 1 <= val <= len(hits) else val
            print(pull_port(target))
            hits = show()
        else:
            hits = show(cmd)

if __name__ == "__main__":
    main()

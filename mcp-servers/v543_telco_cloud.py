import json, py_compile, random, time
from pathlib import Path

REPO = Path.home() / "projects" / "GIT-BASH"
STAT = REPO / "static"

def sync_telco_cloud():
    sites = 2048 + random.randint(0, 64)
    ops = [
        {"id":"OP-ALPHA (MOCN-01)","sites":540,"prb_pct":round(random.uniform(62,78),1),"dl_gbps":round(random.uniform(41,49),1)},
        {"id":"OP-BETA  (MOCN-02)","sites":528,"prb_pct":round(random.uniform(58,74),1),"dl_gbps":round(random.uniform(38,46),1)},
        {"id":"OP-GAMMA (MOCN-03)","sites":512,"prb_pct":round(random.uniform(55,71),1),"dl_gbps":round(random.uniform(35,44),1)},
        {"id":"OP-DELTA (MOCN-04)","sites":sites - 1580,"prb_pct":round(random.uniform(51,69),1),"dl_gbps":round(random.uniform(32,41),1)}
    ]
    state = {
        "version": "v543",
        "stack": "OPEN-RAN // CLOUD-NATIVE EPC (ZERO PROPRIETARY VENDOR)",
        "shared_4g_sites": sites,
        "operators": 4,
        "cplane_ms": round(random.uniform(6.4, 9.8), 2),
        "total_dl_gbps": round(sum(o["dl_gbps"] for o in ops), 1),
        "slices": ops,
        "ts": time.time()
    }
    (STAT / "v543_telco_cloud.json").write_text(json.dumps(state))
    return state

if __name__ == "__main__":
    py_compile.compile(__file__, doraise=True)
    s = sync_telco_cloud()
    print(f"V543_TELCO_CLOUD // SITES={s['shared_4g_sites']} // OPS={s['operators']} // DL={s['total_dl_gbps']}Gbps")

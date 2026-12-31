import json, py_compile, time
from pathlib import Path
import v538_crossfeed

REPO = Path.home() / "projects" / "GIT-BASH"
STAT = REPO / "static"
REPORTS = REPO / "reports"

def build_ue5_usda(syn):
    u = syn["unified_5d_tensor"]
    usda = (
        '#usda 1.0\n(\n    defaultPrim = "AstraSupercomputerHall"\n    upAxis = "Z"\n)\n'
        'def Xform "AstraSupercomputerHall"\n{\n'
        f'    custom double spatial_flux = {u["spatial_flux"]}\n'
        f'    custom double coherence_idx = {u["coherence_idx"]}\n'
        f'    custom string pqc_kem_anchor = "{u["kem_anchor"]}"\n'
        '    def Xform "Aisle_01_Astra177B" { double3 xformOp:translate = (-1200, 0, 0) }\n'
        '    def Xform "Aisle_02_OpenVLA_30Node" { double3 xformOp:translate = (1200, 0, 0) }\n'
        '    def Xform "QuantumCore_5D_Reactor" { double3 xformOp:translate = (0, 2400, 0) }\n'
        '}\n'
    )
    REPORTS.mkdir(parents=True, exist_ok=True)
    out = REPORTS / "astra_ue5_datacenter_twin.usda"
    out.write_text(usda)
    return out.name

def sync_hall():
    syn = v538_crossfeed.synthesize_5d()
    usda_name = build_ue5_usda(syn)
    hall = {
        "ts": time.time(),
        "usda_file": usda_name,
        "flux": syn["unified_5d_tensor"]["spatial_flux"],
        "coh": syn["unified_5d_tensor"]["coherence_idx"],
        "racks": [
            {"id":"RACK-01 // ASTRA-177B","port":8330,"kw":38.4,"col":"#00ffcc"},
            {"id":"RACK-02 // OPENVLA-7B","port":8335,"kw":34.1,"col":"#4ade80"},
            {"id":"RACK-03 // PQC-KEM1024","port":8340,"kw":29.8,"col":"#facc15"},
            {"id":"RACK-04 // HDC-10KBIT","port":8350,"kw":36.2,"col":"#a78bfa"},
            {"id":"RACK-05 // FORENSIC-AST","port":8090,"kw":31.5,"col":"#38bdf8"},
            {"id":"RACK-06 // 30-NODE MESH","port":8321,"kw":40.0,"col":"#fb923c"}
        ]
    }
    (STAT / "v539_ue5_hall.json").write_text(json.dumps(hall))
    return hall

if __name__ == "__main__":
    py_compile.compile(__file__, doraise=True)
    print("V539_UE5_TWIN:", sync_hall()["usda_file"])

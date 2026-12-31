import time, json
from pathlib import Path

ROOT = Path.home() / "projects" / "GIT-BASH"
EXPORT_DIR = ROOT / "backups"
EXPORT_DIR.mkdir(parents=True, exist_ok=True)

def build_usda_scene():
    ts = int(time.time())
    lines = [
        "#usda 1.0",
        "(",
        '    defaultPrim = "AstraDatacenterTwin"',
        '    doc = "Rosh IT Solutions / Astra 15-GW Datacenter Twin (Greensboro NC 36.07N 79.79W)"',
        "    metersPerUnit = 1.0",
        '    upAxis = "Y"',
        ")",
        "",
        'def Xform "AstraDatacenterTwin"',
        "{",
        '    def Cube "Floor_PolishedConcrete"',
        "    {",
        "        double3 xformOp:scale = (24.0, 0.05, 48.0)",
        "        double3 xformOp:translate = (0.0, -0.025, -6.0)",
        '        uniform token[] xformOpOrder = ["xformOp:translate", "xformOp:scale"]',
        "    }",
        '    def Cube "RDS_MicroPod_GoldGlass"',
        "    {",
        "        double3 xformOp:scale = (2.4, 3.0, 7.6)",
        "        double3 xformOp:translate = (3.2, 1.5, -1.2)",
        '        uniform token[] xformOpOrder = ["xformOp:translate", "xformOp:scale"]',
        "    }",
        '    def Cube "Workstation_AMD_MI350P_CDNA4"',
        "    {",
        "        double3 xformOp:scale = (1.25, 2.2, 1.6)",
        "        double3 xformOp:translate = (-2.8, 1.1, 6.2)",
        '        uniform token[] xformOpOrder = ["xformOp:translate", "xformOp:scale"]',
        "    }",
        '    def Cylinder "Coolant_ClosedLoop_Glycol_Supply"',
        "    {",
        "        double radius = 0.11",
        "        double height = 40.0",
        "        double3 xformOp:translate = (-1.1, 4.4, -6.0)",
        '        uniform token[] xformOpOrder = ["xformOp:translate"]',
        "    }",
        '    def Cylinder "Coolant_ClosedLoop_Glycol_Return"',
        "    {",
        "        double radius = 0.11",
        "        double height = 40.0",
        "        double3 xformOp:translate = (1.1, 4.4, -6.0)",
        '        uniform token[] xformOpOrder = ["xformOp:translate"]',
        "    }"
    ]
    for i in range(12):
        z = round(5.0 - i * 2.1, 2)
        for side, x in (("L", -2.8), ("R", 2.8)):
            if side == "R" and 1 <= i <= 4:
                continue
            lines.extend([
                f'    def Cube "Rack_16xH100_{side}{i+1}"',
                "    {",
                "        double3 xformOp:scale = (1.1, 2.8, 1.8)",
                f"        double3 xformOp:translate = ({x}, 1.4, {z})",
                '        uniform token[] xformOpOrder = ["xformOp:translate", "xformOp:scale"]',
                "    }"
            ])
    lines.append("}")
    usda_txt = "\n".join(lines) + "\n"
    out_file = EXPORT_DIR / "astra_datacenter_twin.usda"
    out_file.write_text(usda_txt)
    return {
        "ok": True,
        "ts": ts,
        "file": str(out_file),
        "bytes": len(usda_txt),
        "targets": ["Xcode RealityKit (.usda)", "Unity AR Foundation (JSON/USD)"],
        "coords": "36.07N 79.79W",
        "usda": usda_txt
    }

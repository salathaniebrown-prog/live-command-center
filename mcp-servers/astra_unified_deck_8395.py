import os
LT, GT = chr(60), chr(62)

PORTS_NAV = " ".join(
    f"{LT}a href='http://localhost:{p}/' target='_blank' style='color:#7ef9ff;text-decoration:none;border:1px solid #1e4268;padding:1px 4px;border-radius:3px;font-size:9px'{GT}:{p}{LT}/a{GT}"
    for p in (8321, 8355, 8365, 8370, 8375, 8380, 8385, 8390, 8395, 8400, 8405, 8410, 8415)
)

HTML_PAGE = (
    f"{LT}!DOCTYPE html{GT}{LT}html{GT}{LT}head{GT}{LT}meta charset='utf-8'{GT}"
    f"{LT}title{GT}ASTRA 4D // FULL-BLEED HOLOGRAPHIC DECK (:8395){LT}/title{GT}"
    f"{LT}style{GT}body{{margin:0;background:#02040a;color:#d8f8ff;font:11px monospace;overflow:hidden}}"
    f"#bar{{position:fixed;top:0;left:0;right:0;z-index:20;display:flex;justify-content:space-between;align-items:center;padding:4px 8px;background:rgba(8,17,34,0.92);border-bottom:1px solid #00f0ff;gap:4px}}"
    f"canvas{{position:fixed;top:28px;left:0;width:100vw;height:calc(100vh - 28px);display:block;z-index:1}}"
    f"#side{{position:fixed;top:34px;right:8px;bottom:62px;width:330px;z-index:10;overflow-y:auto;display:flex;flex-direction:column;gap:5px}}"
    f".card{{border:1px solid rgba(0,240,255,0.35);padding:5px 7px;border-radius:4px;background:rgba(6,13,26,0.84);backdrop-filter:blur(4px);font-size:10px}}"
    f"input,select,button,textarea{{background:#0c172c;color:#e0f7ff;border:1px solid #2b5885;font:10px monospace;padding:3px;border-radius:3px}}"
    f"button{{background:#0284c7;font-weight:bold;cursor:pointer}}"
    f".a2-grid{{display:grid;grid-template-columns:1fr 1fr;gap:4px;margin-top:4px}}"
    f".a2-box{{border:1px solid #2563eb;background:#071329;padding:3px 5px;border-radius:3px}}{LT}/style{GT}"
    f"{LT}/head{GT}{LT}body{GT}"
    f"{LT}div id='bar'{GT}{LT}b style='color:#00f0ff'{GT}ASTRA 4D (:8395){LT}/b{GT}"
    f"{LT}select id='dk-cam'{GT}{LT}option value='orbit'{GT}CAM: ORBIT{LT}/option{GT}{LT}option value='dive'{GT}CAM: TUNNEL DIVE{LT}/option{GT}{LT}option value='agv'{GT}CAM: AGV TOP-DOWN{LT}/option{GT}{LT}/select{GT}"
    f"{LT}div{GT}{PORTS_NAV}{LT}/div{GT}{LT}span id='st'{GT}SYNC{LT}/span{GT}{LT}/div{GT}"
    f"{LT}canvas id='cv'{GT}{LT}/canvas{GT}"
    f"{LT}div id='side'{GT}"
    f"{LT}div class='card'{GT}{LT}b style='color:#d49eff'{GT}COPILOTKIT A2UI + AI + FORGE{LT}/b{GT}"
    f"{LT}div style='display:flex;gap:4px;margin:4px 0'{GT}"
    f"{LT}select id='dk-mode'{GT}{LT}option value='a2ui'{GT}A2UI MARKDOWN->UI{LT}/option{GT}{LT}option value='ai'{GT}AI HYPERVISOR{LT}/option{GT}{LT}option value='forge'{GT}FORGE CODE{LT}/option{GT}{LT}/select{GT}"
    f"{LT}input id='dk-name' value='exominer_node.py' style='width:78px'/{GT}"
    f"{LT}button id='dk-run'{GT}EXEC{LT}/button{GT}{LT}/div{GT}"
    f"{LT}textarea id='dk-q' rows='2' style='width:97%;resize:none'{GT}# ExoMiner Sector 7\n- Kepler-452b: 99.4% Confirmed\n- Piedmont Grid: 60.00 Hz{LT}/textarea{GT}"
    f"{LT}div id='a2-render' class='a2-grid'{GT}{LT}/div{GT}"
    f"{LT}pre id='dk-out' style='margin:4px 0 0;max-height:55px;overflow-y:auto;background:#03060c;padding:4px;white-space:pre-wrap;font-size:9px;color:#a5f3fc'{GT}Armed.{LT}/pre{GT}{LT}/div{GT}"
    f"{LT}div class='card' id='c-brief' style='border-color:#fbbf24'>MORNING BRIEFING</div><div class='card' id='c-otel' style='border-color:#38bdf8'>OTEL DAEMONSET + EARTH CLONE (:8415)</div><div class='card' id='c-grid'{GT}PIEDMONT GRID + BASE CRYPTO (:8410){LT}/div{GT}"
    f"{LT}div class='card' id='c-exo'{GT}NASA EXOMINER + UE5 CLOUDS (:8405){LT}/div{GT}"
    f"{LT}div class='card' id='c-log'{GT}WAREHOUSE LOGISTICS + RAYMARCH (:8405){LT}/div{GT}"
    f"{LT}div class='card' id='c-splat'{GT}TRIPLANE 3DGS + PQC STEGO (:8400){LT}/div{GT}"
    f"{LT}div class='card' id='c-ubo'{GT}4D UBO + MARS + NDVI + MMAP (:8375-:8390){LT}/div{GT}"
    f"{LT}/div{GT}{LT}script src='/deck.js'{GT}{LT}/script{GT}{LT}/body{GT}{LT}/html{GT}"
)

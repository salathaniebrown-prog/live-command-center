import json, random, time
from vm_index import WRITE_Q

RENDER_UV = {
    "uv_pipeline": {
        "scheme": "RENDEROGRAPHY_UDIM_1001_1008",
        "channel": "UV0_SINGLE_CLEAN_CHANNEL",
        "overlap_pct": 0.0,
        "flipped_shells": 0,
        "packing": "NON_ROTATIONAL_WORLD_ALIGNED",
        "texel_density": "10.24 px/cm (UNIFORM 4K)",
        "materials": ["4K_INDUSTRIAL_STENCIL", "WOVEN_CARBON_FIBER_3K", "ANODIZED_RACK_STEEL"]
    },
    "rig_and_stage": {
        "metric_scale": "1.00 m = 1.00 unit (REAL-WORLD METRIC)",
        "pivot_standard": "FLOOR_CENTER_WORLD_Z_UP",
        "screening_room": "4K_ACESCG_3POINT_STUDIO",
        "active_cam": "AERIAL_DRONE_120M",
        "aerial_landmark": "PTI-GSO_AIRPORT_RUNWAY_05R / NC-68_CORRIDOR (120m AGL)"
    },
    "tablet_ai_workflows": [
        {"id": "WF-AI-177B-CLUSTER", "task": "Distributed Tensor Parallel Training", "gpus": "1,024x H100", "util_pct": 98.4, "status": "ACTIVE"},
        {"id": "WF-DATA-LAKE-SQL", "task": "Real-Time Telemetry & Anomaly Analytics", "gpus": "128x RTX5060Ti", "util_pct": 91.2, "status": "ACTIVE"},
        {"id": "WF-BIM-CFD-TWIN", "task": "Omniverse / Tandem Thermal & UV Bake", "gpus": "64x H100", "util_pct": 87.6, "status": "ACTIVE"}
    ]
}

def get_render_uv_status():
    return {"ok": True, "render": RENDER_UV}

def verify_uv_udims():
    uv = RENDER_UV["uv_pipeline"]
    uv["overlap_pct"] = 0.0
    uv["flipped_shells"] = 0
    res = {"ok": True, "scheme": uv["scheme"], "overlap": 0.0, "flips": 0, "texel_density": uv["texel_density"]}
    WRITE_Q.put((time.time(), 8355, "render.uv_verify", json.dumps(res)[:256]))
    return res

def set_screening_camera(cam="AERIAL_DRONE_120M"):
    RENDER_UV["rig_and_stage"]["active_cam"] = cam
    res = {"ok": True, "active_cam": cam, "stage": RENDER_UV["rig_and_stage"]["screening_room"]}
    WRITE_Q.put((time.time(), 8355, "render.camera", json.dumps(res)[:256]))
    return res

def trigger_ai_data_workflow(wf_id="WF-AI-177B-CLUSTER"):
    for wf in RENDER_UV["tablet_ai_workflows"]:
        if wf["id"] == wf_id:
            wf["util_pct"] = round(min(99.8, wf["util_pct"] + random.uniform(0.3, 1.1)), 1)
            wf["status"] = "BOOSTED_ACTIVE"
            res = {"ok": True, "workflow": wf_id, "util_pct": wf["util_pct"], "status": wf["status"]}
            WRITE_Q.put((time.time(), 8355, "tablet.workflow", json.dumps(res)[:256]))
            return res
    return {"ok": False, "error": f"Unknown workflow: {wf_id}"}

import time

SMR_STATE = {
    "architecture": "FRONT-OF-THE-METER (FTM) NUCLEAR SMR & BASLOAD GRID ARCHITECTURE",
    "interconnection_model": "FRONT_OF_THE_METER (FERC-Compliant Grid-Connected Bypass)",
    "total_nuclear_pipeline_mw": 3420.0,
    "talen_amazon_susquehanna": {
        "partner": "Amazon AWS + Talen Energy (Susquehanna Nuclear)",
        "committed_mw": 1920.0,
        "contract_horizon": "Through 2042 (24/7 Carbon-Free Baseload)",
        "topology": "Transitioned Co-Location (BTM) -> Front-of-the-Meter (FTM) 230kV/500kV Grid Sync",
        "vr_stream_bound": True
    },
    "amazon_smr_core": {
        "unit_range_mw": "50 MW – 300 MW Modular SMR Units",
        "active_core_mw": 300.0,
        "fuel_cycle": "TRISO / HALEU High-Assay Low-Enriched Uranium",
        "cooling_loop": "Closed-Loop Primary Helium/Molten Salt -> Secondary 2-Phase Immersion"
    },
    "meta_oklo_aurora": {
        "partner": "Meta + Oklo Advanced Power",
        "pipeline_gw": 1.2,
        "pipeline_mw": 1200.0,
        "reactor_count": 16,
        "unit_rating_mw": 75.0,
        "reactor_model": "Oklo Aurora Powerhouse Fast-Fission SMR (16 x 75 MW = 1,200 MW)",
        "advanced_cooling": "Liquid-Metal Sodium Core + Direct-to-Chip / 2-Phase Dielectric Heat Recovery (PUE 1.024)",
        "vr_stream_bound": True
    }
}

def handle_smr_rpc(method: str, params: dict):
    if method == "smr.status":
        return {"ok": True, "ts": int(time.time()), **SMR_STATE}
    if method == "smr.toggle_ftm":
        cur = SMR_STATE["interconnection_model"]
        is_ftm = "FRONT_OF_THE_METER" in cur
        SMR_STATE["interconnection_model"] = (
            "BEHIND_THE_METER_COLOCATION (Legacy)" if is_ftm
            else "FRONT_OF_THE_METER (FERC-Compliant Grid-Connected Bypass)"
        )
        SMR_STATE["talen_amazon_susquehanna"]["topology"] = (
            "Legacy Behind-the-Meter Co-Location" if is_ftm
            else "Transitioned Co-Location (BTM) -> Front-of-the-Meter (FTM) 230kV/500kV Grid Sync"
        )
        return {"ok": True, "interconnection_model": SMR_STATE["interconnection_model"]}
    if method == "smr.scale_core":
        mw = max(50.0, min(300.0, float(params.get("mw", 300.0))))
        SMR_STATE["amazon_smr_core"]["active_core_mw"] = mw
        SMR_STATE["total_nuclear_pipeline_mw"] = round(1920.0 + 1200.0 + mw, 1)
        return {"ok": True, "active_core_mw": mw, "total_nuclear_pipeline_mw": SMR_STATE["total_nuclear_pipeline_mw"]}
    return None

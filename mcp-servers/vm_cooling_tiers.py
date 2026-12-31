import time

class CoolingTiersController:
    TIERS = {
        "TIER1_AIR_CONTAINMENT": {
            "name": "Tier 1: Air + Hot/Cold Aisle Containment",
            "max_kw_rack": 30.0,
            "capture_pct": 100.0,
            "liquid_share_pct": 0.0,
            "supply_temp_c": 19.5,
            "return_temp_c": 33.0,
            "base_pue": 1.36,
            "cdu_flow_lpm": 0.0
        },
        "TIER2_RDHX_HYBRID": {
            "name": "Tier 2: Rear-Door Heat Exchanger (RDHx)",
            "max_kw_rack": 60.0,
            "capture_pct": 85.0,
            "liquid_share_pct": 85.0,
            "supply_temp_c": 24.0,
            "return_temp_c": 38.5,
            "base_pue": 1.21,
            "cdu_flow_lpm": 420.0
        },
        "TIER3_DIRECT_TO_CHIP": {
            "name": "Tier 3: Direct-to-Chip (D2C) Cold Plate + CDU",
            "max_kw_rack": 120.0,
            "capture_pct": 82.0,
            "liquid_share_pct": 82.0,
            "supply_temp_c": 34.0,
            "return_temp_c": 49.5,
            "base_pue": 1.12,
            "cdu_flow_lpm": 960.0
        },
        "TIER4_IMMERSION_TANK": {
            "name": "Tier 4: Dielectric Immersion Cooling",
            "max_kw_rack": 250.0,
            "capture_pct": 99.5,
            "liquid_share_pct": 99.5,
            "supply_temp_c": 40.0,
            "return_temp_c": 54.0,
            "base_pue": 1.05,
            "cdu_flow_lpm": 1350.0
        }
    }

    def __init__(self):
        self.active_tier = "TIER3_DIRECT_TO_CHIP"
        self.racks = 240
        self.kw_per_rack = 80.0
        self.ambient_c = 25.0
        self.cdu_redundancy = "N+1_ACTIVE"
        self.leak_detection = "OPTICAL_ROPE_NOMINAL"

    def get_state(self):
        t = self.TIERS[self.active_tier]
        it_mw = round((self.racks * self.kw_per_rack) / 1000.0, 3)
        over_envelope = self.kw_per_rack > t["max_kw_rack"]
        ambient_penalty = max(0.0, (self.ambient_c - 22.0) * 0.004)
        overload_penalty = 0.14 if over_envelope else 0.0
        effective_pue = round(t["base_pue"] + ambient_penalty + overload_penalty, 3)
        cooling_mw = round(it_mw * (effective_pue - 1.0), 3)
        recommended = self._recommend_tier(self.kw_per_rack)

        return {
            "ok": True,
            "ts": int(time.time()),
            "active_tier": self.active_tier,
            "tier_label": t["name"],
            "racks": self.racks,
            "kw_per_rack": self.kw_per_rack,
            "max_kw_rack": t["max_kw_rack"],
            "thermal_status": "OVER_ENVELOPE_THROTTLE" if over_envelope else "OPTIMAL_WITHIN_ENVELOPE",
            "recommended_tier": recommended,
            "it_load_mw": it_mw,
            "cooling_load_mw": cooling_mw,
            "effective_pue": effective_pue,
            "loop_telemetry": {
                "supply_temp_c": t["supply_temp_c"],
                "return_temp_c": t["return_temp_c"],
                "delta_t_c": round(t["return_temp_c"] - t["supply_temp_c"], 1),
                "liquid_capture_pct": t["liquid_share_pct"],
                "cdu_flow_lpm": round(t["cdu_flow_lpm"] * (it_mw / 10.0), 1),
                "cdu_redundancy": self.cdu_redundancy,
                "leak_sensor": self.leak_detection
            }
        }

    def set_tier(self, tier_key: str, racks: int = None, kw_per_rack: float = None, ambient_c: float = None):
        key = str(tier_key).upper().strip()
        if key not in self.TIERS:
            key = self._recommend_tier(float(kw_per_rack or self.kw_per_rack))
        self.active_tier = key
        if racks is not None:
            self.racks = max(1, int(racks))
        if kw_per_rack is not None:
            self.kw_per_rack = max(1.0, float(kw_per_rack))
        if ambient_c is not None:
            self.ambient_c = float(ambient_c)
        return self.get_state()

    def auto_stage(self, kw_per_rack: float, racks: int = 240, ambient_c: float = 25.0):
        rec = self._recommend_tier(float(kw_per_rack))
        return self.set_tier(rec, racks=racks, kw_per_rack=kw_per_rack, ambient_c=ambient_c)

    def _recommend_tier(self, kw: float) -> str:
        if kw <= 30.0:
            return "TIER1_AIR_CONTAINMENT"
        if kw <= 60.0:
            return "TIER2_RDHX_HYBRID"
        if kw <= 120.0:
            return "TIER3_DIRECT_TO_CHIP"
        return "TIER4_IMMERSION_TANK"

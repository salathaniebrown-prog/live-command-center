import time
import math

class RtxStudioSim2RealEngine:
    STAGES_4D = [
        {"phase": "P01_SITE_PREP", "week": 2, "pct": 100, "desc": "Grading, Substation Pad & Underground Conduit"},
        {"phase": "P02_STRUCTURAL_SHELL", "week": 6, "pct": 100, "desc": "Steel Superstructure, Insulated Envelope & Slab"},
        {"phase": "P03_MEP_BACKBONE", "week": 10, "pct": 100, "desc": "230kV/34.5kV Switchgear, Chillers & Overhead Busways"},
        {"phase": "P04_BBU_CDU_STAGING", "week": 14, "pct": 100, "desc": "LFP Battery Cabinets, In-Row CDUs & Leak Rope"},
        {"phase": "P05_RACK_INSTALL", "week": 18, "pct": 100, "desc": "256x High-Density GPU Cabinets & 800G Spine"},
        {"phase": "P06_LIVE_COMMISSIONED", "week": 20, "pct": 100, "desc": "IST Load-Bank Signoff & Autonomous Ops"}
    ]

    def __init__(self):
        self.active_4d_phase = 6
        self.leak_alarm_active = False
        self.leak_zone = "NONE"
        self.rtx_profile = {
            "pipeline": "RTX_PBR_PATH_TRACED_SURROGATE",
            "tone_mapping": "ACES_FILMIC",
            "reflections": "PLANAR_SSR_EPOXY_FLOOR",
            "ray_bounces": 4,
            "lux_level": 520
        }
        self.mep_studio = self._calc_mep(racks=256, kw_per_rack=90.0)
        self.teleop = {
            "rig": "DUAL_7DOF_TELEOP_MANIPULATOR_CELL_01",
            "mode": "MIXED_SIM2REAL_COTRAINING",
            "human_demos_collected": 14820,
            "sim_rollouts": 420000,
            "sim_real_mix_ratio": "70%_SIM_30%_REAL",
            "policy_success_rate_pct": 98.4,
            "teleop_latency_ms": 4.8,
            "active_task": "BLIND_MATE_ODCC_MANIFOLD_CONNECT"
        }

    def _calc_mep(self, racks=256, kw_per_rack=90.0):
        racks = max(16, int(racks))
        kw = max(10.0, float(kw_per_rack))
        it_mw = round((racks * kw) / 1000.0, 2)
        cdu_units = math.ceil(it_mw / 1.5)
        ups_cabinets = math.ceil(it_mw / 1.2) + 2
        xfmr_2500kva = math.ceil((it_mw * 1.15) / 2.5)
        capex_millions = round(it_mw * 8.4 + racks * 0.045, 2)
        return {
            "racks": racks,
            "kw_per_rack": kw,
            "total_it_mw": it_mw,
            "schedule": {
                "gpu_cabinets": racks,
                "in_row_cdus_1_5mw": cdu_units,
                "lfp_battery_cabinets_n1": ups_cabinets,
                "pad_transformers_2500kva": xfmr_2500kva,
                "optical_leak_sensors_m": racks * 4
            },
            "estimated_capex_usd_m": capex_millions
        }

    def get_state(self):
        return {
            "ok": True,
            "ts": int(time.time()),
            "bim_4d": {
                "active_phase": self.active_4d_phase,
                "stages": self.STAGES_4D
            },
            "facility_sensors": {
                "avg_server_util_pct": 88.4,
                "battery_soc_pct": 99.2,
                "battery_temp_c": 23.8,
                "leak_alarm": self.leak_alarm_active,
                "leak_zone": self.leak_zone
            },
            "mep_studio": self.mep_studio,
            "rtx_rendering": self.rtx_profile,
            "sim2real_teleop": self.teleop
        }

    def set_4d_phase(self, phase: int):
        self.active_4d_phase = max(1, min(6, int(phase)))
        return self.get_state()

    def calc_mep_schedule(self, racks=256, kw_per_rack=90.0):
        self.mep_studio = self._calc_mep(racks, kw_per_rack)
        return self.get_state()

    def toggle_leak_test(self, active: bool, zone="AISLE_B_CDU_03"):
        self.leak_alarm_active = bool(active)
        self.leak_zone = zone if self.leak_alarm_active else "NONE"
        return self.get_state()

    def step_teleop(self, demos_add=250):
        self.teleop["human_demos_collected"] += int(demos_add)
        self.teleop["sim_rollouts"] += int(demos_add) * 25
        self.teleop["policy_success_rate_pct"] = round(min(99.8, self.teleop["policy_success_rate_pct"] + 0.1), 2)
        return self.get_state()

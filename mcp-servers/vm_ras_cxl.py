import time
import random
import hashlib

class RasCxlController:
    def __init__(self, db_queue=None):
        self.db_queue = db_queue
        self.ecc_mode = "SIDEBAND_DDR5_80BIT"
        self.mirroring_enabled = False
        self.total_local_gb = 1024
        self.cxl_pool_total_gb = 2048
        self.cxl_allocated_gb = 512
        self.cxl_fabric_latency_ns = 172
        self.local_latency_ns = 84
        self.adddc_spares_available = 4
        self.adddc_spares_used = 0
        self.dimm_slots = [
            {"slot": "CPU0_MC0_CH0_DIMM0", "temp_c": 41.2, "on_die_ce": 14, "bus_ce": 0, "ue": 0, "rank_state": "ACTIVE", "pfa": "NOMINAL"},
            {"slot": "CPU0_MC0_CH1_DIMM0", "temp_c": 42.0, "on_die_ce": 19, "bus_ce": 1, "ue": 0, "rank_state": "ACTIVE", "pfa": "NOMINAL"},
            {"slot": "CPU0_MC1_CH0_DIMM0", "temp_c": 43.5, "on_die_ce": 27, "bus_ce": 2, "ue": 0, "rank_state": "ACTIVE", "pfa": "NOMINAL"},
            {"slot": "CPU1_MC0_CH0_DIMM0", "temp_c": 40.8, "on_die_ce": 11, "bus_ce": 0, "ue": 0, "rank_state": "ACTIVE", "pfa": "NOMINAL"},
        ]
        self.mce_log = [
            {"ts": int(time.time()), "source": "rasdaemon", "slot": "CPU0_MC1_CH0_DIMM0", "mce_bank": 7, "status": "0x9c0040000001009f", "action": "SIDEBAND_CE_CORRECTED"}
        ]

    def get_state(self):
        usable_local = self.total_local_gb // 2 if self.mirroring_enabled else self.total_local_gb
        return {
            "ok": True,
            "ecc_architecture": self.ecc_mode,
            "mirroring": {
                "enabled": self.mirroring_enabled,
                "mode": "LOCKSTEP_CHANNEL_MIRROR" if self.mirroring_enabled else "INDEPENDENT_CHANNEL",
                "physical_local_gb": self.total_local_gb,
                "usable_local_gb": usable_local,
                "ue_survival": "100%_FAILOVER" if self.mirroring_enabled else "STANDARD_HALT_ON_UE"
            },
            "adddc": {
                "spares_available": self.adddc_spares_available,
                "spares_used": self.adddc_spares_used
            },
            "cxl_pool": {
                "protocol": "CXL_3.0_TYPE3_POOL",
                "pool_total_gb": self.cxl_pool_total_gb,
                "allocated_to_host_gb": self.cxl_allocated_gb,
                "free_fabric_gb": self.cxl_pool_total_gb - self.cxl_allocated_gb,
                "local_ddr5_ns": self.local_latency_ns,
                "cxl_fabric_ns": self.cxl_fabric_latency_ns
            },
            "dimms": self.dimm_slots,
            "recent_mce": self.mce_log[-6:]
        }

    def toggle_mirroring(self, enable: bool):
        self.mirroring_enabled = bool(enable)
        self._record_mce("BMC_BIOS", "ALL_CHANNELS", 0, "0x0000000000000000",
                         "MIRRORING_ENABLED_50PCT_CAP" if self.mirroring_enabled else "MIRRORING_DISABLED_100PCT_CAP")
        return self.get_state()

    def trigger_adddc_spare(self, slot_name: str):
        if self.adddc_spares_available <= 0:
            return {"ok": False, "error": "NO_ADDDC_SPARE_RANKS_REMAINING"}
        for d in self.dimm_slots:
            if d["slot"] == slot_name:
                if d["rank_state"] == "ADDDC_SPARED":
                    return {"ok": False, "error": "SLOT_ALREADY_SPARED"}
                d["rank_state"] = "ADDDC_SPARED"
                d["pfa"] = "SPARED_HEALTHY"
                self.adddc_spares_available -= 1
                self.adddc_spares_used += 1
                self._record_mce("rasdaemon", slot_name, 8, "0x8c00004000010090", "ADDDC_RANK_SPARING_EXECUTED")
                return self.get_state()
        return {"ok": False, "error": f"UNKNOWN_DIMM_SLOT:{slot_name}"}

    def inject_hardware_event(self, mode: str, slot_name: str = "CPU0_MC1_CH0_DIMM0"):
        target = next((d for d in self.dimm_slots if d["slot"] == slot_name), self.dimm_slots[0])
        if mode == "ONDIE_CE":
            target["on_die_ce"] += 1
            self._record_mce("DDR5_OD_ECC", target["slot"], 0, "0x0000000000000001", "INTERNAL_CHIP_CE_SCRUBBED")
        elif mode == "BUS_CE":
            target["bus_ce"] += 1
            target["temp_c"] = round(target["temp_c"] + 1.4, 1)
            if target["bus_ce"] >= 5:
                target["pfa"] = "BMC_PFA_WARNING"
            self._record_mce("rasdaemon", target["slot"], 7, "0x9c0040000001009f", "SIDEBAND_BUS_CE_CORRECTED")
        elif mode == "BUS_UE":
            target["ue"] += 1
            if self.mirroring_enabled:
                action = "CHANNEL_MIRROR_FAILOVER_SURVIVED"
                target["pfa"] = "MIRROR_DEGRADED"
            else:
                action = "UNCORRECTABLE_BUS_FAULT_ISOLATED"
                target["pfa"] = "BMC_CRITICAL_REPLACE"
            self._record_mce("MCE_KERNEL", target["slot"], 7, "0xbc00000001010135", action)
        return self.get_state()

    def cxl_resize_pool(self, delta_gb: int):
        new_alloc = max(0, min(self.cxl_pool_total_gb, self.cxl_allocated_gb + int(delta_gb)))
        self.cxl_allocated_gb = new_alloc
        self.cxl_fabric_latency_ns = 168 + int((self.cxl_allocated_gb / self.cxl_pool_total_gb) * 24)
        self._record_mce("CXL_FM_API", "CXL_SW0_POOL", 12, "0x00000000cxl30001", f"CXL_ALLOCATED_{new_alloc}GB")
        return self.get_state()

    def _record_mce(self, source, slot, bank, status, action):
        entry = {"ts": int(time.time()), "source": source, "slot": slot, "mce_bank": bank, "status": status, "action": action}
        self.mce_log.append(entry)
        if len(self.mce_log) > 30:
            self.mce_log.pop(0)
        if self.db_queue:
            try:
                self.db_queue.put(("INSERT INTO telemetry_events(ts, subsystem, detail) VALUES (?, ?, ?)",
                                   (entry["ts"], "RAS_CXL", f"{source}:{slot}:{action}")))
            except Exception:
                pass

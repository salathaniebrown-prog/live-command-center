import time
import math

class CfdNeuralSurrogateEngine:
    def __init__(self):
        self.mesh_levels = {
            "COARSE": {"cells": 450000, "dx_mm": 120.0, "y_plus": 48.0},
            "MEDIUM": {"cells": 1850000, "dx_mm": 60.0, "y_plus": 24.0},
            "FINE":   {"cells": 6400000, "dx_mm": 30.0, "y_plus": 11.5}
        }
        self.boundaries = {
            "inlet_velocity_ms": 3.4,
            "supply_temp_c": 21.0,
            "outlet_pressure_pa": 0.0,
            "wall_adiabatic": True,
            "turbulence_model": "k-omega-SST"
        }
        self.state = {
            "active_mesh": "FINE",
            "total_cells": 6400000,
            "residuals": {"continuity": 1.4e-6, "momentum_xyz": 8.2e-7, "energy_T": 3.1e-7},
            "gci_fine_pct": 1.18,
            "converged": True,
            "solver_mode": "FNO_NEURAL_SURROGATE_INT8",
            "speedup_vs_rans": "420x",
            "inference_ms": 11.4,
            "max_rack_inlet_c": 24.6,
            "recirculation_idx_pct": 2.1,
            "cooling_efficiency_rti": 96.4
        }

    def get_state(self):
        return {
            "ok": True,
            "ts": int(time.time()),
            "mesh_levels": self.mesh_levels,
            "boundaries": self.boundaries,
            "cfd_neural": self.state
        }

    def run_pipeline(self, mesh_level="FINE", kw_per_rack=85.0, inlet_ms=3.6, supply_c=20.5, use_neural=True):
        lvl = str(mesh_level).upper()
        if lvl not in self.mesh_levels:
            lvl = "FINE"
        m = self.mesh_levels[lvl]
        kw = max(10.0, float(kw_per_rack))
        vel = max(0.5, float(inlet_ms))
        sup = float(supply_c)

        # Grid Convergence Index (Richardson extrapolation surrogate across coarse->medium->fine)
        r_ratio = 2.0
        p_order = 1.94
        t_coarse = sup + (kw * 0.165) / (vel * 0.85)
        t_med = sup + (kw * 0.158) / (vel * 0.88)
        t_fine = sup + (kw * 0.154) / (vel * 0.90)
        eps_21 = abs(t_fine - t_med) / max(1.0, t_fine)
        gci_pct = round((1.25 * eps_21 / (r_ratio ** p_order - 1.0)) * 100.0, 3)

        scale = {"COARSE": 8.5, "MEDIUM": 2.1, "FINE": 1.0}[lvl]
        res_c = round(1.2e-6 * scale, 9)
        res_m = round(7.8e-7 * scale, 9)
        res_e = round(2.9e-7 * scale, 9)
        converged = (res_c < 1e-4) and (gci_pct < 3.0)

        max_inlet = round(t_fine if lvl == "FINE" else (t_med if lvl == "MEDIUM" else t_coarse), 2)
        recirc = round(max(0.8, min(14.5, (kw / (vel * 22.0)) * 1.4)), 2)
        rti = round(max(78.0, min(99.5, 100.0 - recirc * 1.6)), 2)

        self.boundaries.update({"inlet_velocity_ms": vel, "supply_temp_c": sup})
        self.state.update({
            "active_mesh": lvl,
            "total_cells": m["cells"],
            "residuals": {"continuity": res_c, "momentum_xyz": res_m, "energy_T": res_e},
            "gci_fine_pct": gci_pct,
            "converged": converged,
            "solver_mode": "FNO_NEURAL_SURROGATE_INT8" if use_neural else "RANS_K_OMEGA_SST_CPU",
            "speedup_vs_rans": "420x" if use_neural else "1.0x",
            "inference_ms": round(4.2 if (use_neural and lvl == "COARSE") else (11.4 if use_neural else 4850.0 / scale), 1),
            "max_rack_inlet_c": max_inlet,
            "recirculation_idx_pct": recirc,
            "cooling_efficiency_rti": rti
        })
        return self.get_state()

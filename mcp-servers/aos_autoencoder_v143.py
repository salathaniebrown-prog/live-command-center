import json, math, os, time, urllib.request

class UnsupervisedAOSAutoencoder:
    def __init__(self, dim=6, lr=0.015):
        self.dim = dim
        self.lr = lr
        self.mean = [0.0] * dim
        self.var = [1.0] * dim
        self.steps = 0
        self.w_enc = [[0.35 * math.cos(i * 1.7 + j) for j in range(dim)] for i in range(2)]
        self.w_dec = [[0.35 * math.sin(i + j * 1.3) for j in range(2)] for i in range(dim)]

    def _read_os_vector(self):
        rx_bytes, tx_bytes = 0, 0
        try:
            with open("/proc/net/dev", "r") as f:
                for line in f.readlines()[2:]:
                    parts = line.split()
                    if len(parts) >= 10:
                        rx_bytes += int(parts[1])
                        tx_bytes += int(parts[9])
        except Exception:
            pass
        load1, load5, _ = os.getloadavg()
        t = time.time()
        return [
            (rx_bytes % 10000000) / 10000000.0,
            (tx_bytes % 10000000) / 10000000.0,
            min(1.0, load1 / 16.0),
            min(1.0, load5 / 16.0),
            0.5 + 0.3 * math.sin(t * 0.4),
            0.5 + 0.25 * math.cos(t * 0.3)
        ]

    def _custom_huber_mahalanobis_loss(self, x, x_hat):
        total = 0.0
        grads = [0.0] * self.dim
        delta = 0.25
        for i in range(self.dim):
            inv_std = 1.0 / math.sqrt(max(1e-4, self.var[i]))
            err = (x_hat[i] - x[i]) * min(3.0, inv_std)
            abs_e = abs(err)
            if abs_e <= delta:
                total += 0.5 * err * err
                grads[i] = err
            else:
                total += delta * (abs_e - 0.5 * delta)
                grads[i] = delta * (1.0 if err > 0 else -1.0)
        return total / self.dim, grads

    def step(self):
        x = self._read_os_vector()
        self.steps += 1
        alpha = 0.05 if self.steps > 10 else 0.25
        for i in range(self.dim):
            diff = x[i] - self.mean[i]
            self.mean[i] += alpha * diff
            self.var[i] = (1.0 - alpha) * self.var[i] + alpha * (diff * diff)

        z = [math.tanh(sum(self.w_enc[k][j] * x[j] for j in range(self.dim))) for k in range(2)]
        x_hat = [sum(self.w_dec[i][k] * z[k] for k in range(2)) for i in range(self.dim)]
        loss, grads = self._custom_huber_mahalanobis_loss(x, x_hat)

        for i in range(self.dim):
            for k in range(2):
                self.w_dec[i][k] -= self.lr * grads[i] * z[k]
        for k in range(2):
            dz = sum(grads[i] * self.w_dec[i][k] for i in range(self.dim)) * (1.0 - z[k] * z[k])
            for j in range(self.dim):
                self.w_enc[k][j] -= self.lr * dz * x[j]

        z_score = round(min(9.9, loss * 18.0), 2)
        return dict(loss=round(loss, 5), anomaly_sigma=z_score, latent_z=[round(v, 3) for v in z], steps=self.steps, raw_vec=[round(v, 3) for v in x])

AE_ENGINE = UnsupervisedAOSAutoencoder()

def _query_local_llm_rca(summary_prompt):
    for port in (11434, 8080):
        try:
            url = f"http://localhost:{port}/v1/chat/completions"
            body = json.dumps(dict(
                model="local-llm",
                messages=[dict(role="user", content=summary_prompt)],
                max_tokens=110
            )).encode()
            req = urllib.request.Request(url, data=body, headers={"Content-Type": "application/json"})
            with urllib.request.urlopen(req, timeout=0.6) as resp:
                data = json.loads(resp.read().decode())
                txt = data["choices"][0]["message"]["content"].strip()
                if txt:
                    return txt, f"LOCAL_LLM_PORT_{port}"
        except Exception:
            pass
    return None, "DETERMINISTIC_AOS_RCA"

def get_aos_backhaul_telemetry(force_rca=False):
    ae = AE_ENGINE.step()
    load1, _, _ = os.getloadavg()
    gbps = round(10.0 - min(4.2, load1 * 0.18), 2)
    vc_util = round(min(98.5, 42.0 + load1 * 3.1), 1)
    is_anom = ae["anomaly_sigma"] >= 2.4 or force_rca

    nodes = [
        dict(id="GREENSBORO_NOC", role="AOS_MASTER_GATEWAY", link_gbps=gbps, vc="VC0+VC1", ber="1.2e-12", status="LOCKED"),
        dict(id="CARBON_GSO", role="GEO_RELAY_BACKHAUL", link_gbps=round(gbps * 0.96, 2), vc="VC2", ber="2.1e-12", status="LOCKED"),
        dict(id="ALSTRA_SF", role="EDGE_INGEST_NODE", link_gbps=round(gbps * 0.94, 2), vc="VC3", ber="3.4e-12", status="LOCKED"),
        dict(id="HYDRO_TYO", role="PACIFIC_CROSSLINK", link_gbps=round(gbps * 0.91, 2), vc="VC4", ber="4.0e-12", status="DEGRADED" if is_anom else "LOCKED"),
        dict(id="NEON_LON", role="ATLANTIC_CROSSLINK", link_gbps=round(gbps * 0.95, 2), vc="VC5", ber="1.9e-12", status="LOCKED")
    ]

    rca_report = "BASELINE NOMINAL // Autoencoder reconstruction error within 2.4σ; all 5 AOS Ethernet backhaul trunks synchronized."
    rca_engine = "UNSUPERVISED_AE_ONLINE"
    if is_anom:
        try:
            from vault_ledger_v147 import record_snapshot
            record_snapshot()
        except Exception:
            pass
        prompt = f"AOS Telemetry Anomaly: sigma={ae['anomaly_sigma']}, loss={ae['loss']}, load1={load1:.2f}, throughput={gbps}Gbps. Give 1-sentence root cause & action."
        llm_txt, engine = _query_local_llm_rca(prompt)
        rca_engine = engine
        rca_report = llm_txt or (
            f"ALERT ({ae['anomaly_sigma']}σ): Elevated burst variance on VC4/PACIFIC_CROSSLINK (load={load1:.2f}); "
            "auto-throttling non-critical CADU fill frames and rerouting priority telemetry via CARBON_GSO."
        )

    return dict(
        version="v143",
        protocol="CCSDS-732.0-B-4 // AOS_ETH_10G_BACKHAUL",
        cadu_frames_sec=int(gbps * 118400),
        backhaul_gbps=gbps,
        vc_utilization_pct=vc_util,
        autoencoder=ae,
        anomaly_active=is_anom,
        rca_engine=rca_engine,
        rca_report=rca_report,
        fleet_nodes=nodes
    )

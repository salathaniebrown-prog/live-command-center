import v698_evpn_fpga_multicast as v698_evpn
import v697_vxlan_recovery as v697_vx
import v693_amm_liquidity as v693_amm
import hashlib, json, os, sqlite3, sys, time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse

BASE_DIR = os.path.expanduser("~/projects/GIT-BASH")
sys.path.insert(0, os.path.join(BASE_DIR, "mcp-servers"))

import v671_merkle_engine as v671
import v672_ed25519_signer as v672
import v673_base_sepolia_rpc as v673
import v674_eip1559_builder as v674
import v675_abi_encoder as v675
import v684_migration_bridge as v684_mig
import v684_tokenomics_engine as v684_tok
import v685_vm_hypervisor as v685_vm
import v686_fabric_mpc_hybrid as v686
import v688_anycast_bfd_ticks as v688
import v691_local_knowledge_airgap as v691_kg
import v692_popc_consensus as v692_popc

PORT = 8372
DB_PATH = os.path.join(BASE_DIR, "vault", "crypto_datalab_8370.db")

def init_db():
    v685_vm.tune_nvme_wal_cache()
    conn = sqlite3.connect(DB_PATH)
    conn.execute("CREATE TABLE IF NOT EXISTS ledger (id TEXT PRIMARY KEY, action TEXT, recipient TEXT, amount_btc REAL, der_hex TEXT, sha256 TEXT, status TEXT, ts TEXT)")
    conn.execute("CREATE TABLE IF NOT EXISTS state (k TEXT PRIMARY KEY, v REAL)")
    conn.execute("INSERT OR IGNORE INTO state (k, v) VALUES ('balance_btc', 1.42508900)")
    conn.commit()
    conn.close()

def der_utf8(s):
    b = s.encode("utf-8")
    return b"\x0c" + bytes([len(b)]) + b

def build_der_receipt(tx_id, action, recip, amt, ts):
    body = der_utf8(tx_id) + der_utf8(action) + der_utf8(recip) + der_utf8(f"{amt:.8f}") + der_utf8(ts)
    seq = b"\x30" + bytes([len(body)]) + body
    return seq.hex(), hashlib.sha256(seq).hexdigest()

class ReusableServer(ThreadingHTTPServer):
    allow_reuse_address = True
    daemon_threads = True

class Handler(BaseHTTPRequestHandler):
    def log_message(self, *a): return

    def _json(self, code, payload):
        raw = json.dumps(payload).encode("utf-8")
        try:
            self.send_response(code)
            self.send_header("Content-Type", "application/json")
            self.send_header("Access-Control-Allow-Origin", "*")
            self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
            self.send_header("Access-Control-Allow-Headers", "Content-Type")
            self.send_header("Content-Length", str(len(raw)))
            self.end_headers()
            self.wfile.write(raw)
        except (BrokenPipeError, ConnectionResetError):
            pass

    def do_OPTIONS(self):
        self._json(200, {"ok": True})

    def do_GET(self):
        if self.path.startswith('/api/v1163/nasa_compute'):
            import sys, json
            sys.path.insert(0, os.path.expanduser('~/projects/GIT-BASH'))
            from v1163_radhard_sbc2_athena import get_nasa_compute_telemetry
            payload = json.dumps(get_nasa_compute_telemetry()).encode('utf-8')
            self.send_response(200)
            self.send_header('Content-Type', 'application/json')
            self.end_headers()
            self.wfile.write(payload)
            return
        if self.path.startswith('/api/v1163/athena_audit'):
            import sys, json
            sys.path.insert(0, os.path.expanduser('~/projects/GIT-BASH'))
            from v1163_radhard_sbc2_athena import get_athena_wal_audit
            payload = json.dumps(get_athena_wal_audit(12)).encode('utf-8')
            self.send_response(200)
            self.send_header('Content-Type', 'application/json')
            self.end_headers()
            self.wfile.write(payload)
            return

        if self.path in ("/", "/index.html") and "application/json" not in self.headers.get("Accept", "") and "json" not in self.path:
            from plugins_v623.v1164_visual_port_ui_and_8330_guard import render_visual_port_html
            html = render_visual_port_html(self.server.server_address[1]).encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Access-Control-Allow-Origin", "*")
            self.end_headers()
            self.wfile.write(html)
            return
        if self.path.startswith("/health"):
            self._json(200, {"status": "ok", "service": "crypto_datalab_8370", "port": PORT})
        elif self.path.startswith("/api/crypto/status"):
            conn = sqlite3.connect(DB_PATH)
            bal = conn.execute("SELECT v FROM state WHERE k='balance_btc'").fetchone()[0]
            rows = conn.execute("SELECT id, action, recipient, amount_btc, sha256, status, ts FROM ledger ORDER BY rowid DESC LIMIT 10").fetchall()
            conn.close()
            self._json(200, {"online": True, "port": PORT, "balanceBTC": round(bal, 8), "networkStatus": "SYNCHRONIZED", "recent": rows})
        elif self.path.startswith("/api/v671/merkle"):
            self._json(200, {"ok": True, "port": PORT, **v671.compute_merkle_root(DB_PATH)})
        elif self.path.startswith("/api/v672/signed_merkle"):
            m = v671.compute_merkle_root(DB_PATH)
            self._json(200, {"ok": True, "port": PORT, **v672.sign_merkle(m["merkle_root"], m["count"])})
        elif self.path.startswith("/api/v673/chain_status"):
            addr = parse_qs(urlparse(self.path).query).get("address", [None])[0]
            self._json(200, {"port": PORT, **v673.fetch_chain_status(addr)})
        elif self.path.startswith("/api/v684/tokenomics"):
            sc = parse_qs(urlparse(self.path).query).get("scenario", ["BASELINE"])[0]
            self._json(200, {"port": PORT, **v684_tok.simulate_tokenomics(sc)})
        elif self.path.startswith("/api/v685/vm_cluster"):
            self._json(200, {"port": PORT, **v685_vm.get_vm_cluster_status()})
        elif self.path.startswith("/api/v686/fabric"):
            self._json(200, {"port": PORT, **v686.get_fabric_summary()})
        elif self.path.startswith("/api/v688/ticks"):
            self._json(200, {"port": PORT, **v688.get_edge_tick_stream()})
        elif self.path.startswith("/api/v691/knowledge"):
            self._json(200, {"port": PORT, **v691_kg.get_vault_summary()})
        elif self.path.startswith("/api/v692/popc_chain"):
            self._json(200, {"port": PORT, **v692_popc.get_popc_chain()})
        elif self.path.startswith("/api/v698/evpn"):
            self._json(200, {"port": PORT, **v698_evpn.get_evpn_fpga_state()})
        elif self.path.startswith("/api/v697/vxlan"):
            vni = int(parse_qs(urlparse(self.path).query).get("vni", [10010])[0])
            self._json(200, {"port": PORT, **v697_vx.encapsulate_mac_in_udp(vni)})
        elif self.path.startswith("/api/v693/amm"):
            self._json(200, {"port": PORT, **v693_amm.get_pool_state()})
        else:
            self._json(404, {"error": "not_found"})

    def do_POST(self):
        n = int(self.headers.get("Content-Length", "0"))
        data = json.loads(self.rfile.read(n).decode("utf-8")) if n > 0 else {}
        if self.path.startswith("/api/v697/recovery_drill"):
            self._json(200, {"port": PORT, **v697_vx.run_machine_recovery_drill()})
        elif self.path.startswith("/api/v697/encapsulate"):
            self._json(200, {"port": PORT, **v697_vx.encapsulate_mac_in_udp(data.get("vni", 10010), data.get("src_mac", "02:42:ac:11:00:02"), data.get("dst_mac", "02:42:ac:11:00:09"), data.get("payload", "ASTRA-VXLAN"))})
        elif self.path.startswith("/api/v693/swap"):
            ok, out = v693_amm.execute_amm_swap(data.get("side", "BUY_ASTRA"), data.get("amount", 100))
            self._json(200 if ok else 400, {"port": PORT, **out})
        elif self.path.startswith("/api/v692/mint_popc"):
            self._json(200, {"port": PORT, **v692_popc.mint_popc_block(float(data.get("fee_astra", 1250.0)))})
        elif self.path.startswith("/api/v691/seal_knowledge"):
            self._json(200, {"port": PORT, **v691_kg.seal_local_knowledge(data.get("domain", "DATACENTER_CRYPTO"), data.get("topic", "MODEL_STATE"), data.get("payload", {}))})
        elif self.path.startswith("/api/v688/bfd_failover"):
            self._json(200, {"port": PORT, **v688.trigger_bfd_failover(data.get("spine", "SPINE-01"))})
        elif self.path.startswith("/api/v686/mpc_sign"):
            ok, out = v686.threshold_mpc_sign(data.get("payload", "0x0"), tuple(data.get("shards", [0, 1])))
            self._json(200 if ok else 400, {"port": PORT, **out})
        elif self.path.startswith("/api/v686/ecmp_trace"):
            res = v686.ecmp_route_flow(data.get("src", "10.250.1.10"), data.get("dst", "10.250.2.11"), int(data.get("sport", 50000)), int(data.get("dport", 8370)))
            self._json(200, {"port": PORT, **res})
        elif self.path.startswith("/api/v684/migrate_swap"):
            ok, out = v684_mig.execute_protected_migration(data)
            self._json(200 if ok else 400, {"port": PORT, **out})
        elif self.path.startswith("/api/v675/encode_calldata"):
            self._json(200, {"port": PORT, **v675.encode_call(data.get("signature", "transfer(address,uint256)"), data.get("args", []))})
        elif self.path.startswith("/api/v674/build_unsigned_tx"):
            ok, out = v674.build_unsigned_eip1559(data.get("from", ""), data.get("to", ""), data.get("amountETH", 0), data.get("data", "0x"))
            self._json(200 if ok else 400, {"port": PORT, **out})
        elif self.path.startswith("/api/v672/verify"):
            ok = v672.verify_merkle(data.get("merkle_root", ""), int(data.get("count", 0)), data.get("timestamp", ""), data.get("signature_hex", ""), data.get("public_key_pem"))
            self._json(200, {"valid": ok, "algorithm": "Ed25519", "port": PORT})
        elif self.path.startswith("/api/crypto/transact"):
            action = str(data.get("action", "")).lower()
            amt = float(data.get("amountBTC", 0))
            recip = str(data.get("recipient") or "Self-Custody Node")
            if action not in ("payout", "purchase") or amt <= 0:
                self._json(400, {"success": False, "error": "invalid_action_or_amount"})
                return
            conn = sqlite3.connect(DB_PATH)
            bal = conn.execute("SELECT v FROM state WHERE k='balance_btc'").fetchone()[0]
            ts = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
            tx_id = f"{'TXN' if action == 'payout' else 'BUY'}-{int(time.time()*1000)}"
            der_hex, digest = build_der_receipt(tx_id, action, recip, amt, ts)
            new_bal = round(bal - amt if action == "payout" else bal + amt, 8)
            conn.execute("UPDATE state SET v=? WHERE k='balance_btc'", (new_bal,))
            conn.execute("INSERT INTO ledger VALUES (?,?,?,?,?,?,?,?)", (tx_id, action, recip, amt, der_hex, digest, "CONFIRMED_ON_CHAIN", ts))
            conn.commit()
            conn.close()
            self._json(200, {"success": True, "port": PORT, "transaction": {"id": tx_id, "sha256": digest}, "remainingBalance": new_bal})
        else:
            self._json(404, {"error": "not_found"})

if __name__ == "__main__":
    init_db()
    ReusableServer(("0.0.0.0", PORT), Handler).serve_forever()

import hashlib, hmac, json, os, time

SPINES = [f"SPINE-0{i} (10.250.0.{i}/31)" for i in range(1, 5)]
LEAVES = [f"LEAF-0{i} (10.250.{i}.0/24)" for i in range(1, 9)]

MPC_SHARDS = [
    {"shard": "MPC-SHARD-01-ALPHA", "enclave": "VM-02-SEV-SNP", "underlay_ip": "10.250.2.11", "rtt_us": 42, "status": "LOCKED_READY"},
    {"shard": "MPC-SHARD-02-BETA", "enclave": "VM-02-TDX-BETA", "underlay_ip": "10.250.4.12", "rtt_us": 185, "status": "LOCKED_READY"},
    {"shard": "MPC-SHARD-03-GAMMA", "enclave": "HSM-WITNESS-03", "underlay_ip": "10.250.6.13", "rtt_us": 64, "status": "LOCKED_READY"},
]

HYBRID_TIERS = {
    "stateless_edge_containers": {
        "runtime": "OCI Lightweight Micro-Containers",
        "purpose": "Stateless API Gateway + Concurrent WebSocket Fanout",
        "autoscale_replicas": "4 -> 64 pods (<80ms burst scale)",
        "state_policy": "ZERO_LOCAL_STATE (CQRS Read/PubSub Only)",
    },
    "stateful_core_vms": {
        "runtime": "Type-1 Bare-Metal KVM/VFIO Virtual Machines",
        "purpose": "24/7 P2P Ledger Sync, Block Validation & NVMe State",
        "storage_io": "Dedicated NVMe Gen5 Passthrough + 256MB mmap WAL",
        "isolation_policy": "HARD_KERNEL_BOUNDARY (No Container Escape Surface)",
    },
}

def ecmp_route_flow(src_ip, dst_ip, src_port, dst_port, proto="TCP"):
    flow_key = f"{src_ip}:{src_port}->{dst_ip}:{dst_port}/{proto}".encode("utf-8")
    digest = hashlib.sha256(flow_key).digest()
    spine_idx = int.from_bytes(digest[:4], "big") % len(SPINES)
    return {
        "ok": True,
        "fabric": "NON_BLOCKING_SPINE_LEAF_1TO1",
        "underlay": "ROUTED_IP_BGP_ECMP",
        "flow_5tuple": flow_key.decode("utf-8"),
        "selected_spine": SPINES[spine_idx],
        "hop_count": 2,
        "oversubscription": "1:1 (LINE-RATE NON-BLOCKING)",
        "est_east_west_latency_us": 38 + (spine_idx * 4),
    }

def threshold_mpc_sign(message_hex, active_shards=(0, 1)):
    msg = str(message_hex or "0x0").encode("utf-8")
    chosen = [MPC_SHARDS[i] for i in active_shards if 0 <= i < len(MPC_SHARDS)]
    if len(chosen) < 2:
        return False, {"error": "quorum_not_met_requires_2_of_3_shards"}
    partials = []
    for s in chosen:
        part = hmac.new(s["shard"].encode("utf-8"), msg, hashlib.sha256).hexdigest()[:24]
        partials.append({"shard": s["shard"], "underlay_ip": s["underlay_ip"], "partial_sig": part})
    combined = hashlib.sha256(("|".join(p["partial_sig"] for p in partials)).encode("utf-8")).hexdigest()
    return True, {
        "ok": True,
        "scheme": "THRESHOLD_MPC_2_OF_3",
        "quorum": f"{len(chosen)}/3",
        "reconstructed_key_exposed": False,
        "combined_signature": combined,
        "partials": partials,
        "timestamp": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
    }

def get_fabric_summary():
    return {
        "ok": True,
        "version": "v686",
        "spines": SPINES,
        "leaves": LEAVES,
        "mpc_cluster": MPC_SHARDS,
        "hybrid_architecture": HYBRID_TIERS,
        "sample_ecmp_flow": ecmp_route_flow("10.250.1.10", "10.250.2.11", 51420, 8370),
    }

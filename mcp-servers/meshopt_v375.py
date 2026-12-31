import time
import numpy as np

def _oct_encode(normals: np.ndarray) -> np.ndarray:
    n = normals / (np.linalg.norm(normals, axis=1, keepdims=True) + 1e-8)
    inv_l1 = 1.0 / (np.abs(n[:, 0]) + np.abs(n[:, 1]) + np.abs(n[:, 2]) + 1e-8)
    p = n[:, :2] * inv_l1[:, None]
    mask = n[:, 2] < 0.0
    px, py = p[mask, 0].copy(), p[mask, 1].copy()
    p[mask, 0] = (1.0 - np.abs(py)) * np.where(px >= 0.0, 1.0, -1.0)
    p[mask, 1] = (1.0 - np.abs(px)) * np.where(py >= 0.0, 1.0, -1.0)
    return np.clip(np.round(p * 32767.0), -32768, 32767).astype(np.int16)

def compute_acmr(indices: np.ndarray, cache_size: int = 32) -> float:
    tris = indices.reshape(-1, 3)
    if len(tris) == 0:
        return 0.0
    fifo, misses = [], 0
    for tri in tris:
        for v in tri:
            v_int = int(v)
            if v_int not in fifo:
                misses += 1
                fifo.append(v_int)
                if len(fifo) > cache_size:
                    fifo.pop(0)
    return round(misses / len(tris), 4)

def optimize_vertex_cache_tipsify(indices: np.ndarray, num_verts: int, cache_size: int = 32) -> np.ndarray:
    tris = indices.reshape(-1, 3).astype(np.int32)
    num_tris = len(tris)
    if num_tris == 0:
        return indices
    valence = np.bincount(tris.ravel(), minlength=num_verts).astype(np.int32)
    adj = [[] for _ in range(num_verts)]
    for t_idx, (a, b, c) in enumerate(tris):
        adj[a].append(t_idx); adj[b].append(t_idx); adj[c].append(t_idx)

    emitted = np.zeros(num_tris, dtype=bool)
    cache_stamp = np.zeros(num_verts, dtype=np.int32)
    out_tris = np.empty_like(tris)
    out_ptr, time_stamp, cursor = 0, cache_size + 1, 0
    dead_end = []

    while out_ptr < num_tris:
        best_v, best_score = -1, -1
        for v in set(dead_end[-16:]):
            if valence[v] > 0:
                age = time_stamp - cache_stamp[v]
                score = (cache_size - age) if age < cache_size else 0
                if score > best_score or (score == best_score and valence[v] > 0):
                    best_score, best_v = score, v
        if best_v == -1:
            while cursor < num_verts and valence[cursor] == 0:
                cursor += 1
            if cursor >= num_verts:
                break
            best_v = cursor

        for t_idx in adj[best_v]:
            if not emitted[t_idx]:
                emitted[t_idx] = True
                tri = tris[t_idx]
                out_tris[out_ptr] = tri
                out_ptr += 1
                for v in tri:
                    valence[v] -= 1
                    dead_end.append(int(v))
                    if time_stamp - cache_stamp[v] > cache_size:
                        cache_stamp[v] = time_stamp
                        time_stamp += 1
    return out_tris[:out_ptr].ravel()

def optimize_vertex_fetch_and_quantize(positions: np.ndarray, normals: np.ndarray, uvs: np.ndarray, indices: np.ndarray) -> dict:
    t0 = time.perf_counter()
    num_verts = len(positions)
    acmr_before = compute_acmr(indices, 32)
    opt_indices = optimize_vertex_cache_tipsify(indices, num_verts, 32)
    acmr_after = compute_acmr(opt_indices, 32)

    remap = np.full(num_verts, -1, dtype=np.int32)
    next_v = 0
    remapped_indices = np.empty_like(opt_indices)
    for i, old_v in enumerate(opt_indices):
        nv = remap[old_v]
        if nv == -1:
            nv = next_v
            remap[old_v] = nv
            next_v += 1
        remapped_indices[i] = nv

    inv_order = np.argsort(remap[remap >= 0])
    pos_ord, nrm_ord, uv_ord = positions[inv_order], normals[inv_order], uvs[inv_order]

    p_min = pos_ord.min(axis=0)
    p_scale = np.maximum(pos_ord.max(axis=0) - p_min, 1e-6)
    pos_f16 = ((pos_ord - p_min) / p_scale).astype(np.float16)
    nrm_oct16 = _oct_encode(nrm_ord)
    uv_f16 = uv_ord.astype(np.float16)

    raw_bytes = num_verts * 32 + len(indices) * 4
    opt_idx_dtype = np.uint16 if next_v <= 65535 else np.uint32
    opt_bytes = next_v * 14 + len(remapped_indices) * np.dtype(opt_idx_dtype).itemsize

    return {
        "version": "v375-meshopt",
        "vertex_count": int(next_v),
        "triangle_count": int(len(remapped_indices) // 3),
        "acmr_before": acmr_before,
        "acmr_after": acmr_after,
        "stride_before_bytes": 32,
        "stride_after_bytes": 14,
        "bandwidth_reduction_pct": round((1.0 - (opt_bytes / max(raw_bytes, 1))) * 100.0, 2),
        "index_type": "uint16" if opt_idx_dtype == np.uint16 else "uint32",
        "aabb_min": [round(float(x), 5) for x in p_min],
        "aabb_scale": [round(float(x), 5) for x in p_scale],
        "elapsed_ms": round((time.perf_counter() - t0) * 1000.0, 3),
    }

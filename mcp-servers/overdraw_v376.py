import time
import numpy as np
from meshopt_v375 import optimize_vertex_cache_tipsify, compute_acmr

def optimize_overdraw_clusters(
    positions: np.ndarray,
    indices: np.ndarray,
    cam_pos: np.ndarray,
    cluster_size: int = 64,
    cache_size: int = 32,
) -> dict:
    t0 = time.perf_counter()
    num_verts = len(positions)
    cached_indices = optimize_vertex_cache_tipsify(indices, num_verts, cache_size)
    tris = cached_indices.reshape(-1, 3)
    num_tris = len(tris)
    if num_tris == 0:
        return {"version": "v376-overdraw", "clusters": 0, "overdraw_factor": 1.0}

    tri_verts = positions[tris]
    centroids = tri_verts.mean(axis=1)
    view_dir = centroids.mean(axis=0) - cam_pos
    view_norm = np.linalg.norm(view_dir)
    view_dir = view_dir / (view_norm + 1e-8)

    # Approximate pixel overdraw before sorting via projected depth buckets
    depths_before = (centroids - cam_pos) @ view_dir
    bucket_count = 32
    d_min, d_max = float(depths_before.min()), float(depths_before.max()) + 1e-6
    buckets = np.clip(((depths_before - d_min) / (d_max - d_min) * bucket_count).astype(np.int32), 0, bucket_count - 1)
    occ = np.zeros(bucket_count, dtype=np.int32)
    occluded_before = 0
    for b in buckets:
        if occ[:b].sum() > 0:
            occluded_before += 1
        occ[b] += 1

    # Partition cache-ordered triangles into contiguous meshlet clusters
    num_clusters = (num_tris + cluster_size - 1) // cluster_size
    cluster_depths = np.empty(num_clusters, dtype=np.float32)
    for c in range(num_clusters):
        s = c * cluster_size
        e = min(s + cluster_size, num_tris)
        cluster_depths[c] = float(depths_before[s:e].mean())

    # Sort meshlet clusters front-to-back (ascending depth from camera)
    cluster_order = np.argsort(cluster_depths)
    sorted_tris = np.concatenate(
        [tris[c * cluster_size : min((c + 1) * cluster_size, num_tris)] for c in cluster_order],
        axis=0,
    )
    sorted_indices = sorted_tris.ravel()

    # Measure Early-Z occlusion after front-to-back cluster sort
    depths_after = (positions[sorted_tris].mean(axis=1) - cam_pos) @ view_dir
    buckets_after = np.clip(((depths_after - d_min) / (d_max - d_min) * bucket_count).astype(np.int32), 0, bucket_count - 1)
    occ.fill(0)
    early_z_culled = 0
    for b in buckets_after:
        if occ[:b].sum() > 0:
            early_z_culled += 1
        occ[b] += 1

    acmr_final = compute_acmr(sorted_indices, cache_size)
    overdraw_saved_pct = round((early_z_culled / max(num_tris, 1)) * 100.0, 2)

    return {
        "version": "v376-overdraw-h1g1",
        "target_rig": "Unitree-H1-G1-Twin",
        "triangle_count": int(num_tris),
        "cluster_size": int(cluster_size),
        "cluster_count": int(num_clusters),
        "acmr_preserved": acmr_final,
        "early_z_culled_tris": int(early_z_culled),
        "overdraw_reduction_pct": overdraw_saved_pct,
        "cam_pos": [round(float(x), 3) for x in cam_pos],
        "elapsed_ms": round((time.perf_counter() - t0) * 1000.0, 3),
    }

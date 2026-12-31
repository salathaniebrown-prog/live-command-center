import struct, time
import numpy as np

# std430 SSBO Data Layouts:
# MeshletDescriptor (32 bytes): sphere[4] (16B) + cone_axis_cutoff[4] (4B) + vert_offset (4B) + tri_offset (4B) + counts (4B)
# VkDrawIndexedIndirectCommand (20 bytes): indexCount, instanceCount, firstIndex, vertexOffset, firstInstance
MESHLET_SSBO_DTYPE = np.dtype([
    ("cx", "<f4"), ("cy", "<f4"), ("cz", "<f4"), ("radius", "<f4"),
    ("cone_x", "<i1"), ("cone_y", "<i1"), ("cone_z", "<i1"), ("cone_cutoff", "<i1"),
    ("vertex_offset", "<u4"), ("triangle_offset", "<u4"),
    ("vertex_count", "<u2"), ("triangle_count", "<u2"),
])

INDIRECT_CMD_DTYPE = np.dtype([
    ("indexCount", "<u4"),
    ("instanceCount", "<u4"),
    ("firstIndex", "<u4"),
    ("vertexOffset", "<i4"),
    ("firstInstance", "<u4"),
])

NVIDIA_DEVICE_FEATURES = {
    "VK_EXT_mesh_shader": {"taskShader": True, "meshShader": True, "multiviewMeshShader": True},
    "VkPhysicalDeviceVulkan12Features": {
        "drawIndirectCount": True,
        "storageBuffer8BitAccess": True,
        "shaderFloat16": True,
        "shaderInt8": True,
        "bufferDeviceAddress": True,
    },
    "VkPhysicalDeviceFeatures": {
        "multiDrawIndirect": True,
        "drawIndirectFirstInstance": True,
        "shaderInt16": True,
    },
    "limits": {"maxMeshOutputVertices": 256, "maxMeshOutputPrimitives": 256, "subgroupSize": 32},
}

def build_meshlet_ssbo(positions: np.ndarray, indices: np.ndarray, max_tris: int = 64) -> np.ndarray:
    tris = indices.reshape(-1, 3)
    num_tris = len(tris)
    num_meshlets = (num_tris + max_tris - 1) // max_tris
    ssbo = np.zeros(num_meshlets, dtype=MESHLET_SSBO_DTYPE)

    for m in range(num_meshlets):
        s = m * max_tris
        e = min(s + max_tris, num_tris)
        m_tris = tris[s:e]
        pts = positions[m_tris.ravel()]
        center = pts.mean(axis=0)
        radius = float(np.linalg.norm(pts - center, axis=1).max())

        v0, v1, v2 = positions[m_tris[:, 0]], positions[m_tris[:, 1]], positions[m_tris[:, 2]]
        fn = np.cross(v1 - v0, v2 - v0)
        fn /= (np.linalg.norm(fn, axis=1, keepdims=True) + 1e-8)
        axis = fn.mean(axis=0)
        axis /= (np.linalg.norm(axis) + 1e-8)
        min_dot = float((fn @ axis).min())
        cutoff = math.sqrt(max(0.0, 1.0 - min_dot * min_dot)) if min_dot > 0.0 else 1.0

        ssbo[m]["cx"], ssbo[m]["cy"], ssbo[m]["cz"] = center[0], center[1], center[2]
        ssbo[m]["radius"] = radius
        ssbo[m]["cone_x"] = int(np.clip(axis[0] * 127.0, -127, 127))
        ssbo[m]["cone_y"] = int(np.clip(axis[1] * 127.0, -127, 127))
        ssbo[m]["cone_z"] = int(np.clip(axis[2] * 127.0, -127, 127))
        ssbo[m]["cone_cutoff"] = int(np.clip(cutoff * 127.0, -127, 127))
        ssbo[m]["vertex_offset"] = int(m_tris.min())
        ssbo[m]["triangle_offset"] = int(s * 3)
        ssbo[m]["vertex_count"] = int(len(np.unique(m_tris)))
        ssbo[m]["triangle_count"] = int(e - s)
    return ssbo

import math

def compute_cull_and_indirect_dispatch(ssbo: np.ndarray, cam_pos: np.ndarray, fov_rad: float = 1.0472) -> dict:
    t0 = time.perf_counter()
    num_m = len(ssbo)
    centers = np.stack([ssbo["cx"], ssbo["cy"], ssbo["cz"]], axis=1)
    radii = ssbo["radius"]

    # Frustum + Backface Normal-Cone Culling Pass (Compute Shader Simulation)
    to_cam = cam_pos[None, :] - centers
    dist = np.linalg.norm(to_cam, axis=1) + 1e-8
    view_dir = to_cam / dist[:, None]

    cone_axes = np.stack([ssbo["cone_x"], ssbo["cone_y"], ssbo["cone_z"]], axis=1).astype(np.float32) / 127.0
    cone_cut = ssbo["cone_cutoff"].astype(np.float32) / 127.0

    # Backface cluster rejection: dot(-view_dir, cone_axis) >= cone_cutoff
    backface_culled = np.sum((-view_dir * cone_axes).sum(axis=1) >= cone_cut)
    # Near/Far frustum sphere rejection
    frustum_culled = np.sum((dist - radii > 12.0) | (dist + radii < 0.05))
    visible_mask = ((-view_dir * cone_axes).sum(axis=1) < cone_cut) & (dist - radii <= 12.0) & (dist + radii >= 0.05)
    visible_count = int(visible_mask.sum())

    # Build VkDrawIndexedIndirectCommand buffer (20B/cmd) + DrawCount atomic buffer (4B)
    vis_ssbo = ssbo[visible_mask]
    indirect_cmds = np.zeros(visible_count, dtype=INDIRECT_CMD_DTYPE)
    indirect_cmds["indexCount"] = vis_ssbo["triangle_count"].astype(np.uint32) * 3
    indirect_cmds["instanceCount"] = 1
    indirect_cmds["firstIndex"] = vis_ssbo["triangle_offset"]
    indirect_cmds["vertexOffset"] = 0
    indirect_cmds["firstInstance"] = np.arange(visible_count, dtype=np.uint32)

    # VkDispatchIndirectCommand: workgroupsX = ceil(num_meshlets / 32), Y = 1, Z = 1
    dispatch_indirect = {"x": int((num_m + 31) // 32), "y": 1, "z": 1, "workgroup_size": 32}

    return {
        "version": "v378-gpu-driven",
        "ports": {"primary": 8325, "mesh_bus": 8321},
        "ssbo_layout": {
            "binding_0_meshlets_bytes": int(ssbo.nbytes),
            "binding_1_indirect_cmds_bytes": int(indirect_cmds.nbytes),
            "binding_2_draw_count_bytes": 4,
            "alignment": "std430",
        },
        "barriers": [
            "VkMemoryBarrier(SHADER_WRITE_BIT -> INDIRECT_COMMAND_READ_BIT | SHADER_READ_BIT)",
            "vkCmdDispatchIndirect(computeCullPipe, indirectDispatchBuf, 0)",
            "vkCmdDrawIndexedIndirectCount(gfxPipe, indirectCmdBuf, 0, countBuf, 0, maxDraws, 20)",
        ],
        "dispatch_indirect": dispatch_indirect,
        "culling_stats": {
            "total_meshlets": int(num_m),
            "visible_meshlets": visible_count,
            "backface_cone_culled": int(backface_culled),
            "frustum_culled": int(frustum_culled),
            "cull_efficiency_pct": round((1.0 - (visible_count / max(num_m, 1))) * 100.0, 2),
        },
        "nvidia_mesh_features": NVIDIA_DEVICE_FEATURES,
        "elapsed_ms": round((time.perf_counter() - t0) * 1000.0, 3),
    }

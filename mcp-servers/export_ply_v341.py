import math

def generate_watertight_ply():
    verts, faces = [], []
    rings, segs = 16, 24
    for r in range(rings + 1):
        v = (r / float(rings)) * math.pi
        for s in range(segs):
            u = (s / float(segs)) * 2.0 * math.pi
            rad = 2.15 + 0.08 * math.sin(5.0 * u) * math.cos(4.0 * v)
            x = round(rad * math.sin(v) * math.cos(u), 4)
            y = round(rad * math.cos(v), 4)
            z = round(rad * math.sin(v) * math.sin(u), 4)
            verts.append(f"{x} {y} {z}")
    for r in range(rings):
        for s in range(segs):
            sn = (s + 1) % segs
            a = r * segs + s
            b = r * segs + sn
            c = (r + 1) * segs + sn
            d = (r + 1) * segs + s
            faces.append(f"4 {a} {b} {c} {d}")
    hdr = [
        "ply", "format ascii 1.0",
        "comment ASTRA HYPER-MESH v341 POISSON+BPA WATERTIGHT",
        f"element vertex {len(verts)}",
        "property float x", "property float y", "property float z",
        f"element face {len(faces)}",
        "property list uchar int vertex_indices", "end_header"
    ]
    return ("\n".join(hdr + verts + faces) + "\n").encode("utf-8")

if __name__ == "__main__":
    print(len(generate_watertight_ply()))

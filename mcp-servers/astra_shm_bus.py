import os, mmap, time, struct

TMP_DIR = os.environ.get("PREFIX", "/data/data/com.termux/files/usr") + "/tmp"
SHM_PATH = os.path.join(TMP_DIR, "astra_kinematics.shm")
FMT = "<dIddddddd"  # ts, seq, lx, ly, lz, rx, ry, rz, grip+mode (96 bytes padded to 128)
SIZE = 128

def _open_shm():
    os.makedirs(TMP_DIR, exist_ok=True)
    fd = os.open(SHM_PATH, os.O_RDWR | os.O_CREAT, 0o600)
    if os.fstat(fd).st_size < SIZE:
        os.write(fd, b"\x00" * SIZE)
    mm = mmap.mmap(fd, SIZE)
    os.close(fd)
    return mm

def write_shm_pose(lx, ly, lz, rx, ry, rz, grip, gd01_mode):
    mm = _open_shm()
    seq = struct.unpack_from("<I", mm, 8)[0] + 1
    packed_gm = round(float(grip), 3) + (int(gd01_mode) * 10.0)
    struct.pack_into(FMT, mm, 0, time.time(), seq, float(lx), float(ly), float(lz), float(rx), float(ry), float(rz), packed_gm)
    mm.flush()
    mm.close()
    return seq

def read_shm_pose():
    if not os.path.exists(SHM_PATH):
        return {"seq": 0, "gd01_mode": 0, "grip": 0.5}
    mm = _open_shm()
    ts, seq, lx, ly, lz, rx, ry, rz, packed_gm = struct.unpack_from(FMT, mm, 0)
    mm.close()
    gd01_mode = int(packed_gm // 10) % 3
    grip = round(packed_gm - (int(packed_gm // 10) * 10.0), 3)
    return {"ts": ts, "seq": seq, "lx": lx, "ly": ly, "lz": lz, "rx": rx, "ry": ry, "rz": rz, "grip": grip, "gd01_mode": gd01_mode}

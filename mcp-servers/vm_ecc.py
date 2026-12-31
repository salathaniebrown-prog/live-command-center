import json, random, time
from vm_index import WRITE_Q

ECC_STATE = {
    "scheme": "SECDED EXTENDED HAMMING (72,64)",
    "scrub_interval_sec": 300,
    "words_scrubbed": 1048576,
    "ce_corrected": 0,
    "ue_detected": 0,
    "last_syndrome": "0x00 (CLEAN)",
    "last_event": "NOMINAL_SCRUB"
}

def encode_secded_16(data16):
    d = [(data16 >> i) & 1 for i in range(16)]
    cw = [0] * 22
    data_pos = [3, 5, 6, 7, 9, 10, 11, 12, 13, 14, 15, 17, 18, 19, 20, 21]
    for bit, pos in zip(d, data_pos):
        cw[pos] = bit
    for p in (1, 2, 4, 8, 16):
        cw[p] = sum(cw[i] for i in range(1, 22) if i != p and (i & p)) % 2
    cw[0] = sum(cw[1:22]) % 2
    return sum(cw[i] << i for i in range(22))

def decode_secded_16(codeword):
    cw = [(codeword >> i) & 1 for i in range(22)]
    syndrome = 0
    for p in (1, 2, 4, 8, 16):
        parity = sum(cw[i] for i in range(1, 22) if (i & p)) % 2
        if parity:
            syndrome |= p
    overall = sum(cw[0:22]) % 2
    if syndrome == 0 and overall == 0:
        status = "CLEAN"
    elif syndrome != 0 and overall == 1:
        if 0 <= syndrome < 22:
            cw[syndrome] ^= 1
        status = "CE_SINGLE_BIT_CORRECTED"
    elif syndrome != 0 and overall == 0:
        status = "UE_DOUBLE_BIT_DETECTED"
    else:
        cw[0] ^= 1
        status = "CE_OVERALL_PARITY_CORRECTED"
    data_pos = [3, 5, 6, 7, 9, 10, 11, 12, 13, 14, 15, 17, 18, 19, 20, 21]
    recovered = sum(cw[pos] << idx for idx, pos in enumerate(data_pos))
    return status, syndrome, recovered

def run_ecc_scrub(inject_bits=0):
    sample = random.randint(0x1000, 0xFFFF)
    cw = encode_secded_16(sample)
    flipped = []
    if inject_bits == 1:
        b1 = random.randint(1, 21)
        cw ^= (1 << b1)
        flipped = [b1]
    elif inject_bits == 2:
        b1, b2 = random.sample(range(1, 22), 2)
        cw ^= (1 << b1) ^ (1 << b2)
        flipped = [b1, b2]

    status, syn, rec = decode_secded_16(cw)
    ECC_STATE["words_scrubbed"] += 65536
    if status.startswith("CE_"):
        ECC_STATE["ce_corrected"] += 1
    elif status.startswith("UE_"):
        ECC_STATE["ue_detected"] += 1

    ECC_STATE["last_syndrome"] = f"0x{syn:02X} ({status})"
    ECC_STATE["last_event"] = f"in=0x{sample:04X} out=0x{rec:04X} flips={flipped}"
    res = {
        "ok": True,
        "status": status,
        "syndrome": f"0x{syn:02X}",
        "flipped_bits": flipped,
        "recovered_match": (rec == sample) if inject_bits < 2 else False,
        "stats": ECC_STATE
    }
    WRITE_Q.put((time.time(), 8355, "ecc.scrub", json.dumps({"status": status, "syn": f"0x{syn:02X}", "ce": ECC_STATE["ce_corrected"], "ue": ECC_STATE["ue_detected"]})[:256]))
    return res

def get_ecc_status():
    return {"ok": True, "ecc": ECC_STATE}

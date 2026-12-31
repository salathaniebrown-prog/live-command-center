from pathlib import Path

sat_p = Path.home() / "projects/GIT-BASH/mcp-servers/satellite_telemetry.sh"
txt = sat_p.read_text()

if "noaa_kp_index" not in txt:
    old_feed = '"goes_xray": f"https://{noaa_host}/json/goes/primary/xrays-6-hour.json",'
    new_feed = '''"goes_xray": f"https://{noaa_host}/json/goes/primary/xrays-6-hour.json",
    "noaa_kp_index": f"https://{noaa_host}/products/noaa-planetary-k-index.json",'''
    txt = txt.replace(old_feed, new_feed)

    old_excl = 'if name not in {"iss_live", "goes_xray"}:'
    new_excl = 'if name not in {"iss_live", "goes_xray", "noaa_kp_index"}:'
    txt = txt.replace(old_excl, new_excl)

    old_sample = '''            if name == "goes_xray":
                last = data[-1]
                sample = [{"flux": last.get("flux"), "energy": last.get("energy"), "time": last.get("time_tag")}]'''
    new_sample = '''            if name == "goes_xray":
                last = data[-1]
                sample = [{"flux": last.get("flux"), "energy": last.get("energy"), "time": last.get("time_tag")}]
        elif isinstance(data, list) and name == "noaa_kp_index" and len(data) > 1:
            row = data[-1]
            kp_val = float(row[1]) if len(row) > 1 else 0.0
            storm = "G0_QUIET" if kp_val < 5 else ("G1_MINOR" if kp_val < 6 else ("G2_MOD" if kp_val < 7 else "G3_STRONG"))
            sample = [{"time_tag": row[0], "kp_index": kp_val, "storm_scale": storm}]'''
    txt = txt.replace(old_sample, new_sample)
    sat_p.write_text(txt)
    print("NOAA_KP_PATCHED_INTO_SAT_TELEMETRY")

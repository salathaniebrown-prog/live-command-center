import json, random, time
from pathlib import Path
from vm_index import WRITE_Q

GIS_MEDIA = {
    "crs": "EPSG:4326 (WGS84) // NC-STATE-PLANE-3200",
    "site_anchor": {"lat": 36.1048, "lon": -79.9352, "elev_m": 274.3, "corridor": "NC-68 / I-73 / PTI-GSO"},
    "active_layer": "ALL_GIS_LAYERS",
    "layers": [
        {"id": "GIS-PARCEL-HI-185AC", "type": "Polygon", "desc": "185-Acre Heavy Industrial Parcel & Setbacks", "status": "ACTIVE"},
        {"id": "GIS-DUKE-230KV-ROW", "type": "LineString", "desc": "Duke Energy 230kV Transmission Right-of-Way", "status": "ACTIVE"},
        {"id": "GIS-FIBER-DWDM-3K", "type": "LineString", "desc": "NC-68 / I-40 Carrier-Neutral Dark Fiber Ring", "status": "ACTIVE"},
        {"id": "GIS-FAA-PART77-CONE", "type": "MultiPolygon", "desc": "PTI-GSO Runway 05R/23L Obstruction Surface", "status": "CLEARED"},
        {"id": "GIS-LIDAR-DEM-1M", "type": "Raster_1m", "desc": "1-Meter LiDAR Digital Elevation & Stormwater Basin", "status": "ACTIVE"}
    ],
    "footage_workflows": [
        {"id": "WF-4K-DRONE-ORTHO", "res": "4K DCI (4096x2160 @ 60fps)", "codec": "ProRes 422 HQ / EXR", "bitrate": "880 Mbps", "status": "RENDERING"},
        {"id": "WF-4K-TWIN-FLYTHRU", "res": "4K UHD (3840x2160 @ 60fps)", "codec": "ACEScg -> HEVC 10-bit", "bitrate": "160 Mbps", "status": "READY"},
        {"id": "WF-HD-NOC-WALL-SDI", "res": "Full HD (1920x1080 @ 60fps)", "codec": "H.264 High@L4.2 Low-Latency", "bitrate": "28 Mbps", "status": "STREAMING"}
    ]
}

def get_gis_media_status():
    return {"ok": True, "gis": GIS_MEDIA}

def toggle_gis_layer(layer="ALL_GIS_LAYERS"):
    GIS_MEDIA["active_layer"] = layer
    res = {"ok": True, "active_layer": layer, "crs": GIS_MEDIA["crs"]}
    WRITE_Q.put((time.time(), 8355, "gis.layer", json.dumps(res)[:256]))
    return res

def run_footage_workflow(wf_id="WF-4K-DRONE-ORTHO"):
    for wf in GIS_MEDIA["footage_workflows"]:
        if wf["id"] == wf_id:
            wf["status"] = "ACTIVE_60FPS"
            res = {"ok": True, "workflow": wf_id, "res": wf["res"], "codec": wf["codec"], "bitrate": wf["bitrate"]}
            WRITE_Q.put((time.time(), 8355, "gis.footage", json.dumps(res)[:256]))
            return res
    return {"ok": False, "error": f"Unknown footage workflow: {wf_id}"}

def export_site_geojson():
    a = GIS_MEDIA["site_anchor"]
    geo = {
        "type": "FeatureCollection",
        "crs": {"type": "name", "properties": {"name": GIS_MEDIA["crs"]}},
        "features": [
            {
                "type": "Feature",
                "properties": {"name": "Facility A 1GW AI Campus", "elev_m": a["elev_m"], "corridor": a["corridor"]},
                "geometry": {"type": "Point", "coordinates": [a["lon"], a["lat"]]}
            }
        ]
    }
    return {"ok": True, "geojson": geo}

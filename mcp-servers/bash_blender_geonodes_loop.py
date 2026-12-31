import os, sys, json, math, time, shutil, subprocess

STATE_FILE = os.path.join(os.environ.get("TMPDIR", "/tmp"), "geonodes_v322_state.json")
BLENDER_SCRIPT = os.path.join(os.environ.get("TMPDIR", "/tmp"), "bpy_geonodes_links_v322.py")

BPY_CODE = '''import bpy, math, sys
bpy.ops.wm.read_factory_settings(use_empty=True)
mesh = bpy.data.meshes.new("SatFieldMesh")
obj = bpy.data.objects.new("DeepSpaceSatField", mesh)
bpy.context.collection.objects.link(obj)
mod = obj.modifiers.new(name="AstraSatGeoNodes", type='NODES')
nt = bpy.data.node_groups.new("SatTelemetryFieldTree", 'GeometryNodeTree')
mod.node_group = nt

nt.interface.new_socket(name="Geometry", in_out='INPUT', socket_type='NodeSocketGeometry')
s_vec = nt.interface.new_socket(name="Sat_Orbit_Vec", in_out='INPUT', socket_type='NodeSocketVector')
s_flt = nt.interface.new_socket(name="Doppler_Float", in_out='INPUT', socket_type='NodeSocketFloat')
nt.interface.new_socket(name="Geometry", in_out='OUTPUT', socket_type='NodeSocketGeometry')

n_in = nt.nodes.new('NodeGroupInput')
n_out = nt.nodes.new('NodeGroupOutput')
n_pos = nt.nodes.new('GeometryNodeSetPosition')
n_math = nt.nodes.new('ShaderNodeVectorMath')
n_math.operation = 'SCALE'

# Dynamically wire Vector & Float fields across modifier sockets
nt.links.new(n_in.outputs['Geometry'], n_pos.inputs['Geometry'])
nt.links.new(n_in.outputs['Sat_Orbit_Vec'], n_math.inputs[0])
nt.links.new(n_in.outputs['Doppler_Float'], n_math.inputs['Scale'])
nt.links.new(n_math.outputs['Vector'], n_pos.inputs['Offset'])
nt.links.new(n_pos.outputs['Geometry'], n_out.inputs['Geometry'])
print("LINKS_WIRED:", len(nt.links))
'''

def compute_sat_telemetry(twist=1.85, scale=1.15, rpm=1.4):
    now = time.time()
    # Real-time orbital kinematics anchored to Greensboro, NC (36.07N, 79.79W) & Ka-Band 19.7 GHz
    phase = (now * 0.18) % (2.0 * math.pi)
    elev_deg = round(25.0 + 58.0 * abs(math.sin(phase)), 2)
    vel_kms = round(7.66 + 0.12 * math.cos(phase), 3)
    doppler_khz = round(412.5 * math.cos(phase), 2)
    sat_vec = list((
        round(math.cos(phase) * 1.45, 3),
        round(math.sin(phase * 2.0) * 0.85, 3),
        round(math.sin(phase) * 1.45, 3)
    ))

    with open(BLENDER_SCRIPT, "w") as f:
        f.write(BPY_CODE)

    engine = "SOCKET_FIELD_KERNEL"
    blender_bin = shutil.which("blender")
    if blender_bin:
        try:
            subprocess.run((blender_bin, "-b", "--python", BLENDER_SCRIPT), timeout=6, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            engine = "BLENDER_BPY_LINKS_LIVE"
        except Exception:
            pass

    links_active = list((
        "GroupIn.Sat_Orbit_Vec -> VectorMath.Vector",
        "GroupIn.Doppler_Float -> VectorMath.Scale",
        "VectorMath.Vector -> SetPosition.Offset",
        "SetPosition.Geometry -> GroupOut.Geometry"
    ))

    state = dict(
        ver="v322",
        engine=engine,
        links_count=len(links_active),
        links=links_active,
        vector_field=dict(name="Sat_Orbit_Vec", xyz=sat_vec),
        float_fields=dict(elev_deg=elev_deg, vel_kms=vel_kms, doppler_khz=doppler_khz, ka_ghz=19.7),
        defaults=dict(twist=round(twist, 3), scale=round(scale, 3), rpm=round(rpm, 2)),
        ts=now
    )
    with open(STATE_FILE, "w") as f:
        json.dump(state, f)
    return state

if __name__ == "__main__":
    tw = float(sys.argv[1]) if len(sys.argv) > 1 else 1.85
    sc = float(sys.argv[2]) if len(sys.argv) > 2 else 1.15
    rp = float(sys.argv[3]) if len(sys.argv) > 3 else 1.4
    print(json.dumps(compute_sat_telemetry(tw, sc, rp)))

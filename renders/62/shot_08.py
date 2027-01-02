"""Topic 62, shot 8 - 1799-1800: an East India Company sailing ship heads for England across the ocean at sunset,
carrying Tipu's treasures."""
import os, sys, math
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "lib"))
import kk3d as K
import bpy, bmesh

out, w, h, s = K.args()
K.new_scene()
K.sky(sun_elev=2.5, sun_rot=176, strength=0.5, sun_strength=3.0, sun_color=(1.0, 0.55, 0.30), dust=4.0, air=1.3)

# ocean with real wave simulation
bpy.ops.mesh.primitive_plane_add(size=2, location=(0, 0, 0))
sea = bpy.context.object; sea.name = "ocean"
oc = sea.modifiers.new("ocean", "OCEAN")
oc.geometry_mode = "GENERATE"; oc.size = 1.0; oc.spatial_size = 120; oc.repeat_x = 6; oc.repeat_y = 6
oc.resolution = 16; oc.wave_scale = 2.2; oc.choppiness = 1.3; oc.wind_velocity = 18; oc.wave_alignment = 0.4
oc.random_seed = 3
sea.location = (-360, -100, 0)
sea.data.materials.append(K.water("sea", (0.02, 0.05, 0.07), rough=0.05, wave_scale=6))
bpy.ops.object.shade_smooth()

# hull: loft cross-sections along the length (bow narrow, stern wide and high)
hullwood, paint = K.wood("hull", (0.05, 0.035, 0.025), scale=1.0), K.plaster("paint", (0.55, 0.45, 0.20), scale=3)
L, B, D = 34.0, 9.0, 5.0
bm = bmesh.new(); rings = []
N = 16
for i in range(N + 1):
    t = i / N                                     # 0 = stern, 1 = bow
    x = -L / 2 + L * t
    half = B / 2 * (1 - (2 * t - 1) ** 4) ** 0.5 if t > 0.02 else B / 2 * 0.75
    half = max(half, 0.15)
    top = D * (1.0 + 0.35 * (1 - t) ** 3 + 0.15 * t ** 4)   # raised stern castle, slight bow sheer
    ring = []
    for j in range(9):
        a = math.pi * j / 8                       # half-round section from port to starboard through the keel
        y = -half * math.cos(a)
        z = top - (top + 0.6) * math.sin(a) ** 1.4
        ring.append(bm.verts.new((x, y, z)))
    rings.append(ring)
for r0, r1 in zip(rings, rings[1:]):
    for j in range(8):
        bm.faces.new((r0[j], r0[j + 1], r1[j + 1], r1[j]))
bm.faces.new(list(reversed(rings[0]))); bm.faces.new(rings[-1])
me = bpy.data.meshes.new("hull"); bm.to_mesh(me); bm.free()
hull = bpy.data.objects.new("hull", me); bpy.context.collection.objects.link(hull)
hull.data.materials.append(hullwood); hull.data.materials.append(paint)
for poly in hull.data.polygons:                   # a painted band along the gun deck
    if 0.55 * D < poly.center.z < 0.8 * D:
        poly.material_index = 1
sub = hull.modifiers.new("sub", "SUBSURF"); sub.levels = 2; sub.render_levels = 2
hull.modifiers.new("solid", "SOLIDIFY").thickness = 0.2
bpy.context.view_layer.objects.active = hull; bpy.ops.object.shade_smooth()

# gun ports along the side
dark = K.wood("ports", (0.02, 0.02, 0.02))
for i in range(10):
    x = -L / 2 + 5 + i * 2.6
    for side in (-1, 1):
        K.box((x, side * (B / 2 - 0.05), D * 0.66), (0.7, 0.15, 0.6), dark, bevel=0.02)

# masts, yards and sails (slightly billowing cloth)
canvas = K.cloth("canvas", (0.82, 0.76, 0.62), sheen=0.3)
for mx, mh, sc in ((-9, 26, 0.85), (1, 32, 1.0), (10, 24, 0.8)):
    K.cyl((mx, 0, D + mh / 2), 0.35, mh, hullwood, 16, 0)
    for k, (z, wd, ht) in enumerate(((D + 7, 14, 6.5), (D + 14, 11.5, 5.5), (D + 20, 9, 4.5))):
        if z + ht / 2 > D + mh:
            continue
        wd, ht = wd * sc, ht * sc
        K.cyl((mx, 0, z + ht / 2 + 0.2), 0.16, wd + 1.0, hullwood, 8, 0, rot=(math.pi / 2, 0, 0))
        bpy.ops.mesh.primitive_grid_add(x_subdivisions=12, y_subdivisions=12, size=1, location=(mx + 0.6, 0, z))
        sail = bpy.context.object; sail.rotation_euler = (math.pi / 2, 0, math.pi / 2)
        sail.scale = (wd, ht, 1)
        bpy.ops.object.transform_apply(rotation=True, scale=True)
        bd = sail.modifiers.new("billow", "SIMPLE_DEFORM"); bd.deform_method = "BEND"; bd.angle = math.radians(18)
        bd.deform_axis = "Z"
        sail.data.materials.append(canvas); bpy.ops.object.shade_smooth()
K.cyl((L / 2 + 5, 0, D + 2.5), 0.25, 12, hullwood, 12, 0, rot=(0, math.radians(70), 0))   # bowsprit
flag = K.cloth("flag", (0.75, 0.70, 0.62))
K.box((-9, 0, D + 26.8), (0.05, 2.6, 1.6), flag, bevel=0)
K.box((0, 0, 0), (1, 1, 1), None, bevel=0).hide_render = True   # keep selection sane

hull_grp = [o for o in bpy.data.objects if o.name not in ("ocean", "sun", "cam")]
for o in hull_grp:
    if o.type == "MESH" and o.parent is None and o != sea:
        o.parent = None
# place the ship: slightly heeled, quartering away from the camera
import mathutils
rig = bpy.data.objects.new("ship", None); bpy.context.collection.objects.link(rig)
for o in list(bpy.data.objects):
    if o.type == "MESH" and o != sea:
        o.parent = rig
rig.location = (-4, 110, -1.0); rig.rotation_euler = (math.radians(3), 0, math.radians(245))

K.camera(loc=(0, -6, 2.2), target=(-2, 110, 13), lens=50)
K.render(out, w, h, s, exposure=-0.9)

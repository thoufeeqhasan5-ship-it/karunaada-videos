"""Topic 62, shot 4 - Tipu Sultan's durbar hall, Srirangapatna, 1790s: teak pillars, tiger-stripe walls,
a gilded throne platform, sunbeams through arched windows."""
import os, sys, math
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "lib"))
import kk3d as K

out, w, h, s = K.args()
K.new_scene()
K.sky(sun_elev=22, sun_rot=250, strength=0.3, sun_strength=9.0, sun_color=(1.0, 0.82, 0.62))
K.haze(size=(30, 44, 12), center=(0, 14, 6), density=0.007, color=(1.0, 0.9, 0.8), anisotropy=0.6)   # dust in the air: visible sunbeams

floor = K.stone_blocks("floor", (0.42, 0.38, 0.33), scale=0.9, rows=1.0)
teak, gilt = K.wood("teak", (0.20, 0.10, 0.05)), K.gold("gilt")
walls, bubri = K.plaster("wall", (0.78, 0.66, 0.48)), K.stripes("bubri", scale=1.4)
ceiling = K.wood("ceiling", (0.16, 0.08, 0.04), scale=1.5)
red = K.cloth("velvet", (0.42, 0.02, 0.03))

K.box((0, 14, -0.1), (16, 40, 0.2), floor, bevel=0, name="floor")
K.box((0, 14, 7.2), (16, 40, 0.4), ceiling, bevel=0, name="ceiling")
back = K.box((0, 33, 3.6), (16, 0.6, 7.2), bubri, bevel=0.02, name="backwall")           # tiger-stripe back wall
right = K.box((7.5, 14, 3.6), (0.6, 40, 7.2), walls, bevel=0, name="rightwall")
left = K.box((-7.5, 14, 3.6), (0.6, 40, 7.2), walls, bevel=0, name="leftwall")
for y in (4, 11, 18, 25):
    c = K.arch_cutter(0, 0, 0, 2.2, 4.6, 2.0, pointed=True)
    c.rotation_euler = (0, 0, math.pi / 2); c.location = (-7.5, y, 1.2)
    K.cut(left, c)
    K.box((-7.2, y, 3.7), (0.5, 0.15, 4.0), teak, bevel=0.01)      # window mullion
# two rows of carved teak pillars with gilded bands and bracket capitals
for y in range(2, 30, 4):
    for x in (-4.0, 4.0):
        K.cyl((x, y, 0.25), 0.55, 0.5, teak, 8, 0.03)              # base
        K.cyl((x, y, 3.3), 0.32, 5.6, teak, 16, 0.02)              # shaft
        for z in (1.2, 2.6, 4.6):
            K.cyl((x, y, z), 0.35, 0.12, gilt, 16, 0.01)            # gilded rings
        K.box((x, y, 6.55), (1.6, 0.6, 0.4), teak, bevel=0.06)     # bracket capital
        K.box((x, y, 6.9), (0.8, 0.8, 0.3), gilt, bevel=0.04)
    K.box((0, y, 6.9), (8.0, 0.35, 0.35), teak, bevel=0.03)        # cross beam
# throne platform at the far end: octagonal, gilded, with a canopy
K.cyl((0, 29, 0.3), 2.6, 0.6, floor, 8, 0.05)
K.cyl((0, 29, 0.8), 2.1, 0.4, gilt, 8, 0.03)
K.cyl((0, 29, 1.45), 1.6, 0.9, gilt, 8, 0.05)
K.box((0, 29.3, 1.95), (2.2, 1.6, 0.25), red, bevel=0.08)          # cushion
K.box((0, 30.1, 2.6), (2.2, 0.25, 1.4), gilt, bevel=0.05)         # back rest
for x in (-1.5, 1.5):
    K.cyl((x, 28.2, 3.4), 0.08, 3.2, gilt, 12, 0.0)
    K.cyl((x, 30.2, 3.4), 0.08, 3.2, gilt, 12, 0.0)
K.cyl((0, 29.2, 5.3), 2.2, 0.8, gilt, 12, 0.02, r_top=0.25)        # canopy (chhatri)
K.sphere((0, 29.2, 5.85), 0.22, gilt)
K.box((0, 24, 0.02), (3.0, 9.0, 0.04), red, bevel=0.0, name="carpet")
# warm fill from lamps near the throne
fill = K.glow("lamp", (1.0, 0.6, 0.3), 25)
for x in (-3.2, 3.2):
    K.cyl((x, 27, 1.0), 0.15, 2.0, gilt, 12, 0)
    K.sphere((x, 27, 2.15), 0.14, fill)

import bpy
L = bpy.data.lights.new("throne_light", "AREA"); L.energy = 900; L.size = 3.0; L.color = (1.0, 0.72, 0.45)
lo = bpy.data.objects.new("throne_light", L); bpy.context.collection.objects.link(lo); lo.location = (0, 25, 6.6)
lo.rotation_euler = (math.radians(35), 0, 0)
K.camera(loc=(0.9, 12.5, 1.6), target=(0, 29, 2.3), lens=32, dof_dist=16, fstop=6)
K.render(out, w, h, s, exposure=-0.4)

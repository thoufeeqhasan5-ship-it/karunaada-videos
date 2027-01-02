"""Topic 62, shot 3 - Srirangapatna fort, May 1799: granite ramparts above the Kaveri at dusk, smoke of the siege."""
import os, sys, math
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "lib"))
import kk3d as K

out, w, h, s = K.args()
K.new_scene()
K.sky(sun_elev=7, sun_rot=320, strength=0.35, sun_strength=4.5, sun_color=(1.0, 0.66, 0.42), dust=3.0)

granite = K.stone_blocks("granite", (0.30, 0.285, 0.27), scale=0.6)
earth, grass = K.ground("earth", (0.30, 0.22, 0.14)), K.grass("grass", (0.14, 0.20, 0.06))
K.plane((0, 10, -0.15), (400, 60), K.water("kaveri", (0.04, 0.07, 0.06), rough=0.06, wave_scale=0.8), "river")
K.box((0, 38, -0.6), (400, 16, 1.6), earth, bevel=0.3, name="bank")
K.box((0, 40, 0.3), (400, 8, 0.4), grass, bevel=0.2, name="grassbank")

# rampart wall with sloping base (glacis) and a second inner wall behind it
K.jitter(K.box((0, 48, 6.5), (220, 8, 13), granite, bevel=0.15, name="rampart"), 0.08)
K.box((0, 43.5, 1.2), (220, 4, 2.4), granite, bevel=0.3, rot=(0.35, 0, 0), name="glacis")
K.merlons(-110, 110, 45.2, 13.0, 1.6, granite, w=1.6, gap=1.1, h=1.6)
K.box((0, 70, 9), (220, 6, 18), granite, bevel=0.15, name="inner")
K.merlons(-110, 110, 67.5, 18.0, 1.4, granite, w=1.6, gap=1.2, h=1.5)
for x in (-46, -8, 34):                                          # round bastions
    K.jitter(K.cyl((x, 46, 8), 7.5, 16, granite, 48, 0.2, name="bastion"), 0.1)
    for i in range(14):                                          # merlons round the bastion top
        a = i / 14 * math.tau
        if math.sin(a) > 0.2:
            continue
        K.box((x + math.cos(a) * 7.0, 46 + math.sin(a) * 7.0, 16.8), (1.4, 1.2, 1.6), granite, bevel=0.05, rot=(0, 0, a))
# gateway with a pointed arch
gate = K.box((14, 44.5, 7), (10, 2, 14), granite, bevel=0.1, name="gatehouse")
K.cut(gate, K.arch_cutter(14, 44.5, 0, 4.2, 7.5, 4, pointed=True))
K.box((14, 45.6, 3.0), (4.2, 0.4, 6.0), K.wood("gatewood", (0.16, 0.09, 0.05)), bevel=0.02)

# siege: smoke columns lit from below by fires behind the walls
sm = K.smoke_mat("smoke", (0.06, 0.055, 0.05), density=1.2, scale=3.5, fire=(1.0, 0.38, 0.10))
for i, (x, y, hgt) in enumerate(((-30, 85, 60), (20, 95, 75), (58, 80, 45))):
    K.smoke_column(x, y, 14, hgt, r0=4, r1=16, drift=(22, 6), mat=sm, puffs=11, seed=i)
fire = K.glow("fire", (1.0, 0.42, 0.10), 40)
for x in (-30, -24, 18, 24, 58):
    K.sphere((x, 74, 17.5), 1.4, fire, scale=(2.0, 1.0, 0.7))

# a few palms on the bank for scale
trunk, leaf = K.wood("palmtrunk", (0.22, 0.17, 0.12)), K.foliage("palm", (0.06, 0.13, 0.03))
for i, x in enumerate((-60, -20, 48, 66)):
    K.palm((x, 39, 0.4), height=11 + i, lean=0.15, seed=i, mat_trunk=trunk, mat_leaf=leaf)

K.camera(loc=(6, -6, 2.2), target=(8, 46, 11.5), lens=32)
K.render(out, w, h, s, exposure=-0.8)

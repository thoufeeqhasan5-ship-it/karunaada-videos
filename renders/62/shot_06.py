"""Topic 62, shot 6 - Daria Daulat Bagh, Srirangapatna: Tipu's teak summer palace on a raised plinth,
arcade of slender pillars with cusped arches, painted walls, formal garden and water channel, golden hour."""
import os, sys, math
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "lib"))
import kk3d as K

out, w, h, s = K.args()
K.new_scene()
K.sky(sun_elev=12, sun_rot=300, strength=0.35, sun_strength=5.0, sun_color=(1.0, 0.75, 0.50), dust=1.5)

plinth, lime = K.plaster("plinth", (0.80, 0.74, 0.62)), K.plaster("lime", (0.88, 0.84, 0.74))
teak, gilt = K.wood("teak", (0.30, 0.15, 0.07)), K.gold("gilt", (0.95, 0.68, 0.28), 0.3)
mur, lawn = K.mural("mural"), K.grass("lawn", (0.12, 0.22, 0.05))
path, leaf, trunk = K.ground("path", (0.30, 0.22, 0.15)), K.foliage("leaf", (0.06, 0.15, 0.04)), K.wood("bark", (0.18, 0.13, 0.09))

K.plane((0, 60, 0), (300, 300), lawn, "lawn")
# straight water channel and paths leading to the palace
K.box((0, 30, -0.05), (3.0, 44, 0.3), K.water("channel", (0.04, 0.08, 0.07), 0.02), bevel=0, name="channel")
for x in (-2.2, 2.2):
    K.box((x, 30, 0.05), (1.4, 44, 0.12), path, bevel=0.02)
for x in (-5.5, 5.5):
    K.box((x, 30, 0.04), (2.2, 44, 0.08), path, bevel=0.02)

# palace: plinth, inner painted walls, verandah of pillars with cusped arches, flat roof with parapet
PY = 58
K.box((0, PY, 0.9), (34, 18, 1.8), plinth, bevel=0.05, name="plinth")
for st in range(4):                                             # steps
    K.box((0, PY - 9.25 - st * 0.5, 0.9 - st * 0.45), (8, 0.5, 1.8 - st * 0.9), plinth, bevel=0.03)
K.box((0, PY + 1.5, 5.2), (28, 10, 6.8), mur, bevel=0.02, name="core")          # painted core walls
fascia = K.box((0, PY - 7.5, 7.6), (32, 0.5, 2.0), teak, bevel=0.02, name="fascia")
xs = [-15 + i * 2.5 for i in range(13)]
for x in xs:                                                    # slender teak pillars
    K.cyl((x, PY - 7.5, 4.0), 0.22, 4.4, teak, 12, 0.01)
    K.box((x, PY - 7.5, 1.95), (0.6, 0.6, 0.3), teak, bevel=0.03)
    K.box((x, PY - 7.5, 6.35), (0.55, 0.55, 0.3), gilt, bevel=0.03)
for a, b in zip(xs, xs[1:]):                                    # cusped arches: cut lobes out of a carved fascia band
    arch = K.box(((a + b) / 2, PY - 7.5, 6.0), (2.5, 0.35, 1.3), teak, bevel=0.01)
    c = K.arch_cutter((a + b) / 2, PY - 7.5, 4.5, 2.0, 2.2, 1.0, pointed=True)
    K.cut(arch, c)
K.box((0, PY - 2.5, 8.8), (34, 17, 0.5), lime, bevel=0.05, name="roof")
K.merlons(-16.8, 16.8, PY - 10.6, 9.05, 0.4, lime, w=0.5, gap=0.5, h=0.6, rounded=False)
for x in (-15.5, 15.5):                                         # small domed corner kiosks (chhatris)
    for y in (PY - 9.5, PY + 4.5):
        for dx, dy in ((-0.6, -0.6), (0.6, -0.6), (-0.6, 0.6), (0.6, 0.6)):
            K.cyl((x + dx, y + dy, 10.0), 0.09, 1.8, lime, 8, 0)
        K.box((x, y, 11.0), (1.7, 1.7, 0.2), lime, bevel=0.02)
        K.dome((x, y, 11.1), 0.8, lime, h_scale=1.25)
        K.sphere((x, y, 12.2), 0.12, gilt)

# garden trees: cypress rows and a few big trees behind
for i, y in enumerate(range(12, 48, 6)):
    for x in (-9, 9):
        K.cypress((x, y, 0), h=7 + (i % 2), r=0.9, mat_leaf=leaf)
for i, (x, y) in enumerate(((-13, 76), (-5, 86), (6, 82), (14, 74), (-20, 70), (21, 71))):
    K.tree((x, y, 0), r=5.5, h=15, mat_trunk=trunk, mat_leaf=leaf, seed=i)
for i, x in enumerate((-19, -11, 10, 18)):
    K.palm((x, 68 + i * 3, 0), height=16, lean=0.08, seed=i + 5, mat_trunk=trunk, mat_leaf=leaf)

K.camera(loc=(0.0, 16.0, 1.3), target=(0, PY, 6.0), lens=35)
K.render(out, w, h, s, exposure=-0.3)

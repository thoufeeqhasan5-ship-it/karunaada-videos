"""Karunaada Kaigannadi 3D toolkit for Blender (bpy 5.x).

Each scene script builds one still picture of a historical place with:
  physically based sky + sun, weathered stone/plaster/wood/gold materials, atmospheric haze,
  a 35-50 mm "film" camera, Cycles path tracing + denoising, AgX colour.
Run:  python renders/62/shot_03.py  OUT.jpg  [WIDTH HEIGHT SAMPLES]
If real CC0 textures from Poly Haven were downloaded into $KK_TEXTURES (the GitHub workflow does this),
stone and plaster use them; otherwise good procedural materials are used.
"""
import bpy, bmesh, math, os, sys, random
from mathutils import Vector

RNG = random.Random(7)


# ----------------------------------------------------------------------------------------- setup
def args():
    a = sys.argv[1:]
    if "--" in a:
        a = a[a.index("--") + 1:]
    out = a[0] if a else "/tmp/kk_out.jpg"
    w = int(a[1]) if len(a) > 1 else 1216
    h = int(a[2]) if len(a) > 2 else 2160
    s = int(a[3]) if len(a) > 3 else 160
    return out, w, h, s


def new_scene():
    bpy.ops.wm.read_factory_settings()
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o, do_unlink=True)
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    sc.cycles.device = "CPU"
    sc.view_settings.view_transform = "AgX"
    try:
        sc.view_settings.look = "AgX - Medium High Contrast"
    except Exception:
        pass
    return sc


def render(out, w, h, samples, exposure=0.0):
    sc = bpy.context.scene
    sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = w, h, 100
    sc.cycles.samples = samples
    sc.cycles.use_adaptive_sampling = True
    sc.cycles.adaptive_threshold = 0.02
    sc.cycles.max_bounces = 6
    sc.cycles.volume_bounces = 1
    sc.cycles.volume_step_rate = 4.0          # coarser volume steps: smoke/haze 3-4x faster, still smooth
    sc.cycles.volume_max_steps = 256
    sc.cycles.use_denoising = True
    try:
        sc.cycles.denoiser = "OPENIMAGEDENOISE"
    except Exception:
        pass
    sc.cycles.film_exposure = 1.0
    sc.view_settings.exposure = exposure
    sc.render.image_settings.file_format = "JPEG"
    sc.render.image_settings.quality = 93
    sc.render.filepath = out
    bpy.ops.render.render(write_still=True)
    print(f"[kk3d] saved {out} {w}x{h} @ {samples} samples")


# ----------------------------------------------------------------------------------------- sky, sun, haze
def sky(sun_elev=8.0, sun_rot=200.0, strength=1.0, sun_strength=4.0, sun_color=(1.0, 0.86, 0.68), air=1.0, dust=1.0):
    """Physically based sky (multiple scattering) and a matching sun lamp for crisp shadows."""
    w = bpy.data.worlds.new("sky"); bpy.context.scene.world = w
    w.use_nodes = True
    nt = w.node_tree; nt.nodes.clear()
    sk = nt.nodes.new("ShaderNodeTexSky")
    for t in ("MULTIPLE_SCATTERING", "NISHITA", "HOSEK_WILKIE"):
        try:
            sk.sky_type = t; break
        except Exception:
            continue
    for prop, val in (("sun_elevation", math.radians(sun_elev)), ("sun_rotation", math.radians(sun_rot)),
                      ("air_density", air), ("dust_density", dust), ("altitude", 30.0)):
        if hasattr(sk, prop):
            try: setattr(sk, prop, val)
            except Exception: pass
    bg = nt.nodes.new("ShaderNodeBackground"); bg.inputs["Strength"].default_value = strength
    out = nt.nodes.new("ShaderNodeOutputWorld")
    nt.links.new(sk.outputs[0], bg.inputs[0]); nt.links.new(bg.outputs[0], out.inputs[0])
    d = bpy.data.lights.new("sun", "SUN"); d.energy = sun_strength; d.color = sun_color
    d.angle = math.radians(0.8)
    o = bpy.data.objects.new("sun", d); bpy.context.collection.objects.link(o)
    # sun lamp points along -Z of its rotation: aim it from the sky direction
    el, az = math.radians(sun_elev), math.radians(sun_rot)
    direction = Vector((math.sin(az) * math.cos(el), -math.cos(az) * math.cos(el), math.sin(el)))
    o.rotation_euler = (-direction).to_track_quat("-Z", "Y").to_euler()
    return o


def haze(size=(400, 400, 80), center=(0, 120, 20), density=0.0025, color=(0.95, 0.85, 0.75), anisotropy=0.3):
    """Atmospheric depth: far things fade into warm air, light beams become visible."""
    bpy.ops.mesh.primitive_cube_add(location=center)
    o = bpy.context.object; o.name = "haze"; o.scale = (size[0] / 2, size[1] / 2, size[2] / 2)
    m = bpy.data.materials.new("haze"); m.use_nodes = True
    nt = m.node_tree; nt.nodes.clear()
    v = nt.nodes.new("ShaderNodeVolumePrincipled")
    v.inputs["Density"].default_value = density
    v.inputs["Color"].default_value = (*color, 1)
    v.inputs["Anisotropy"].default_value = anisotropy
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    nt.links.new(v.outputs[0], out.inputs["Volume"])
    o.data.materials.append(m)
    o.visible_shadow = False
    return o


def camera(loc, target, lens=35.0, dof_dist=None, fstop=5.6, shift_y=0.0):
    c = bpy.data.cameras.new("cam"); c.lens = lens; c.sensor_width = 36
    c.shift_y = shift_y
    o = bpy.data.objects.new("cam", c); bpy.context.collection.objects.link(o)
    o.location = loc
    o.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    if dof_dist:
        c.dof.use_dof = True; c.dof.focus_distance = dof_dist; c.dof.aperture_fstop = fstop
    bpy.context.scene.camera = o
    return o


# ----------------------------------------------------------------------------------------- materials
def _mat(name):
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree
    bsdf = nt.nodes.get("Principled BSDF")
    return m, nt, bsdf


def _coords(nt, scale):
    tc = nt.nodes.new("ShaderNodeTexCoord")
    mp = nt.nodes.new("ShaderNodeMapping"); mp.inputs["Scale"].default_value = (scale, scale, scale)
    nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])
    return mp.outputs[0]


def _image_set(folder_name):
    """Poly Haven texture set downloaded by the workflow: <KK_TEXTURES>/<name>/{diff,rough,nor}.jpg"""
    root = os.environ.get("KK_TEXTURES", "")
    d = os.path.join(root, folder_name) if root else ""
    if d and os.path.exists(os.path.join(d, "diff.jpg")):
        return d
    return None


def _apply_image_set(nt, bsdf, d, scale, tint=None):
    vec = _coords(nt, scale)
    def img(fn, color=True):
        n = nt.nodes.new("ShaderNodeTexImage"); n.image = bpy.data.images.load(os.path.join(d, fn))
        n.projection = "BOX"; n.projection_blend = 0.3
        if not color: n.image.colorspace_settings.name = "Non-Color"
        nt.links.new(vec, n.inputs["Vector"]); return n
    dif = img("diff.jpg")
    col = dif.outputs["Color"]
    if tint:
        mix = nt.nodes.new("ShaderNodeMix"); mix.data_type = "RGBA"; mix.blend_type = "MULTIPLY"
        mix.inputs["Factor"].default_value = 0.6; mix.inputs[7].default_value = (*tint, 1)
        nt.links.new(col, mix.inputs[6]); col = mix.outputs[2]
    nt.links.new(col, bsdf.inputs["Base Color"])
    if os.path.exists(os.path.join(d, "rough.jpg")):
        nt.links.new(img("rough.jpg", False).outputs["Color"], bsdf.inputs["Roughness"])
    if os.path.exists(os.path.join(d, "nor.jpg")):
        nm = nt.nodes.new("ShaderNodeNormalMap")
        nt.links.new(img("nor.jpg", False).outputs["Color"], nm.inputs["Color"])
        nt.links.new(nm.outputs[0], bsdf.inputs["Normal"])


def stone_blocks(name="stone", color=(0.42, 0.36, 0.30), scale=0.5, rows=0.55, texset=None):
    """Cut-granite masonry with mortar lines, colour variation and weathering."""
    m, nt, b = _mat(name)
    d = _image_set(texset) if texset else None
    if d:
        _apply_image_set(nt, b, d, scale * 0.6, tint=color); return m
    vec = _coords(nt, scale)
    # brick texture is 2D: map walls by (x + y, z) so courses run horizontally on any wall
    sep = nt.nodes.new("ShaderNodeSeparateXYZ"); nt.links.new(vec, sep.inputs[0])
    uv = nt.nodes.new("ShaderNodeMath"); uv.operation = "ADD"
    nt.links.new(sep.outputs["X"], uv.inputs[0]); nt.links.new(sep.outputs["Y"], uv.inputs[1])
    cmb = nt.nodes.new("ShaderNodeCombineXYZ")
    nt.links.new(uv.outputs[0], cmb.inputs["X"]); nt.links.new(sep.outputs["Z"], cmb.inputs["Y"])
    wall_vec = cmb.outputs[0]
    br = nt.nodes.new("ShaderNodeTexBrick")
    br.inputs["Color1"].default_value = (*color, 1)
    br.inputs["Color2"].default_value = (color[0] * 0.78, color[1] * 0.76, color[2] * 0.74, 1)
    br.inputs["Mortar"].default_value = (0.55, 0.50, 0.44, 1)
    br.inputs["Scale"].default_value = 2.0; br.inputs["Mortar Size"].default_value = 0.018
    br.inputs["Brick Width"].default_value = 0.9; br.inputs["Row Height"].default_value = rows
    br.offset = 0.5; br.squash = 1.0
    nz = nt.nodes.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 18; nz.inputs["Detail"].default_value = 8
    nt.links.new(wall_vec, br.inputs["Vector"]); nt.links.new(vec, nz.inputs["Vector"])
    mix = nt.nodes.new("ShaderNodeMix"); mix.data_type = "RGBA"; mix.blend_type = "OVERLAY"
    mix.inputs["Factor"].default_value = 0.45
    nt.links.new(br.outputs["Color"], mix.inputs[6]); nt.links.new(nz.outputs["Color"], mix.inputs[7])
    # dark weathering streaks
    dirt = nt.nodes.new("ShaderNodeTexNoise"); dirt.inputs["Scale"].default_value = 1.2; dirt.inputs["Detail"].default_value = 6
    nt.links.new(vec, dirt.inputs["Vector"])
    ramp = nt.nodes.new("ShaderNodeValToRGB"); ramp.color_ramp.elements[0].position = 0.45; ramp.color_ramp.elements[1].position = 0.75
    ramp.color_ramp.elements[0].color = (0.55, 0.52, 0.48, 1); ramp.color_ramp.elements[1].color = (1, 1, 1, 1)
    nt.links.new(dirt.outputs["Fac"], ramp.inputs[0])
    mul = nt.nodes.new("ShaderNodeMix"); mul.data_type = "RGBA"; mul.blend_type = "MULTIPLY"; mul.inputs["Factor"].default_value = 1
    nt.links.new(mix.outputs[2], mul.inputs[6]); nt.links.new(ramp.outputs[0], mul.inputs[7])
    nt.links.new(mul.outputs[2], b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = 0.88
    bump = nt.nodes.new("ShaderNodeBump"); bump.inputs["Strength"].default_value = 0.6; bump.inputs["Distance"].default_value = 0.05
    add = nt.nodes.new("ShaderNodeMath"); add.operation = "ADD"
    nt.links.new(br.outputs["Fac"], add.inputs[0])
    sm = nt.nodes.new("ShaderNodeMath"); sm.operation = "MULTIPLY"; sm.inputs[1].default_value = 0.25
    nt.links.new(nz.outputs["Fac"], sm.inputs[0]); nt.links.new(sm.outputs[0], add.inputs[1])
    inv = nt.nodes.new("ShaderNodeMath"); inv.operation = "SUBTRACT"; inv.inputs[0].default_value = 1.0
    nt.links.new(add.outputs[0], inv.inputs[1]); nt.links.new(inv.outputs[0], bump.inputs["Height"])
    nt.links.new(bump.outputs[0], b.inputs["Normal"])
    return m


def plaster(name="plaster", color=(0.86, 0.80, 0.68), scale=1.0, rough=0.9, texset=None):
    m, nt, b = _mat(name)
    d = _image_set(texset) if texset else None
    if d:
        _apply_image_set(nt, b, d, scale * 0.5, tint=color); return m
    vec = _coords(nt, scale)
    nz = nt.nodes.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 4; nz.inputs["Detail"].default_value = 10
    nt.links.new(vec, nz.inputs["Vector"])
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].color = (color[0] * 0.82, color[1] * 0.80, color[2] * 0.76, 1)
    ramp.color_ramp.elements[1].color = (*color, 1)
    nt.links.new(nz.outputs["Fac"], ramp.inputs[0]); nt.links.new(ramp.outputs[0], b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = rough
    bump = nt.nodes.new("ShaderNodeBump"); bump.inputs["Strength"].default_value = 0.15
    fine = nt.nodes.new("ShaderNodeTexNoise"); fine.inputs["Scale"].default_value = 60
    nt.links.new(vec, fine.inputs["Vector"]); nt.links.new(fine.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs[0], b.inputs["Normal"])
    return m


def wood(name="teak", color=(0.23, 0.12, 0.06), scale=3.0):
    m, nt, b = _mat(name)
    vec = _coords(nt, scale)
    wv = nt.nodes.new("ShaderNodeTexWave"); wv.wave_type = "RINGS"; wv.inputs["Scale"].default_value = 2.0
    wv.inputs["Distortion"].default_value = 6; wv.inputs["Detail"].default_value = 4
    nt.links.new(vec, wv.inputs["Vector"])
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].color = (color[0] * 0.6, color[1] * 0.6, color[2] * 0.6, 1)
    ramp.color_ramp.elements[1].color = (*color, 1)
    nt.links.new(wv.outputs["Fac"], ramp.inputs[0]); nt.links.new(ramp.outputs[0], b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = 0.45
    return m


def gold(name="gold", color=(1.0, 0.72, 0.30), rough=0.22):
    m, nt, b = _mat(name)
    b.inputs["Base Color"].default_value = (*color, 1); b.inputs["Metallic"].default_value = 1.0
    nz = nt.nodes.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 40
    rr = nt.nodes.new("ShaderNodeMapRange"); rr.inputs["To Min"].default_value = rough * 0.6; rr.inputs["To Max"].default_value = rough * 1.6
    nt.links.new(nz.outputs["Fac"], rr.inputs["Value"]); nt.links.new(rr.outputs[0], b.inputs["Roughness"])
    return m


def cloth(name="cloth", color=(0.55, 0.05, 0.05), sheen=0.6):
    m, nt, b = _mat(name)
    b.inputs["Base Color"].default_value = (*color, 1); b.inputs["Roughness"].default_value = 0.8
    for key in ("Sheen Weight", "Sheen"):
        if key in b.inputs:
            b.inputs[key].default_value = sheen; break
    return m


def ground(name="earth", color=(0.33, 0.25, 0.17), scale=0.3):
    m, nt, b = _mat(name)
    vec = _coords(nt, scale)
    nz = nt.nodes.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 6; nz.inputs["Detail"].default_value = 12
    vo = nt.nodes.new("ShaderNodeTexVoronoi"); vo.inputs["Scale"].default_value = 40
    nt.links.new(vec, nz.inputs["Vector"]); nt.links.new(vec, vo.inputs["Vector"])
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].color = (color[0] * 0.7, color[1] * 0.7, color[2] * 0.7, 1)
    ramp.color_ramp.elements[1].color = (color[0] * 1.15, color[1] * 1.1, color[2] * 1.05, 1)
    nt.links.new(nz.outputs["Fac"], ramp.inputs[0]); nt.links.new(ramp.outputs[0], b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = 0.95
    bump = nt.nodes.new("ShaderNodeBump"); bump.inputs["Strength"].default_value = 0.5
    nt.links.new(vo.outputs["Distance"], bump.inputs["Height"]); nt.links.new(bump.outputs[0], b.inputs["Normal"])
    return m


def grass(name="grass", color=(0.13, 0.24, 0.06)):
    m = ground(name, color, 0.6)
    return m


def water(name="water", color=(0.05, 0.09, 0.08), rough=0.04, wave_scale=1.5):
    m, nt, b = _mat(name)
    b.inputs["Base Color"].default_value = (*color, 1); b.inputs["Roughness"].default_value = rough
    for key in ("Specular IOR Level", "Specular"):
        if key in b.inputs:
            b.inputs[key].default_value = 0.6; break
    nz = nt.nodes.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = wave_scale; nz.inputs["Detail"].default_value = 6
    bump = nt.nodes.new("ShaderNodeBump"); bump.inputs["Strength"].default_value = 0.12
    nt.links.new(nz.outputs["Fac"], bump.inputs["Height"]); nt.links.new(bump.outputs[0], b.inputs["Normal"])
    return m


def glow(name="fire", color=(1.0, 0.45, 0.12), strength=30.0):
    m, nt, b = _mat(name)
    nt.nodes.clear()
    e = nt.nodes.new("ShaderNodeEmission"); e.inputs["Color"].default_value = (*color, 1); e.inputs["Strength"].default_value = strength
    out = nt.nodes.new("ShaderNodeOutputMaterial"); nt.links.new(e.outputs[0], out.inputs["Surface"])
    return m


def smoke_mat(name="smoke", color=(0.18, 0.16, 0.15), density=0.6, scale=1.8, fire=None):
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; nt.nodes.clear()
    tc = nt.nodes.new("ShaderNodeTexCoord")
    nz = nt.nodes.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = scale; nz.inputs["Detail"].default_value = 8
    nz.inputs["Roughness"].default_value = 0.6
    nt.links.new(tc.outputs["Generated"], nz.inputs["Vector"])
    # fade out towards the edges of the box (spherical falloff) so no hard box edges show
    gr = nt.nodes.new("ShaderNodeTexGradient"); gr.gradient_type = "SPHERICAL"
    mp = nt.nodes.new("ShaderNodeMapping"); mp.inputs["Location"].default_value = (-1, -1, -1); mp.inputs["Scale"].default_value = (2, 2, 2)
    nt.links.new(tc.outputs["Generated"], mp.inputs["Vector"]); nt.links.new(mp.outputs[0], gr.inputs["Vector"])
    mul = nt.nodes.new("ShaderNodeMath"); mul.operation = "MULTIPLY"
    nt.links.new(nz.outputs["Fac"], mul.inputs[0]); nt.links.new(gr.outputs["Fac"], mul.inputs[1])
    cr = nt.nodes.new("ShaderNodeMapRange"); cr.inputs["From Min"].default_value = 0.22; cr.inputs["From Max"].default_value = 0.55
    cr.inputs["To Max"].default_value = density
    nt.links.new(mul.outputs[0], cr.inputs["Value"])
    v = nt.nodes.new("ShaderNodeVolumePrincipled"); v.inputs["Color"].default_value = (*color, 1)
    nt.links.new(cr.outputs[0], v.inputs["Density"])
    if fire:
        v.inputs["Emission Color"].default_value = (*fire, 1)
        em = nt.nodes.new("ShaderNodeMath"); em.operation = "MULTIPLY"; em.inputs[1].default_value = 0.8
        inv = nt.nodes.new("ShaderNodeMath"); inv.operation = "SUBTRACT"; inv.inputs[0].default_value = 1.0
        sep = nt.nodes.new("ShaderNodeSeparateXYZ"); nt.links.new(tc.outputs["Generated"], sep.inputs[0])
        nt.links.new(sep.outputs["Z"], inv.inputs[1])                  # brighter at the bottom of the column
        pw = nt.nodes.new("ShaderNodeMath"); pw.operation = "POWER"; pw.inputs[1].default_value = 8
        nt.links.new(inv.outputs[0], pw.inputs[0]); nt.links.new(pw.outputs[0], em.inputs[0])
        nt.links.new(em.outputs[0], v.inputs["Emission Strength"])
    out = nt.nodes.new("ShaderNodeOutputMaterial"); nt.links.new(v.outputs[0], out.inputs["Volume"])
    return m


def stripes(name="bubri", base=(0.78, 0.42, 0.08), dark=(0.04, 0.03, 0.02), scale=2.0):
    """Tipu's tiger-stripe ('bubri') motif painted on plaster."""
    m, nt, b = _mat(name)
    vec = _coords(nt, scale)
    wv = nt.nodes.new("ShaderNodeTexWave"); wv.wave_type = "BANDS"; wv.bands_direction = "X"
    wv.inputs["Scale"].default_value = 1.5; wv.inputs["Distortion"].default_value = 9; wv.inputs["Detail"].default_value = 3
    nt.links.new(vec, wv.inputs["Vector"])
    ramp = nt.nodes.new("ShaderNodeValToRGB"); ramp.color_ramp.interpolation = "CONSTANT"
    ramp.color_ramp.elements[0].position = 0.0; ramp.color_ramp.elements[0].color = (*base, 1)
    ramp.color_ramp.elements[1].position = 0.78; ramp.color_ramp.elements[1].color = (*dark, 1)
    nt.links.new(wv.outputs["Fac"], ramp.inputs[0]); nt.links.new(ramp.outputs[0], b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = 0.7
    return m


def mural(name="mural", colors=((0.55, 0.08, 0.05), (0.08, 0.28, 0.12), (0.85, 0.62, 0.20), (0.12, 0.10, 0.30)), scale=4.0):
    """Rich painted mural panels (reds, greens, gold) like Daria Daulat Bagh's walls."""
    m, nt, b = _mat(name)
    vec = _coords(nt, scale)
    vo = nt.nodes.new("ShaderNodeTexVoronoi"); vo.inputs["Scale"].default_value = 3
    nt.links.new(vec, vo.inputs["Vector"])
    ramp = nt.nodes.new("ShaderNodeValToRGB"); ramp.color_ramp.interpolation = "CONSTANT"
    el = ramp.color_ramp.elements
    el[0].color = (*colors[0], 1); el[1].position = 0.25; el[1].color = (*colors[1], 1)
    e2 = el.new(0.5); e2.color = (*colors[2], 1); e3 = el.new(0.75); e3.color = (*colors[3], 1)
    nt.links.new(vo.outputs["Color"], ramp.inputs[0])
    nz = nt.nodes.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 30
    nt.links.new(vec, nz.inputs["Vector"])
    mix = nt.nodes.new("ShaderNodeMix"); mix.data_type = "RGBA"; mix.blend_type = "OVERLAY"; mix.inputs["Factor"].default_value = 0.35
    nt.links.new(ramp.outputs[0], mix.inputs[6]); nt.links.new(nz.outputs["Color"], mix.inputs[7])
    nt.links.new(mix.outputs[2], b.inputs["Base Color"]); b.inputs["Roughness"].default_value = 0.75
    return m


def foliage(name="leaves", color=(0.07, 0.17, 0.04)):
    m, nt, b = _mat(name)
    b.inputs["Base Color"].default_value = (*color, 1); b.inputs["Roughness"].default_value = 0.7
    for key in ("Subsurface Weight", "Subsurface"):
        if key in b.inputs:
            b.inputs[key].default_value = 0.15; break
    nz = nt.nodes.new("ShaderNodeTexVoronoi"); nz.inputs["Scale"].default_value = 25
    bump = nt.nodes.new("ShaderNodeBump"); bump.inputs["Strength"].default_value = 0.8
    nt.links.new(nz.outputs["Distance"], bump.inputs["Height"]); nt.links.new(bump.outputs[0], b.inputs["Normal"])
    return m


# ----------------------------------------------------------------------------------------- geometry
def _finish(o, mat, bevel=0.0):
    if mat:
        o.data.materials.append(mat)
    if bevel:
        bv = o.modifiers.new("bevel", "BEVEL"); bv.width = bevel; bv.segments = 2; bv.limit_method = "ANGLE"
    return o


def box(loc, size, mat=None, bevel=0.03, rot=(0, 0, 0), name="box"):
    bpy.ops.mesh.primitive_cube_add(location=loc, rotation=rot)
    o = bpy.context.object; o.name = name
    o.scale = (size[0] / 2, size[1] / 2, size[2] / 2)
    bpy.ops.object.transform_apply(scale=True)
    return _finish(o, mat, bevel)


def cyl(loc, r, h, mat=None, verts=32, bevel=0.02, rot=(0, 0, 0), name="cyl", r_top=None):
    if r_top is not None:
        bpy.ops.mesh.primitive_cone_add(vertices=verts, radius1=r, radius2=r_top, depth=h, location=loc, rotation=rot)
    else:
        bpy.ops.mesh.primitive_cylinder_add(vertices=verts, radius=r, depth=h, location=loc, rotation=rot)
    o = bpy.context.object; o.name = name
    if verts >= 16:
        bpy.ops.object.shade_smooth()
    return _finish(o, mat, bevel)


def sphere(loc, r, mat=None, scale=(1, 1, 1), name="sphere", subdiv=3):
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=subdiv, radius=r, location=loc)
    o = bpy.context.object; o.name = name; o.scale = scale
    bpy.ops.object.shade_smooth()
    return _finish(o, mat)


def dome(loc, r, mat=None, name="dome", h_scale=1.0):
    """Half dome (onion-ish when h_scale > 1) with a small finial."""
    bpy.ops.mesh.primitive_uv_sphere_add(segments=32, ring_count=16, radius=r, location=loc)
    o = bpy.context.object; o.name = name
    bm = bmesh.new(); bm.from_mesh(o.data)
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if v.co.z < -1e-4], context="VERTS")
    bm.to_mesh(o.data); bm.free()
    o.scale = (1, 1, h_scale); bpy.ops.object.shade_smooth()
    return _finish(o, mat)


def plane(loc, size, mat=None, name="plane", rot=(0, 0, 0)):
    bpy.ops.mesh.primitive_plane_add(size=1, location=loc, rotation=rot)
    o = bpy.context.object; o.name = name; o.scale = (size[0], size[1], 1)
    bpy.ops.object.transform_apply(scale=True)
    return _finish(o, mat)


def cut(target, cutter):
    """Boolean difference (for arches and windows), then hide the cutter."""
    md = target.modifiers.new("cut", "BOOLEAN"); md.operation = "DIFFERENCE"; md.object = cutter
    md.solver = "EXACT"
    cutter.hide_render = True; cutter.hide_viewport = True
    return target


def arch_cutter(x, y, z_base, width, height, depth, pointed=False):
    """A doorway/arch shape: box + round top (or pointed top), along the wall's Y thickness."""
    r = width / 2
    b = box((x, y, z_base + (height - r) / 2), (width, depth, height - r), None, bevel=0)
    if pointed:
        c1 = cyl((x - r * 0.3, y, z_base + height - r), r * 1.3, depth, None, 48, 0, rot=(math.pi / 2, 0, 0))
        c2 = cyl((x + r * 0.3, y, z_base + height - r), r * 1.3, depth, None, 48, 0, rot=(math.pi / 2, 0, 0))
        it = c1.modifiers.new("i", "BOOLEAN"); it.operation = "INTERSECT"; it.object = c2; it.solver = "EXACT"
        bpy.context.view_layer.objects.active = c1; bpy.ops.object.modifier_apply(modifier="i")
        bpy.data.objects.remove(c2, do_unlink=True)
        top = c1
    else:
        top = cyl((x, y, z_base + height - r), r, depth, None, 48, 0, rot=(math.pi / 2, 0, 0))
    j = b.modifiers.new("u", "BOOLEAN"); j.operation = "UNION"; j.object = top; j.solver = "EXACT"
    bpy.context.view_layer.objects.active = b; bpy.ops.object.modifier_apply(modifier="u")
    bpy.data.objects.remove(top, do_unlink=True)
    return b


def merlons(x0, x1, y, z, depth, mat, w=1.2, gap=0.9, h=1.4, rounded=True):
    """Crenellations along the top of a wall (rounded tops like Indian fort merlons)."""
    x = x0
    while x + w <= x1:
        box((x + w / 2, y, z + h / 2), (w, depth, h), mat, bevel=0.05)
        if rounded:
            cyl((x + w / 2, y, z + h), w / 2, depth, mat, 16, 0.02, rot=(math.pi / 2, 0, 0))
        x += w + gap


def jitter(o, amount=0.02, seed=1):
    """Tiny irregularity so nothing looks machine-perfect."""
    tx = o.modifiers.new("jitter", "DISPLACE")
    t = bpy.data.textures.new(f"jit{seed}", "CLOUDS"); t.noise_scale = 1.5
    tx.texture = t; tx.strength = amount
    return o


def palm(loc, height=9.0, lean=0.1, seed=0, mat_trunk=None, mat_leaf=None):
    r = random.Random(seed)
    trunk = cyl((loc[0], loc[1], loc[2] + height / 2), 0.22, height, mat_trunk, 12, 0.0,
                rot=(lean * r.uniform(-1, 1), lean * r.uniform(-1, 1), 0), r_top=0.16)
    top = Vector((loc[0] + trunk.rotation_euler[1] * height / 2, loc[1] - trunk.rotation_euler[0] * height / 2, loc[2] + height))
    for i in range(12):
        a = i / 12 * math.tau + r.uniform(-0.2, 0.2)
        L = r.uniform(3.0, 4.2)
        droop = r.uniform(0.35, 0.7)
        leaf = sphere((top.x + math.cos(a) * L / 2, top.y + math.sin(a) * L / 2, top.z - droop * 0.8), 1.0, mat_leaf,
                      scale=(L / 2, 0.28, 0.06), subdiv=2)
        leaf.rotation_euler = (0, droop, a)
    return trunk


def tree(loc, r=3.0, h=7.0, mat_trunk=None, mat_leaf=None, seed=0):
    cyl((loc[0], loc[1], loc[2] + h * 0.35), 0.3, h * 0.7, mat_trunk, 10, 0.0)
    rr = random.Random(seed)
    for i in range(5):
        sphere((loc[0] + rr.uniform(-r, r) * 0.5, loc[1] + rr.uniform(-r, r) * 0.5, loc[2] + h * 0.7 + rr.uniform(0, r)),
               r * rr.uniform(0.55, 0.85), mat_leaf, subdiv=3)


def cypress(loc, h=10.0, r=1.2, mat_leaf=None):
    cyl((loc[0], loc[1], loc[2] + h / 2), r, h, mat_leaf, 16, 0.0, r_top=0.15)


def smoke_column(x, y, z0, height, r0=3.0, r1=14.0, drift=(12.0, 4.0), mat=None, puffs=10, seed=0):
    """A rising smoke plume: overlapping puffs that grow and drift with the wind."""
    rr = random.Random(seed)
    for i in range(puffs):
        t = i / max(1, puffs - 1)
        r = r0 + (r1 - r0) * t ** 0.8
        cx = x + drift[0] * t ** 1.5 + rr.uniform(-1, 1) * r * 0.2
        cy = y + drift[1] * t + rr.uniform(-1, 1) * r * 0.2
        cz = z0 + height * t
        sphere((cx, cy, cz), r, mat, scale=(1.0, 1.0, 0.8), subdiv=2, name="smoke")

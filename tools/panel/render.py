"""Builds the panel from layout.json and renders it, seen straight on.

usage: blender -b --factory-startup -P render.py -- <folder with print.png and caps.png> <pixels per mm> <samples>"""
import json, math, sys
from pathlib import Path
import bpy
from mathutils import Vector

OUT, PPMM, SAMPLES = Path(sys.argv[-3]), float(sys.argv[-2]), int(sys.argv[-1])
L = json.loads((Path(__file__).parent / "layout.json").read_text())
X0, Y0, X1, Y1 = L["proof"]
KNOB_DEG = {"pot_a_l": 0.0, "pot_a_r": -60.0}
# what the caps look like in an evenly lit photo, sRGB
CAPS = {"cream": "f1dfbd", "red": "ae1119", "blue": "2f8796", "grey": "5d5955"}

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene


def rgb(h):
    c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple((v / 12.92 if v <= .04045 else ((v + .055) / 1.055) ** 2.4) for v in c) + (1.0,)


def material(name, colour=None, rough=.5, coat=0.0, image=None, grain=0.0, grain_size=8.0, tint=None, shine=.5):
    """image: laid over the whole proof area by position. grain: depth of the surface texture in mm."""
    m = bpy.data.materials.new(name); m.use_nodes = True
    n, k = m.node_tree.nodes, m.node_tree.links
    b = n["Principled BSDF"]
    b.inputs["Roughness"].default_value = rough
    b.inputs["Coat Weight"].default_value = coat
    b.inputs["Coat Roughness"].default_value = .18
    b.inputs["Specular IOR Level"].default_value = shine
    if colour: b.inputs["Base Color"].default_value = colour
    pos = n.new("ShaderNodeNewGeometry")
    if image:
        mp = n.new("ShaderNodeMapping"); mp.vector_type = "TEXTURE"
        mp.inputs["Location"].default_value = (X0, -Y1, 0); mp.inputs["Scale"].default_value = (X1 - X0, Y1 - Y0, 1)
        t = n.new("ShaderNodeTexImage"); t.image = bpy.data.images.load(str(OUT / image)); t.interpolation = "Cubic"; t.extension = "EXTEND"
        k.new(pos.outputs["Position"], mp.inputs["Vector"]); k.new(mp.outputs["Vector"], t.inputs["Vector"])
        src = t.outputs["Color"]
        if tint:
            x = n.new("ShaderNodeMix"); x.data_type = "RGBA"; x.blend_type = "MULTIPLY"; x.inputs["Factor"].default_value = 1
            k.new(src, x.inputs["A"]); x.inputs["B"].default_value = tint; src = x.outputs["Result"]
        k.new(src, b.inputs["Base Color"])
    if grain:
        z = n.new("ShaderNodeTexNoise"); z.inputs["Scale"].default_value = grain_size; z.inputs["Detail"].default_value = 3
        k.new(pos.outputs["Position"], z.inputs["Vector"])
        u = n.new("ShaderNodeBump"); u.inputs["Distance"].default_value = grain; u.inputs["Strength"].default_value = 1
        k.new(z.outputs["Fac"], u.inputs["Height"]); k.new(u.outputs["Normal"], b.inputs["Normal"])
    return m


def add(name, data, mat, loc=(0, 0, 0), rot=0.0):
    o = bpy.data.objects.new(name, data); data.materials.append(mat) if not data.materials else None
    o.location = loc; o.rotation_euler = (0, 0, rot); scene.collection.objects.link(o)
    return o


def outline(curve, pts):
    s = curve.splines.new("POLY"); s.points.add(len(pts) - 1); s.use_cyclic_u = True
    for p, q in zip(s.points, pts): p.co = (*q, 0, 1)


def round_rect(cx, cy, w, h, r, n=8):
    out = []
    for qx, qy, a0 in ((1, 1, 0), (-1, 1, 90), (-1, -1, 180), (1, -1, 270)):
        for i in range(n + 1):
            a = math.radians(a0 + 90 * i / n)
            out.append((cx + qx * (w / 2 - r) + r * math.cos(a), cy + qy * (h / 2 - r) + r * math.sin(a)))
    return out


def loft(name, rings, smooth=40):
    """A closed body through rings of equally many points, from the bottom up."""
    n = len(rings[0]); v = [p for r in rings for p in r]
    f = [(i * n + k, i * n + (k + 1) % n, (i + 1) * n + (k + 1) % n, (i + 1) * n + k) for i in range(len(rings) - 1) for k in range(n)]
    f.append(tuple(range((len(rings) - 1) * n, len(rings) * n)))
    m = bpy.data.meshes.new(name); m.from_pydata(v, [], f); m.validate()
    m.shade_smooth(); m.set_sharp_from_angle(angle=math.radians(smooth))
    return m


# --- mylar on its metal plate, with the cut-outs
plate = bpy.data.curves.new("plate", "CURVE"); plate.dimensions = "2D"; plate.fill_mode = "BOTH"
plate.extrude = .9; plate.bevel_depth = .05; plate.bevel_resolution = 2
outline(plate, [(X0 - 30, 1), (X1 + 30, 1), (X1 + 30, -L["mylar"]["h"] - 1), (X0 - 30, -L["mylar"]["h"] - 1)])
for b in L["buttons"]: outline(plate, round_rect(b["x"], -b["y"], L["cutout"], L["cutout"], .25, 4))
add("plate", plate, material("mylar", rough=.38, image="print.png", grain=.010, grain_size=3.5, shine=.28), (0, 0, -.95))
back = bpy.data.meshes.new("back"); back.from_pydata([(X0 - 30, 20, -5), (X1 + 30, 20, -5), (X1 + 30, -150, -5), (X0 - 30, -150, -5)], [], [(3, 2, 1, 0)])
add("back", back, material("back", (.004, .004, .004, 1), .8))

# --- painted steel lips above and below
steel = material("steel", rgb("c9c8bf"), .45, grain=.03, grain_size=1.6)
for y in (3.4 / 2 + .05, -L["mylar"]["h"] - 3.4 / 2 - .05):
    c = bpy.data.curves.new("lip", "CURVE"); c.dimensions = "2D"; c.fill_mode = "BOTH"; c.extrude = 2; c.bevel_depth = .7; c.bevel_resolution = 5
    outline(c, [(X0 - 30, y + 1.0), (X1 + 30, y + 1.0), (X1 + 30, y - 1.0), (X0 - 30, y - 1.0)])
    add("lip", c, steel, (0, 0, .6))


# --- key caps: slightly smaller towards the top, soft edges, a barely hollow top
def cap_mesh():
    w, r, h, e, rings = L["cap"], .95, 3.4, .42, []
    def ring(size, rad, z): rings.append([(x, y, z) for x, y in round_rect(0, 0, size, size, rad, 8)])
    ring(w, r, -4); ring(w - .12, r, h - e)
    for i in range(1, 7):
        a = math.radians(15 * i); ring(w - .12 - 2 * e * (1 - math.cos(a)), r - e * (1 - math.cos(a)), h - e + e * math.sin(a))
    ring(w - 1.8, .5, h - .05); ring(w - 3.4, .3, h - .09)
    return loft("cap", rings, 60)
mats = {c: material(c, rough=.44, image="caps.png", tint=rgb(h), grain=.022, grain_size=5) for c, h in CAPS.items()}
for b in L["buttons"]:
    add(b["id"], cap_mesh(), mats[b["colour"]], (b["x"], -b["y"], 0))


# --- pointer knob
def teardrop(r, tip, z, n=72, rt=.55):
    """A circle of radius r drawn out to a slightly blunt point at distance tip; the point is up (+y)."""
    d = tip - rt; a = math.acos((r - rt) / d); pts = []  # the tangents touch the circles at this angle from the axis
    for i in range(n + 1):
        t = math.pi / 2 + a + (2 * math.pi - 2 * a) * i / n; pts.append((r * math.cos(t), r * math.sin(t), z))
    for i in range(13):
        t = math.pi / 2 - a + 2 * a * i / 12; pts.append((rt * math.cos(t), d + rt * math.sin(t), z))
    return pts
BASE, TOP, H = (5.6, 7.6), (4.8, 6.35), 12.5
def knob_mesh():
    rings = [teardrop(*BASE, .25), teardrop(BASE[0], BASE[1], 1.0)]
    for i in range(1, 9):
        t = i / 8; rings.append(teardrop(BASE[0] + (TOP[0] - BASE[0]) * t, BASE[1] + (TOP[1] - BASE[1]) * t, 1 + (H - 1.35) * t))
    for i in range(1, 7):
        a = math.radians(15 * i); e = .35 * (1 - math.cos(a)); rings.append(teardrop(TOP[0] - e, TOP[1] - e, H - .35 + .35 * math.sin(a)))
    return loft("knob", rings, 35)
def line_mesh():
    """The white line: along the top, then down the pointed edge."""
    w = .33; path = [(-1.1, H + .03), (TOP[1] - .3, H + .03), (TOP[1] + .03, H - .05), (TOP[1] + .08, H - .4)]
    path += [(TOP[1] + .08 + (BASE[1] - TOP[1]) * t, H - .4 - (H - 1.2) * t) for t in (.5, 1)]
    v = [(s * w, y, z) for y, z in path for s in (-1, 1)]
    m = bpy.data.meshes.new("line"); m.from_pydata(v, [], [(2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2) for i in range(len(path) - 1)]); return m
black = material("knob", rgb("0c0c0e"), .34, grain=.006, grain_size=4)
# seen from straight above, the steep sides would mirror the light panel and look like glass
black.node_tree.nodes["Principled BSDF"].inputs["IOR"].default_value = 1.14
white = material("line", rgb("efeae0"), .5)
for k in L["knobs"]:
    a = math.radians(KNOB_DEG[k["id"]])
    add(k["id"], knob_mesh(), black, (k["x"], -k["y"], 0), -a); add(k["id"] + "_line", line_mesh(), white, (k["x"], -k["y"], 0), -a)


# --- one large soft light from the upper left, a weak one opposite, even surroundings
def area(loc, size, power, target):
    d = bpy.data.lights.new("area", "AREA"); d.shape = "DISK"; d.size = size; d.energy = power
    o = bpy.data.objects.new("area", d); o.location = loc; scene.collection.objects.link(o)
    o.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
cx, cy = (X0 + X1) / 2, -(Y0 + Y1) / 2
area((cx - 420, cy + 520, 620), 260, 5.9e6, (cx, cy, 0))
area((cx + 500, cy - 100, 700), 500, 7e5, (cx, cy, 0))
# its faint reflection keeps the black from looking flat
area((cx - 130, cy + 170, 420), 120, 1.1e5, (cx - 60, cy + 40, 0))
w = bpy.data.worlds.new("w"); scene.world = w; w.use_nodes = True
n, k = w.node_tree.nodes, w.node_tree.links
bg = n["Background"]; bg.inputs["Color"].default_value = (.95, .97, 1, 1)
# bright enough to fill the shadows, dimmer in reflections: a white room would turn black plastic grey
ray, mix = n.new("ShaderNodeLightPath"), n.new("ShaderNodeMapRange")
mix.inputs["To Min"].default_value, mix.inputs["To Max"].default_value = .5, .16
k.new(ray.outputs["Is Glossy Ray"], mix.inputs["Value"]); k.new(mix.outputs["Result"], bg.inputs["Strength"])

cam = bpy.data.cameras.new("cam"); cam.type = "ORTHO"; cam.ortho_scale = max(X1 - X0, Y1 - Y0); cam.clip_end = 2000
o = bpy.data.objects.new("cam", cam); o.location = (cx, cy, 500); scene.collection.objects.link(o); scene.camera = o
r = scene.render
r.resolution_x, r.resolution_y, r.resolution_percentage = round((X1 - X0) * PPMM), round((Y1 - Y0) * PPMM), 100
r.engine = "CYCLES"; r.image_settings.file_format = "PNG"; r.image_settings.color_depth = "16"; r.image_settings.color_mode = "RGB"
scene.view_settings.view_transform = "Standard"; scene.view_settings.look = "None"
c = scene.cycles; c.samples = SAMPLES; c.use_denoising = True; c.max_bounces = 6; c.pixel_filter_type = "BLACKMAN_HARRIS"; c.filter_width = 1.2
p = bpy.context.preferences.addons["cycles"].preferences
p.compute_device_type = "METAL"; p.get_devices()
for d in p.devices: d.use = d.type == "METAL"
c.device = "GPU"
r.filepath = str(OUT / "panel.png"); bpy.ops.render.render(write_still=True)

"""
Builds the blocky 3D town + blocky หมูออม in Blender and renders the frames.
Run inside Blender (no window):
  blender -b -noaudio -P finance-report/town_scene.py -- finance-report/town-out
Reads town-out/timeline.json (made by town_clip.py voice) so the action matches the voice:
coins are picked up exactly when "เหรียญแรก" / "เหรียญที่สอง" are said, and so on.
Writes town-out/render/f0001.png, f0002.png, ...
"""

import json
import math
import random
import sys
import time
from pathlib import Path

import bmesh
import bpy

OUT = Path(sys.argv[sys.argv.index("--") + 1]).resolve()
TL = json.loads((OUT / "timeline.json").read_text(encoding="utf-8"))
FPS = TL["fps"]
N = math.ceil(TL["duration"] * FPS)
EVENTS = TL["events"]
COINS = [e["t"] for e in EVENTS if e["type"] == "coin"]
BUY = next((e["t"] for e in EVENTS if e["type"] in ("buy", "boba")), None)    # takes the treat
SKIP = next((e["t"] for e in EVENTS if e["type"] == "skip"), None)            # says no and walks on
SHOP = BUY if BUY is not None else SKIP                                       # where the shop stands
SHRINK = next((e["t"] for e in EVENTS if e["type"] == "shrink"), None)
TREAT = TL.get("treat", "boba")
SKY = TL.get("sky", "day")
Y0, SPEED = 30.0, 1.5          # หมูออม walks from y=30 towards -y at 1.5 units per second

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
rnd = random.Random(TL.get("seed", 3))   # a different town layout and colours for each story


# ---------- building blocks ----------
_mats = {}


def mat(rgb, emit=0.0):
    emit = 0.0   # glowing objects made rendering ~25 s per frame on GitHub's computers - colours only
    key = (rgb, emit)
    if key not in _mats:
        m = bpy.data.materials.new(f"m{len(_mats)}")
        m.use_nodes = True
        b = m.node_tree.nodes["Principled BSDF"]
        lin = tuple((c / 255) ** 2.2 for c in rgb) + (1.0,)
        b.inputs["Base Color"].default_value = lin
        b.inputs["Roughness"].default_value = 0.75
        if emit:
            b.inputs["Emission Color"].default_value = lin
            b.inputs["Emission Strength"].default_value = emit
        _mats[key] = m
    return _mats[key]


def finish(name, bm, loc, rgb, parent, rot, emit):
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    ob = bpy.data.objects.new(name, me)
    scene.collection.objects.link(ob)
    ob.data.materials.append(mat(rgb, emit))
    if parent is not None:
        ob.parent = parent
    ob.location = loc
    ob.rotation_euler = rot
    return ob


def box(name, size, loc, rgb, parent=None, pivot=(0, 0, 0), rot=(0, 0, 0), emit=0.0):
    """Box of size (x, y, z). `pivot` (-0.5..0.5 per side) is the point placed at `loc`
    and turned around - e.g. (0, 0, 0.5) = top centre, for arms and legs."""
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts:
        v.co.x = (v.co.x - pivot[0]) * size[0]
        v.co.y = (v.co.y - pivot[1]) * size[1]
        v.co.z = (v.co.z - pivot[2]) * size[2]
    return finish(name, bm, loc, rgb, parent, rot, emit)


def cyl(name, r, h, loc, rgb, parent=None, rot=(0, 0, 0), segs=20, r2=None, emit=0.0):
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=segs,
                          radius1=r, radius2=r if r2 is None else r2, depth=h)
    return finish(name, bm, loc, rgb, parent, rot, emit)


def ball(name, r, loc, rgb, parent=None):
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=10, v_segments=6, radius=r)
    return finish(name, bm, loc, rgb, parent, (0, 0, 0), 0.0)


def roof(name, w, d, h, loc, rgb):
    """Triangle roof, ridge along y."""
    bm = bmesh.new()
    pts = [(-w / 2, -d / 2, 0), (w / 2, -d / 2, 0), (w / 2, d / 2, 0), (-w / 2, d / 2, 0), (0, -d / 2, h), (0, d / 2, h)]
    v = [bm.verts.new(p) for p in pts]
    for f in ((0, 1, 4), (3, 5, 2), (0, 4, 5, 3), (1, 2, 5, 4), (0, 3, 2, 1)):
        bm.faces.new([v[i] for i in f])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return finish(name, bm, loc, rgb, None, (0, 0, 0), 0.0)


def empty(name):
    ob = bpy.data.objects.new(name, None)
    scene.collection.objects.link(ob)
    return ob


# ---------- the town ----------
WALLS = [(250, 214, 140), (160, 210, 235), (242, 172, 160), (200, 232, 170), (250, 240, 222), (196, 176, 232)]
ROOFS = [(184, 72, 60), (70, 92, 146), (96, 64, 52), (62, 124, 92), (150, 60, 110)]
CARS = [(230, 70, 70), (60, 130, 230), (250, 200, 60), (250, 250, 250), (90, 190, 120)]

box("grass", (400, 400, 0.2), (0, 40, -0.1), (110, 190, 90))
box("sidewalk", (3.2, 360, 0.15), (0, 40, 0.075), (172, 172, 182))
box("road", (8, 360, 0.04), (5.6, 40, 0.02), (72, 74, 84))
box("sidewalk2", (2.8, 360, 0.15), (11, 40, 0.075), (172, 172, 182))
for y in range(-140, 220, 5):
    box(f"dash{y}", (0.18, 2.2, 0.02), (5.6, y, 0.05), (245, 245, 245))


def house(x, y, front):  # front = +1 faces +x, -1 faces -x
    w, d, h = 6, rnd.uniform(5.0, 6.0), rnd.uniform(3.2, 4.4)
    wall, top = rnd.choice(WALLS), rnd.choice(ROOFS)
    box(f"house{x}_{y}", (w, d, h), (x, y, h / 2), wall)
    roof(f"roof{x}_{y}", w + 0.6, d + 0.6, rnd.uniform(1.6, 2.4), (x, y, h), top)
    fx = x + front * (w / 2 + 0.05)
    box(f"door{x}_{y}", (0.12, 1.1, 2.0), (fx, y, 1.0), (120, 78, 50))
    for dy in (-1.7, 1.7):
        box(f"win{x}_{y}_{dy}", (0.12, 1.0, 1.0), (fx, y + dy, min(2.2, h - 0.9)), (175, 222, 250), emit=0.3)


def tree(x, y):
    cyl(f"trunk{x}_{y}", 0.16, 1.4, (x, y, 0.7), (120, 82, 52))
    s = rnd.uniform(1.3, 1.9)
    box(f"leaf{x}_{y}", (s, s, s), (x, y, 1.4 + s / 2), rnd.choice([(70, 160, 70), (90, 180, 80), (60, 140, 90)]))


for k in range(-10, 26):
    y = k * 7.5
    house(-8.0, y, +1)
    house(19.2, y + 3.0, -1)
    tree(-3.4, y + 3.75)
    if k % 2 == 0:
        tree(13.8, y)
for y in range(-120, 200, 12):   # lamps on the grass side, so they never pass in front of the camera
    cyl(f"pole{y}", 0.07, 3.6, (-2.0, y, 1.8), (120, 124, 134))
    box(f"lamp{y}", (0.55, 0.3, 0.16), (-1.8, y, 3.6), (255, 240, 200), emit=1.0)
for y in range(-110, 200, 23):
    cyl(f"hydrant{y}", 0.15, 0.6, (-1.3, y + 6, 0.45), (220, 40, 40))
    cyl(f"hcap{y}", 0.18, 0.08, (-1.3, y + 6, 0.78), (220, 40, 40))
for k, y in enumerate(range(-100, 200, 17)):
    x = 4.4 if k % 2 else 7.8
    col = CARS[k % len(CARS)]
    box(f"car{y}", (2.0, 4.0, 0.8), (x, y, 0.7), col)
    box(f"cab{y}", (1.7, 2.2, 0.7), (x, y + 0.2, 1.45), (150, 200, 235))
    for dx in (-1.0, 1.0):
        for dy in (-1.3, 1.3):
            cyl(f"wheel{y}{dx}{dy}", 0.38, 0.3, (x + dx, y + dy, 0.38), (30, 30, 34), rot=(0, math.pi / 2, 0))
for k in range(14):   # clouds
    cx, cy, cz = rnd.uniform(-60, 60), rnd.uniform(110, 170), rnd.uniform(16, 30)
    for j in range(3):
        s = rnd.uniform(4, 8)
        box(f"cloud{k}_{j}", (s * 1.6, s, s * 0.7), (cx + j * s * 0.9, cy, cz + rnd.uniform(-1, 1)), (255, 255, 255),
            emit=0.4)


def pig_y(t):
    return Y0 - SPEED * t


# coins (picked up when the voice says "เหรียญแรก" / "เหรียญที่สอง")
coin_objs = []
for k, tc in enumerate(COINS):
    c = cyl(f"coin{k}", 0.42, 0.1, (0, pig_y(tc), 1.0), (250, 200, 50), rot=(math.pi / 2, 0, 0), segs=28, emit=0.4)
    cyl(f"coinface{k}", 0.3, 0.12, (0, 0, 0), (255, 222, 110), parent=c, segs=28, emit=0.3)
    coin_objs.append((c, tc))

# ---------- the shop and its treat ----------
SHOP_COLOURS = {"boba": (240, 110, 150), "icecream": (110, 190, 240), "burger": (240, 160, 60),
                "toy": (150, 110, 230), "donut": (250, 140, 190), "soda": (230, 60, 60), "cake": (250, 196, 110)}


def make_treat(name, kind):
    """The treat, built with its bottom at the root's position (root = an empty we can move/scale)."""
    root = empty(name)
    p = root
    if kind == "icecream":
        cyl(f"{name}cone", 0.02, 0.45, (0, 0, 0.225), (222, 170, 100), p, r2=0.17)
        for j, col in enumerate([(250, 150, 180), (255, 250, 235), (130, 80, 50)]):
            ball(f"{name}scoop{j}", 0.17, (0, 0, 0.5 + j * 0.2), col, p)
    elif kind == "burger":
        cyl(f"{name}bun1", 0.27, 0.1, (0, 0, 0.05), (226, 160, 80), p)
        cyl(f"{name}patty", 0.28, 0.08, (0, 0, 0.14), (110, 62, 40), p)
        box(f"{name}cheese", (0.46, 0.46, 0.03), (0, 0, 0.195), (252, 200, 60), p, rot=(0, 0, 0.4))
        cyl(f"{name}lettuce", 0.3, 0.03, (0, 0, 0.22), (110, 190, 80), p)
        cyl(f"{name}bun2", 0.27, 0.16, (0, 0, 0.31), (226, 160, 80), p, r2=0.16)
    elif kind == "toy":
        box(f"{name}box", (0.5, 0.5, 0.45), (0, 0, 0.225), (150, 110, 230), p)
        box(f"{name}rib1", (0.52, 0.1, 0.47), (0, 0, 0.225), (252, 214, 70), p)
        box(f"{name}rib2", (0.1, 0.52, 0.47), (0, 0, 0.225), (252, 214, 70), p)
        for s in (-1, 1):
            ball(f"{name}bow{s}", 0.09, (s * 0.09, 0, 0.5), (252, 214, 70), p)
    elif kind == "donut":
        for j in range(14):
            a = j * 2 * math.pi / 14
            ball(f"{name}d{j}", 0.1, (0.2 * math.cos(a), 0.2 * math.sin(a), 0.1), (214, 152, 90), p)
            ball(f"{name}i{j}", 0.08, (0.2 * math.cos(a), 0.2 * math.sin(a), 0.16), (250, 140, 190), p)
    elif kind == "soda":
        cyl(f"{name}can", 0.15, 0.42, (0, 0, 0.21), (230, 60, 60), p)
        cyl(f"{name}band", 0.155, 0.1, (0, 0, 0.24), (250, 250, 250), p)
        cyl(f"{name}top", 0.12, 0.03, (0, 0, 0.435), (200, 204, 212), p)
    elif kind == "cake":
        box(f"{name}cake", (0.42, 0.42, 0.32), (0, 0, 0.16), (252, 232, 200), p)
        box(f"{name}jam", (0.43, 0.43, 0.05), (0, 0, 0.17), (240, 110, 140), p)
        box(f"{name}icing", (0.43, 0.43, 0.04), (0, 0, 0.33), (255, 255, 255), p)
        ball(f"{name}cherry", 0.07, (0, 0, 0.4), (220, 30, 50), p)
    else:   # boba (bubble tea)
        cup = cyl(f"{name}cup", 0.2, 0.55, (0, 0, 0.275), (214, 172, 122), p, r2=0.24)
        ball(f"{name}lid", 0.24, (0, 0, 0.27), (250, 250, 250), parent=cup)
        cyl(f"{name}straw", 0.04, 0.6, (0.05, 0, 0.55), (40, 40, 40), parent=cup)
        for j in range(8):
            a = j * math.pi / 4
            ball(f"{name}pearl{j}", 0.06, (0.2 * math.cos(a), 0.2 * math.sin(a), -0.18), (60, 36, 30), parent=cup)
    return root


treat = None
if SHOP is not None:
    sy, col = pig_y(SHOP), SHOP_COLOURS.get(TREAT, (240, 110, 150))
    box("stand", (1.2, 1.6, 0.9), (-2.6, sy, 0.45), (250, 250, 250))
    box("standstripe", (1.22, 1.62, 0.2), (-2.6, sy, 0.75), col)
    for dy in (-0.7, 0.7):
        cyl(f"post{dy}", 0.05, 2.0, (-2.1, sy + dy, 1.9), (200, 200, 200))
        cyl(f"postb{dy}", 0.05, 2.0, (-3.1, sy + dy, 1.9), (200, 200, 200))
    box("awning", (1.6, 2.0, 0.15), (-2.6, sy, 2.95), col)
    box("awning2", (1.6, 0.5, 0.16), (-2.6, sy, 2.96), (255, 255, 255))
    sign = make_treat("sign", TREAT)          # a big copy on the roof shows what the shop sells
    sign.location, sign.scale = (-2.6, sy, 3.03), (2.2, 2.2, 2.2)
    treat = make_treat("treat", TREAT)
    treat.location = (-2.4, sy, 0.9)

# ---------- หมูออม, blocky (faces -y, the way it walks) ----------
PINK, PINK2, DARK = (246, 178, 196), (232, 132, 162), (90, 30, 50)
pig = empty("pig")
legs = [box(f"leg{s}", (0.32, 0.34, 0.6), (s * 0.2, 0, 0.6), (44, 64, 124), pig, pivot=(0, 0, 0.5)) for s in (-1, 1)]
box("torso", (0.8, 0.5, 0.8), (0, 0, 1.0), (40, 172, 162), pig)
cyl("badge", 0.17, 0.04, (0, -0.26, 1.05), (252, 210, 70), pig, rot=(math.pi / 2, 0, 0), emit=0.3)
arms = [box(f"arm{s}", (0.24, 0.28, 0.68), (s * 0.53, 0, 1.38), PINK, pig, pivot=(0, 0, 0.5)) for s in (-1, 1)]
head = box("head", (0.86, 0.76, 0.76), (0, 0, 1.78), PINK, pig)
box("snout", (0.38, 0.14, 0.26), (0, -0.44, 1.7), PINK2, pig)
for s in (-1, 1):
    box(f"nostril{s}", (0.07, 0.02, 0.1), (s * 0.08, -0.515, 1.7), DARK, pig)
    box(f"eye{s}", (0.11, 0.02, 0.16), (s * 0.2, -0.385, 1.93), (30, 20, 26), pig)
    box(f"shine{s}", (0.04, 0.01, 0.05), (s * 0.2 + 0.025, -0.398, 1.96), (255, 255, 255), pig)
    box(f"cheek{s}", (0.13, 0.01, 0.07), (s * 0.31, -0.385, 1.72), (240, 120, 150), pig)
    box(f"ear{s}", (0.2, 0.12, 0.22), (s * 0.3, 0.02, 2.24), PINK2, pig, rot=(0, s * 0.35, 0))
box("slot", (0.3, 0.08, 0.02), (0, 0.05, 2.165), DARK, pig)   # piggy-bank coin slot on its head
box("tail", (0.1, 0.12, 0.1), (0, 0.3, 1.0), PINK2, pig)


# ---------- animation (one key per frame, matched to the voice) ----------
def ease_back(x):
    x, c = min(max(x, 0.0), 1.0), 1.70158
    return 1 + (c + 1) * (x - 1) ** 3 + c * (x - 1) ** 2


CHANGES = sorted([(t, "coin") for t in COINS] + ([(SHRINK, "shrink")] if SHRINK is not None else []))


def pig_scale(t):
    s = 1.0
    for te, kind in CHANGES:
        if t < te:
            break
        target = s + 0.25 if kind == "coin" else 0.6
        s = s + (target - s) * ease_back((t - te) / 0.35)
    return s


target = empty("look")
cam_data = bpy.data.cameras.new("cam")
cam_data.lens = 30
cam_data.clip_end = 600
cam = bpy.data.objects.new("cam", cam_data)
scene.collection.objects.link(cam)
scene.camera = cam
tr = cam.constraints.new("TRACK_TO")
tr.target = target
tr.track_axis = "TRACK_NEGATIVE_Z"
tr.up_axis = "UP_Y"

for f in range(1, N + 1):
    t = (f - 1) / FPS
    s, y = pig_scale(t), pig_y(t)
    ph = t * 2 * math.pi / 0.55
    pig.location = (0, y, 0.15 + 0.06 * abs(math.sin(ph)) * s)
    pig.scale = (s, s, s)
    turn = 0.06 * math.sin(ph)
    if SKIP is not None and 0 <= t - SKIP < 1.2:   # look at the shop, then shake the head "no thanks"
        k = t - SKIP
        turn += (0.45 * math.sin(math.pi * min(k / 0.3, 1.0)) if k < 0.3
                 else 0.4 * math.sin((k - 0.3) * 2 * math.pi * 2.5) * (1 - (k - 0.3) / 0.9))
    pig.rotation_euler = (0, 0, turn)
    for ob, k in ((pig, "location"), (pig, "scale"), (pig, "rotation_euler")):
        ob.keyframe_insert(k, frame=f)
    holding = BUY is not None and t >= BUY
    for side, leg, arm in zip((-1, 1), legs, arms):
        leg.rotation_euler = (side * 0.5 * math.sin(ph), 0, 0)
        hold = holding and side == 1   # right arm holds the cup out to the side
        arm.rotation_euler = ((-0.4, -0.6, 0) if hold else (-side * 0.45 * math.sin(ph), 0, 0))
        leg.keyframe_insert("rotation_euler", frame=f)
        arm.keyframe_insert("rotation_euler", frame=f)
    for c, tc in coin_objs:
        gone = min(max((t - tc) / 0.2, 0.0), 1.0)
        c.rotation_euler = (math.pi / 2, 0, t * 3.0)
        c.location = (0, pig_y(tc), 1.0 + 0.15 * math.sin(t * 3) + gone * 1.2)
        c.scale = (1 - gone + 1e-3,) * 3
        for k in ("rotation_euler", "location", "scale"):
            c.keyframe_insert(k, frame=f)
    if treat is not None and BUY is not None:
        hand = (0.62 * s + 0.2, y - 0.3 * s, 0.15 + 0.75 * s - 0.27)   # held at its side, face stays visible
        stand = (-2.4, pig_y(BUY), 0.9)
        if t < BUY:
            p = stand
        else:
            q = min((t - BUY) / 0.3, 1.0)
            p = tuple(a + (b - a) * q for a, b in zip(stand, hand))
            p = (p[0], p[1], p[2] + 0.8 * math.sin(math.pi * q))
        treat.location = p
        treat.keyframe_insert("location", frame=f)
    zoom = s - 1
    cam.location = (2.6 + zoom * 1.2, y - 6.6 - zoom * 2.4, 2.3 + zoom * 1.4)
    target.location = (0, y, 0.15 + 1.25 * s)
    cam.keyframe_insert("location", frame=f)
    target.keyframe_insert("location", frame=f)

# ---------- light, sky, render settings ----------
sun = bpy.data.objects.new("sun", bpy.data.lights.new("sun", "SUN"))
sun.data.angle = 0.15
if SKY == "sunset":   # warm, low evening sun and an orange sky
    sun.data.energy, sun.data.color = 3.2, (1.0, 0.72, 0.5)
    sun.rotation_euler = (math.radians(68), 0, math.radians(-35))
    sky_colour, sky_strength = (1.0, 0.56, 0.36, 1.0), 0.9
else:
    sun.data.energy = 3.5
    sun.rotation_euler = (math.radians(50), 0, math.radians(-35))
    sky_colour, sky_strength = (0.42, 0.66, 1.0, 1.0), 1.0
scene.collection.objects.link(sun)
world = bpy.data.worlds.new("sky")
world.use_nodes = True
bg = world.node_tree.nodes["Background"]
bg.inputs["Color"].default_value = sky_colour
bg.inputs["Strength"].default_value = sky_strength
scene.world = world

scene.render.engine = "CYCLES"
scene.cycles.device = "CPU"
scene.cycles.samples = 8
scene.cycles.use_adaptive_sampling = True
scene.cycles.use_denoising = True
scene.cycles.denoising_prefilter = "FAST"
scene.cycles.max_bounces = 2
scene.cycles.diffuse_bounces = 1
scene.cycles.glossy_bounces = 0
scene.cycles.caustics_reflective = False
scene.cycles.caustics_refractive = False
scene.cycles.transmission_bounces = 0
scene.cycles.volume_bounces = 0
scene.render.use_persistent_data = True
scene.view_settings.view_transform = "Standard"
scene.render.resolution_x, scene.render.resolution_y = 720, 1280
scene.render.resolution_percentage = 100
scene.render.fps = FPS
# several GitHub computers share the work: "--part 3 --parts 10" renders the 4th tenth
args = sys.argv[sys.argv.index("--") + 1:]
part = int(args[args.index("--part") + 1]) if "--part" in args else 0
parts = int(args[args.index("--parts") + 1]) if "--parts" in args else 1
per = math.ceil(N / parts)
first, last = 1 + part * per, min(N, (part + 1) * per)
scene.frame_start, scene.frame_end = first, last
scene.render.image_settings.file_format = "PNG"
scene.render.image_settings.color_mode = "RGB"
(OUT / "render").mkdir(parents=True, exist_ok=True)
scene.render.filepath = str(OUT / "render" / "f")

print(f"clip has {N} frames ({TL['duration']:.1f} s); this part renders {first}-{last}; "
      f"{len(bpy.data.objects)} objects")
start = time.time()
if first <= last:
    bpy.ops.render.render(animation=True)
done = max(1, last - first + 1)
print(f"render done in {(time.time() - start) / 60:.1f} min ({(time.time() - start) / done:.2f} s per frame)")

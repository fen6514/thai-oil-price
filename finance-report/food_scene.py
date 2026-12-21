"""
Builds a Thai night market + blocky หมูเชฟ (chef pig) and น้องต้น (kid) in Blender and films
the food story. Run inside Blender (no window):
  blender -b -noaudio -P finance-report/food_scene.py -- finance-report/food-out --part 0 --parts 20
Reads food-out/timeline.json (made by food_story.py voice): who talks when (lip-sync), the camera
shot of each line, and the actions (walk in, wave, cook, serve, happy, bye, sparkles).
All our own design. Writes food-out/render/f0001.png, ...
"""

import json
import math
import random
import sys
import time
from pathlib import Path

import bmesh
import bpy

ARGS = sys.argv[sys.argv.index("--") + 1:]
OUT = Path(ARGS[0]).resolve()
TL = json.loads((OUT / "timeline.json").read_text(encoding="utf-8"))
FPS = TL["fps"]
DUR = TL["duration"]
N = math.ceil(DUR * FPS)
LINES, EVENTS, SHOTS, CAST, MOUTH = TL["lines"], TL["events"], TL["shots"], TL["cast"], TL["mouth"]
SPARKLE = next((e["t"] for e in EVENTS if e["type"] == "hearts"), None)
END_T = SPARKLE if SPARKLE is not None else DUR - 3.0
WALK_D = 6.0
HOME = {"kid": (-0.85, 0.0), "chef": (0.85, 0.3)}   # where each one stands
STALL_Y = 1.25                                       # หมูเชฟ's stall, behind him
WOK = (0.85, 1.12, 1.24)

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
rnd = random.Random(TL.get("seed", 7))


def clamp(x, a=0.0, b=1.0):
    return max(a, min(b, x))


def smooth(x):
    x = clamp(x)
    return x * x * (3 - 2 * x)


def ease_back(x):
    x, c = clamp(x), 1.70158
    return 1 + (c + 1) * (x - 1) ** 3 + c * (x - 1) ** 2


# ---------- building blocks ----------
_mats = {}


def mat(rgb, emit=0.0, rough=0.6):
    key = (tuple(rgb), emit)
    if key not in _mats:
        m = bpy.data.materials.new(f"m{len(_mats)}")
        m.use_nodes = True
        b = m.node_tree.nodes["Principled BSDF"]
        lin = tuple((c / 255) ** 2.2 for c in rgb) + (1.0,)
        b.inputs["Base Color"].default_value = lin
        b.inputs["Roughness"].default_value = rough
        if emit:
            b.inputs["Emission Color"].default_value = lin
            b.inputs["Emission Strength"].default_value = emit
            try:   # glowing things just glow - they don't count as lamps (keeps rendering fast)
                m.cycles.emission_sampling = "NONE"
            except Exception:
                pass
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
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts:
        v.co.x = (v.co.x - pivot[0]) * size[0]
        v.co.y = (v.co.y - pivot[1]) * size[1]
        v.co.z = (v.co.z - pivot[2]) * size[2]
    return finish(name, bm, loc, rgb, parent, rot, emit)


def cubes(name, items, rgb, loc=(0, 0, 0), parent=None, emit=0.0):
    """Many boxes as ONE object: items = [((cx, cy, cz), (sx, sy, sz)), ...]."""
    bm = bmesh.new()
    for (cx, cy, cz), (sx, sy, sz) in items:
        made = bmesh.ops.create_cube(bm, size=1.0)
        for v in made["verts"]:
            v.co.x, v.co.y, v.co.z = v.co.x * sx + cx, v.co.y * sy + cy, v.co.z * sz + cz
    return finish(name, bm, loc, rgb, parent, (0, 0, 0), emit)


def cyl(name, r, h, loc, rgb, parent=None, rot=(0, 0, 0), segs=24, emit=0.0, r2=None):
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=segs, radius1=r,
                          radius2=r if r2 is None else r2, depth=h)
    return finish(name, bm, loc, rgb, parent, rot, emit)


def ball(name, r, loc, rgb, parent=None, emit=0.0):
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=10, v_segments=6, radius=r)
    return finish(name, bm, loc, rgb, parent, (0, 0, 0), emit)


def empty(name, parent=None, loc=(0, 0, 0)):
    ob = bpy.data.objects.new(name, None)
    scene.collection.objects.link(ob)
    if parent is not None:
        ob.parent = parent
    ob.location = loc
    return ob


# ---------- the night market ----------
AWNING = [(220, 60, 60), (40, 150, 90), (250, 170, 40), (60, 120, 220), (230, 90, 160), (150, 90, 210)]
BULBS = [(255, 214, 120), (255, 150, 90), (255, 240, 200), (255, 120, 160)]
WALLS = [(70, 52, 60), (60, 56, 76), (84, 60, 52), (56, 66, 74)]

box("ground", (300, 300, 0.2), (0, 0, -0.1), (34, 30, 38))
box("street", (11, 60, 0.03), (0, -6, 0.015), (52, 46, 54))
for y in range(-34, 16, 3):     # paving lines
    box(f"pave{y}", (11, 0.05, 0.01), (0, y, 0.035), (64, 58, 66))


def stall(name, cx, cy, face, colour, w=2.4, sign=True, goods=True):
    """A market stall: counter, 4 posts, striped awning, glowing sign. face = +1/-1 (y) or 'x+'/'x-'."""
    along_x = face in (1, -1)
    sx, sy = (w, 0.8) if along_x else (0.8, w)
    box(f"{name}ctr", (sx, sy, 1.0), (cx, cy, 0.5), (150, 96, 60))
    box(f"{name}top", (sx + 0.1, sy + 0.1, 0.08), (cx, cy, 1.04), (214, 170, 120))
    box(f"{name}skirt", (sx + 0.02, sy + 0.02, 0.25), (cx, cy, 0.82), colour)
    for dx in (-1, 1):
        for dy in (-1, 1):
            px, py = (cx + dx * (sx / 2), cy + dy * (sy / 2 + 0.3)) if along_x else \
                     (cx + dx * (sx / 2 + 0.3), cy + dy * (sy / 2))
            cyl(f"{name}post{dx}{dy}", 0.04, 2.6, (px, py, 1.3), (200, 200, 205), segs=8)
    n = 6
    for k in range(n):
        u = (k - (n - 1) / 2) * (w / n)
        size = (w / n, sy + 0.8, 0.1) if along_x else (sx + 0.8, w / n, 0.1)
        loc = (cx + u, cy, 2.65) if along_x else (cx, cy + u, 2.65)
        box(f"{name}aw{k}", size, loc, colour if k % 2 == 0 else (250, 248, 240))
    if sign:
        if along_x:
            box(f"{name}sign", (w * 0.7, 0.1, 0.42), (cx, cy + face * (sy / 2 + 0.45), 3.0),
                rnd.choice(BULBS), emit=3.5)
        else:
            d = 1 if face == "x+" else -1
            box(f"{name}sign", (0.1, w * 0.7, 0.42), (cx + d * (sx / 2 + 0.45), cy, 3.0),
                rnd.choice(BULBS), emit=3.5)
    for k in range(3 if goods else 0):   # things for sale on the counter
        u = (k - 1) * w * 0.28
        x, y = (cx + u, cy) if along_x else (cx, cy + u)
        if rnd.random() < 0.5:
            cyl(f"{name}pot{k}", 0.17, 0.26, (x, y, 1.21), rnd.choice([(190, 190, 200), (200, 70, 60), (60, 60, 70)]))
        else:
            cubes(f"{name}food{k}", [((dx * 0.14, dy * 0.14, 0), (0.12, 0.12, 0.08)) for dx in (-1, 0, 1)
                                     for dy in (-1, 0, 1)],
                  rnd.choice([(250, 180, 70), (120, 200, 90), (240, 110, 80), (250, 230, 200)]), loc=(x, y, 1.12))


x = -8.0
while x < 8.5:                                      # back row, across the street behind the chef
    stall(f"bk{x}", x, 7.8, -1, rnd.choice(AWNING), w=rnd.uniform(2.2, 2.8))
    x += 3.2
for s in (-1, 1):                                   # left and right rows
    y = -18.0
    while y < 3:
        stall(f"sd{s}{y}", s * 5.8, y, "x+" if s < 0 else "x-", rnd.choice(AWNING), w=rnd.uniform(2.2, 2.8))
        y += 3.3
x = -8.0                                            # far end (behind the kid as he walks in)
while x < 8.5:
    stall(f"fr{x}", x, -24.0, 1, rnd.choice(AWNING), w=rnd.uniform(2.2, 2.8))
    x += 3.2


def building(cx, cy, sx, sy, h, nx, ny):
    box(f"b{cx}_{cy}", (sx, sy, h), (cx, cy, h / 2), rnd.choice(WALLS))
    along_x = ny != 0
    width = sx if along_x else sy
    wins, glow = [], rnd.choice([(255, 210, 140), (255, 190, 120), (250, 230, 180)])
    cols = max(1, int((width - 1.0) / 1.2))
    for r in range(int((h - 1.6) / 1.5)):
        for c in range(cols):
            if rnd.random() < 0.6:
                u = (c - (cols - 1) / 2) * 1.2
                z = 1.6 + r * 1.5
                if along_x:
                    wins.append(((cx + u, cy + ny * (sy / 2 + 0.03), z), (0.6, 0.06, 0.8)))
                else:
                    wins.append(((cx + nx * (sx / 2 + 0.03), cy + u, z), (0.06, 0.6, 0.8)))
    if wins:
        cubes(f"w{cx}_{cy}", wins, glow, emit=2.2)


x = -16.0
while x < 16:
    w = rnd.uniform(4.5, 6.0)
    building(x + w / 2, 13.0, w, 5, rnd.uniform(6, 12), 0, -1)
    x += w + 0.4
for s in (-1, 1):
    y = -34.0
    while y < 12:
        d = rnd.uniform(4.5, 6.5)
        building(s * 11.5, y + d / 2, 5, d, rnd.uniform(6, 11), -s, 0)
        y += d + 0.4
x = -16.0
while x < 16:
    w = rnd.uniform(4.5, 6.0)
    building(x + w / 2, -30.0, w, 5, rnd.uniform(6, 11), 0, 1)
    x += w + 0.4

for yy in (-12.0, -5.5, 4.4):                       # strings of lights across the street, with lanterns
    for k in range(17):
        u = -6.4 + k * 0.8
        z = 4.6 - 0.7 * (1 - (u / 6.4) ** 2)
        ball(f"bulb{yy}_{k}", 0.08, (u, yy, z), BULBS[k % len(BULBS)], emit=6)
        if k % 4 == 2:
            box(f"lan{yy}_{k}", (0.34, 0.34, 0.44), (u, yy, z - 0.45), (230, 60, 50), emit=2.2)
for tx, ty in ((-3.2, -2.6), (3.4, -3.6), (-3.4, -8.0), (3.0, -9.5)):   # little tables and stools
    cyl(f"tbl{tx}", 0.5, 0.06, (tx, ty, 0.75), (230, 230, 225), segs=20)
    cyl(f"tleg{tx}", 0.05, 0.72, (tx, ty, 0.37), (150, 150, 160), segs=8)
    for a in (0.6, 3.7):
        cyl(f"stool{tx}{a}", 0.18, 0.45, (tx + 0.8 * math.cos(a), ty + 0.8 * math.sin(a), 0.22),
            rnd.choice(AWNING), segs=12)

# ---------- หมูเชฟ's own stall (the wok on the counter) ----------
stall("chef", 0.9, STALL_Y + 0.1, -1, (220, 60, 60), w=2.6, sign=False, goods=False)
box("chefsign", (1.9, 0.1, 0.55), (0.9, STALL_Y + 0.1 - 0.85, 3.05), (255, 200, 90), emit=3.5)
box("chefsign2", (1.6, 0.11, 0.3), (0.9, STALL_Y + 0.1 - 0.86, 3.05), (220, 60, 60), emit=1.5)
box("stove", (0.62, 0.5, 0.12), (WOK[0], WOK[1], 1.13), (50, 50, 56))
cyl("wok", 0.34, 0.13, (WOK[0], WOK[1], WOK[2]), (46, 46, 52), r2=0.24, segs=28)
cyl("wokfood", 0.27, 0.05, (WOK[0], WOK[1], WOK[2] + 0.06), (240, 150, 60), segs=24)
cyl("handle", 0.03, 0.45, (WOK[0] + 0.5, WOK[1], WOK[2] + 0.05), (90, 60, 40), rot=(0, math.pi / 2, 0), segs=8)
FLAMES = [box(f"flame{k}", (0.12, 0.12, 0.16), (WOK[0] + 0.16 * math.cos(k * 1.26), WOK[1] + 0.16 * math.sin(k * 1.26),
                                                 1.17), (255, 150 + 20 * (k % 3), 40), emit=8, pivot=(0, 0, -0.5))
          for k in range(5)]
STEAM = []
for src, n in (((WOK[0], WOK[1], WOK[2] + 0.1), 6), ((1.75, STALL_Y + 0.1, 1.36), 4), ((0.05, STALL_Y + 0.1, 1.36), 4)):
    for k in range(n):
        STEAM.append((box(f"steam{src[0]}{k}", (0.09, 0.09, 0.09), src, (240, 240, 245), emit=0.6), src,
                      rnd.uniform(0, 2.0)))
cyl("pot1", 0.2, 0.3, (1.75, STALL_Y + 0.1, 1.2), (190, 190, 200))
cyl("pot2", 0.2, 0.3, (0.05, STALL_Y + 0.1, 1.2), (200, 70, 60))
for k in range(4):
    cyl(f"bowlstack{k}", 0.15, 0.06, (1.35, STALL_Y + 0.35, 1.11 + k * 0.065), (250, 250, 245), r2=0.11)


# ---------- the characters (blocky, our own design; face -y before turning) ----------
def human(key, c):
    skin, top, pants = tuple(c["skin"]), tuple(c["top"]), tuple(c.get("pants", (50, 50, 80)))
    root = empty(key)
    P = {"root": root, "legs": [], "arms": []}
    for s in (-1, 1):
        leg = box(f"{key}leg{s}", (0.3, 0.32, 0.62), (s * 0.19, 0, 0.62), pants, root, pivot=(0, 0, 0.5))
        box(f"{key}shoe{s}", (0.32, 0.42, 0.12), (0, -0.04, -0.57), (240, 240, 240), leg)
        P["legs"].append(leg)
    box(f"{key}torso", (0.76, 0.44, 0.78), (0, 0, 1.01), top, root)
    box(f"{key}stripe", (0.77, 0.45, 0.1), (0, 0, 1.12), (250, 250, 250), root)
    for s in (-1, 1):
        arm = box(f"{key}arm{s}", (0.22, 0.26, 0.56), (s * 0.5, 0, 1.38), top, root, pivot=(0, 0, 0.5))
        box(f"{key}hand{s}", (0.2, 0.24, 0.16), (0, 0, -0.64), skin, arm)
        P["arms"].append(arm)
    box(f"{key}bag", (0.56, 0.22, 0.6), (0, 0.32, 1.05), (240, 110, 60), root)   # little backpack
    hp = empty(f"{key}neck", root, (0, 0, 1.4))
    P["head"] = hp
    box(f"{key}head", (0.78, 0.72, 0.72), (0, 0, 0.36), skin, hp)
    P["eyes"] = []
    for s in (-1, 1):
        eye = box(f"{key}eye{s}", (0.1, 0.03, 0.15), (s * 0.17, -0.365, 0.4), (26, 18, 30), hp)
        box(f"{key}shine{s}", (0.035, 0.01, 0.05), (0.02, -0.018, 0.03), (255, 255, 255), eye)
        P["eyes"].append(eye)
        box(f"{key}cheek{s}", (0.12, 0.02, 0.06), (s * 0.28, -0.362, 0.26), (240, 140, 160), hp)
    P["mouth"] = box(f"{key}mouth", (0.16, 0.03, 0.05), (0, -0.366, 0.19), (110, 30, 46), hp)
    hair, cap = tuple(c.get("hair", (60, 40, 30))), tuple(c.get("cap", (250, 170, 40)))
    box(f"{key}hairb", (0.8, 0.3, 0.5), (0, 0.24, 0.42), hair, hp)
    box(f"{key}cap", (0.82, 0.76, 0.2), (0, 0, 0.78), cap, hp)
    box(f"{key}brim", (0.7, 0.34, 0.06), (0, -0.5, 0.7), cap, hp)
    return P


PINK, PINK2, COAT = (250, 192, 192), (236, 148, 154), (248, 248, 244)


def chef_pig(key):
    root = empty(key)
    P = {"root": root, "legs": [], "arms": []}
    for s in (-1, 1):
        leg = box(f"{key}leg{s}", (0.32, 0.34, 0.58), (s * 0.2, 0, 0.58), (60, 60, 76), root, pivot=(0, 0, 0.5))
        box(f"{key}shoe{s}", (0.34, 0.42, 0.12), (0, -0.04, -0.53), (36, 30, 34), leg)
        P["legs"].append(leg)
    box(f"{key}torso", (0.86, 0.52, 0.82), (0, 0, 0.99), COAT, root)                      # chef coat
    for z in (1.18, 0.98, 0.78):
        for s in (-1, 1):
            box(f"{key}btn{z}{s}", (0.06, 0.02, 0.06), (s * 0.12, -0.27, z), (70, 70, 80), root)
    box(f"{key}apron", (0.62, 0.03, 0.5), (0, -0.27, 0.78), (220, 60, 60), root)
    box(f"{key}scarf", (0.58, 0.56, 0.12), (0, 0, 1.38), (220, 50, 50), root)              # red scarf
    box(f"{key}knot", (0.2, 0.06, 0.18), (0, -0.3, 1.3), (180, 30, 40), root, rot=(0, math.radians(45), 0))
    box(f"{key}tail", (0.1, 0.12, 0.1), (0, 0.3, 0.9), PINK2, root)
    for s in (-1, 1):
        arm = box(f"{key}arm{s}", (0.24, 0.28, 0.52), (s * 0.55, 0, 1.36), COAT, root, pivot=(0, 0, 0.5))
        box(f"{key}hand{s}", (0.22, 0.26, 0.16), (0, 0, -0.6), PINK, arm)
        P["arms"].append(arm)
    hp = empty(f"{key}neck", root, (0, 0, 1.42))
    P["head"] = hp
    box(f"{key}head", (0.84, 0.78, 0.74), (0, 0, 0.37), PINK, hp)
    box(f"{key}snout", (0.36, 0.14, 0.24), (0, -0.44, 0.3), PINK2, hp)
    for s in (-1, 1):
        box(f"{key}nostril{s}", (0.07, 0.02, 0.1), (s * 0.08, -0.515, 0.3), (110, 40, 60), hp)
        eye = box(f"{key}eye{s}", (0.1, 0.03, 0.15), (s * 0.2, -0.395, 0.52), (30, 20, 26), hp)
        box(f"{key}shine{s}", (0.035, 0.01, 0.05), (0.025, -0.018, 0.03), (255, 255, 255), eye)
        P.setdefault("eyes", []).append(eye)
        box(f"{key}cheek{s}", (0.13, 0.02, 0.07), (s * 0.32, -0.392, 0.28), (242, 118, 140), hp)
        box(f"{key}ear{s}", (0.22, 0.12, 0.22), (s * 0.44, 0.02, 0.64), PINK2, hp, rot=(0, s * 0.5, 0))
    P["mouth"] = box(f"{key}mouth", (0.16, 0.03, 0.05), (0, -0.395, 0.1), (110, 30, 46), hp)
    box(f"{key}hatband", (0.72, 0.68, 0.24), (0, 0, 0.86), (255, 255, 255), hp)           # chef's hat
    box(f"{key}hatpuff", (0.9, 0.82, 0.42), (0, 0, 1.17), (255, 255, 255), hp)
    box(f"{key}hatpleat", (0.74, 0.7, 0.04), (0, 0, 0.98), (226, 230, 238), hp)
    return P


PARTS = {k: (chef_pig(k) if c.get("kind") == "pig" else human(k, c)) for k, c in CAST.items()}

FOLK = []   # shoppers walking past behind หมูเชฟ's stall


def folk_char(key):
    c = {"skin": rnd.choice([(238, 192, 152), (214, 160, 120), (246, 210, 180)]),
         "top": rnd.choice([(230, 120, 60), (90, 120, 230), (240, 200, 70), (150, 90, 200), (60, 170, 120)]),
         "pants": rnd.choice([(40, 40, 60), (70, 60, 50), (50, 70, 110)]),
         "hair": rnd.choice([(40, 30, 30), (120, 80, 40)]), "cap": rnd.choice(AWNING)}
    return human(key, c)


for k in range(6):
    FOLK.append((folk_char(f"folk{k}"), rnd.uniform(-11, 11), 4.4 + (k % 3) * 0.9,
                 (1 if k % 2 else -1) * rnd.uniform(0.9, 1.4)))

# the dish หมูเชฟ serves at the end
dish = empty("dish")
cyl("dishbowl", 0.22, 0.14, (0, 0, 0.07), (250, 250, 245), dish, r2=0.15, segs=24)
cyl("dishfood", 0.19, 0.05, (0, 0, 0.14), (250, 160, 60), dish, segs=24)
for k in range(5):
    box(f"dishbit{k}", (0.06, 0.06, 0.04), (0.1 * math.cos(k * 1.3), 0.1 * math.sin(k * 1.3), 0.17),
        (90, 180, 80) if k % 2 else (230, 60, 50), dish)
DISH_STEAM = [box(f"dsteam{k}", (0.07, 0.07, 0.07), (0, 0, 0.2), (245, 245, 250), dish, emit=0.6) for k in range(4)]

SPARKS = []
for k in range(16):
    sp = box(f"spark{k}", (0.12, 0.12, 0.12), (0, 0, 0), rnd.choice([(255, 220, 90), (255, 140, 190), (140, 220, 255)]),
             rot=(math.radians(45), math.radians(35), 0), emit=7)
    SPARKS.append((sp, rnd.uniform(-2.4, 2.4), rnd.uniform(-1.2, 1.8), rnd.uniform(0.4, 1.6), rnd.uniform(0, 1.6),
                   rnd.uniform(0.5, 0.9)))


# ---------- acting ----------
def sx(k):
    return HOME.get(k, (CAST[k].get("x", 0.0), 0.0))[0]


def face_partner(k):
    return (math.pi / 2 - 0.45) if sx(k) < 0 else -(math.pi / 2 - 0.45)


def face_stall(k):
    return math.pi if sx(k) < 0 else -math.pi


def near(k):
    return -1 if sx(k) < 0 else 1


WALK = {}
for i, ln in enumerate(LINES):
    if "walkin" in ln["tags"]:
        stop = LINES[i + 1]["start"] - 0.35 if i + 1 < len(LINES) else ln["end"] + 0.5
        WALK[ln["who"]] = (0.0, max(1.5, stop))
HEAD = {k: [(0.0, face_stall(k) if k in WALK else face_partner(k))] for k in CAST}
for k, (w0, w1) in WALK.items():
    HEAD[k].append((w1 - 0.15, face_partner(k)))
GEST = {k: [] for k in CAST}     # (kind, start, stop, arm side)
JUMPS = []
SERVE = HAND_OVER = None
COOK = []
for i, ln in enumerate(LINES):
    nxt = LINES[i + 1]["start"] if i + 1 < len(LINES) else END_T
    who = ln["who"]
    if "wave" in ln["tags"]:
        GEST[who].append(("wave", ln["start"] - 0.2, ln["start"] + 1.8, near(who)))
    if "cook" in ln["tags"]:
        HEAD[who].append((ln["start"], face_stall(who)))
        HEAD[who].append((ln["end"] + 0.1, face_partner(who)))
        GEST[who].append(("stir", ln["start"] + 0.3, ln["end"], 1))
        GEST[who].append(("stir", ln["start"] + 0.3, ln["end"], -1))
        COOK.append((ln["start"] + 0.5, ln["end"]))
    if "serve" in ln["tags"]:
        SERVE = ln["start"] + 0.4
        HAND_OVER = nxt + 0.1
        GEST[who].append(("hold", SERVE - 0.2, HAND_OVER + 0.5, near(who)))
        for k in CAST:
            if k != who:
                GEST[k].append(("hold", HAND_OVER, 1e9, near(k)))
    if "happy" in ln["tags"]:
        JUMPS.append((who, ln["start"]))
    if "bye" in ln["tags"]:
        for n, k in enumerate(CAST):
            HEAD[k].append((ln["start"] - 0.1 + 0.15 * n, 0.0))          # turn to the camera
            GEST[k].append(("wave", ln["start"] + 0.2, END_T + 2.5, -near(k)))
for k in HEAD:
    HEAD[k].sort()


def heading(k, t):
    keys = HEAD[k]
    a = keys[0][1]
    for tk, ak in keys[1:]:
        if t < tk:
            break
        a = a + (ak - a) * smooth((t - tk) / 0.5)
    return a


def mood(k, t):
    if t >= END_T - 0.5:
        return "smile"
    m = "neutral"
    for i, ln in enumerate(LINES):
        nxt = LINES[i + 1]["start"] if i + 1 < len(LINES) else END_T
        if ln["who"] == k and ln["start"] - 0.1 <= t < nxt and "smile" in ln["tags"]:
            m = "smile"
    return m


def char_pos(k, t):
    hx, hy = HOME.get(k, (sx(k), 0.0))
    if k in WALK:
        w0, w1 = WALK[k]
        q = clamp((t - w0) / (w1 - w0))
        return hx, hy - WALK_D * (1 - q), q < 1
    return hx, hy, False


def hand_point(k, t, reach=0.62, z=1.22):
    x, y, _ = char_pos(k, t)
    a = heading(k, t)
    fx, fy = math.sin(a), -math.cos(a)
    return (x + fx * reach, y + fy * reach, z)


def pose(k, t, f):
    P = PARTS[k]
    x, y, walking = char_pos(k, t)
    ph = (WALK_D - abs(y - HOME.get(k, (0, 0))[1])) / 0.9 * math.pi if walking else 0.0
    jump = 0.0
    for who, t0 in JUMPS:
        if who == k and 0 <= t - t0 < 0.9:
            jump = 0.32 * abs(math.sin(math.pi * (t - t0) / 0.45))
    P["root"].location = (x, y, (0.05 * abs(math.sin(ph)) if walking else 0.0) + jump)
    P["root"].rotation_euler = (0, 0, heading(k, t))
    for s, leg, arm in zip((-1, 1), P["legs"], P["arms"]):
        leg.rotation_euler = (s * 0.55 * math.sin(ph) if walking else (0.25 * s * (jump > 0.05)), 0, 0)
        base = -s * 0.5 * math.sin(ph) if walking else 0.04 * math.sin(t * 1.7 + s + len(k))
        rot = [base, 0.0, 0.0]
        for kind, a, b, side in GEST[k]:
            g = smooth((t - a) / 0.25) * smooth((b - t) / 0.25)
            if g <= 0 or s != side:
                continue
            if kind == "wave":
                rot = [base * (1 - g), -s * (2.5 + 0.35 * math.sin(t * 14)) * g, 0.0]
            elif kind == "stir":
                rot = [base * (1 - g) + (-1.15 + 0.25 * math.sin(t * 11 + s)) * g, 0.0, 0.0]
            else:   # hold the dish out in front
                rot = [base * (1 - g) - 1.3 * g, s * 0.25 * g, 0.0]
        arm.rotation_euler = rot
    i = f - 1
    lvl = MOUTH.get(k, [])[i] if i < len(MOUTH.get(k, [])) else 0.0
    P["head"].rotation_euler = (0.05 * math.sin(t * 7) * lvl - (0.12 if jump > 0.05 else 0.0), 0, 0)
    md = mood(k, t)
    P["mouth"].scale = ((1.35 if md == "smile" else 1.0), 1, (0.6 if md == "smile" else 1.0) + 2.4 * lvl)
    blink = ((t + len(k) * 0.9) % 3.3) < 0.13
    for eye in P["eyes"]:
        eye.scale = (1, 1, 0.12 if blink else 1.0)
    objs = [(P["root"], ("location", "rotation_euler")), (P["head"], ("rotation_euler",)),
            (P["mouth"], ("scale",))] + [(o, ("rotation_euler",)) for o in P["legs"] + P["arms"]] + \
           [(o, ("scale",)) for o in P["eyes"]]
    for ob, props in objs:
        for p in props:
            ob.keyframe_insert(p, frame=f)


def pose_folk(t, f):
    for P, x0, y0, v in FOLK:
        x = ((x0 + v * t + 12) % 24) - 12
        ph = t * abs(v) * 3.4
        P["root"].location = (x, y0, 0.04 * abs(math.sin(ph)))
        P["root"].rotation_euler = (0, 0, math.pi / 2 if v > 0 else -math.pi / 2)
        P["root"].keyframe_insert("location", frame=f)
        P["root"].keyframe_insert("rotation_euler", frame=f)
        for s, leg, arm in zip((-1, 1), P["legs"], P["arms"]):
            leg.rotation_euler = (s * 0.5 * math.sin(ph), 0, 0)
            arm.rotation_euler = (-s * 0.45 * math.sin(ph), 0, 0)
            leg.keyframe_insert("rotation_euler", frame=f)
            arm.keyframe_insert("rotation_euler", frame=f)


def flare(t):
    return max([smooth((t - a) / 0.2) * smooth((a + 1.3 - t) / 0.4) for a, b in COOK] or [0.0])


# ---------- camera ----------
target = empty("look")
cam_data = bpy.data.cameras.new("cam")
cam_data.clip_end = 800
cam_data.dof.use_dof = True
cam_data.dof.focus_object = target
cam = bpy.data.objects.new("cam", cam_data)
scene.collection.objects.link(cam)
scene.camera = cam
tr = cam.constraints.new("TRACK_TO")
tr.target = target
tr.track_axis = "TRACK_NEGATIVE_Z"
tr.up_axis = "UP_Y"


def shot_at(t):
    k = 0
    for n, s in enumerate(SHOTS):
        if s["t"] <= t:
            k = n
    end = SHOTS[k + 1]["t"] if k + 1 < len(SHOTS) else DUR
    return SHOTS[k]["shot"], clamp((t - SHOTS[k]["t"]) / max(0.5, end - SHOTS[k]["t"]))


def view(t):
    name, p = shot_at(t)
    e = smooth(p)
    if name.startswith("follow_"):
        x, y, _ = char_pos(name[7:], t)
        s = -1 if x < 0 else 1
        return (x + s * 1.5, y + 3.4, 1.7), (x, y, 1.3), 35, 5.6
    if name.startswith("close_"):
        x, y, _ = char_pos(name[6:], t)
        s = -1 if x < 0 else 1
        return (x - s * (1.55 + 0.15 * p), y - 2.0 + 0.15 * p, 1.85), (x, y, 1.45), 40, 2.0
    if name == "cook":   # from behind the counter: หมูเชฟ over the flaming wok
        return (0.45 + 0.25 * p, 3.5, 2.3), (0.85, 0.3, 1.5), 34, 4.0
    if name == "serve":
        return (0.0, -3.7 + 0.4 * e, 1.35), (0, 0.1, 1.3), 32, 4.0
    if name == "end":
        return (1.6 + 3.2 * e, -4.5 - 6 * e, 1.7 + 4.6 * e), (0, 2.0, 1.4), 30, 8
    return (0.15 - 0.3 * p, -5.4 + 0.8 * p, 1.95), (0, 0.15, 1.4), 32, 5.6   # "two"


# ---------- light, sky ----------
moon = bpy.data.objects.new("moonlight", bpy.data.lights.new("moonlight", "SUN"))
moon.data.energy, moon.data.color, moon.data.angle = 0.35, (0.55, 0.62, 1.0), 0.1
moon.rotation_euler = (math.radians(55), 0, math.radians(30))
scene.collection.objects.link(moon)


def lamp(name, kind, loc, energy, colour, size=1.0, aim=None):
    d = bpy.data.lights.new(name, kind)
    d.energy, d.color = energy, colour
    if kind == "AREA":
        d.size = size
    else:
        d.shadow_soft_size = size
    ob = bpy.data.objects.new(name, d)
    ob.location = loc
    scene.collection.objects.link(ob)
    if aim is not None:
        a = empty(name + "aim", loc=aim)
        c = ob.constraints.new("TRACK_TO")
        c.target, c.track_axis, c.up_axis = a, "TRACK_NEGATIVE_Z", "UP_Y"
    return ob


lamp("key", "AREA", (0, -4.5, 4.5), 320, (1.0, 0.9, 0.85), size=4, aim=(0, 0, 1.2))
lamp("stallwarm", "POINT", (0.9, 0.7, 2.4), 220, (1.0, 0.72, 0.45), 0.5)
lamp("rimpink", "POINT", (-2.6, 2.0, 2.8), 200, (1.0, 0.45, 0.6), 0.5)
lamp("backwarm1", "POINT", (-4, 7, 2.6), 450, (1.0, 0.6, 0.35), 1.0)
lamp("backwarm2", "POINT", (4, 7, 2.6), 450, (1.0, 0.6, 0.35), 1.0)
lamp("streetwarm", "POINT", (0, -8, 3.5), 400, (1.0, 0.7, 0.45), 1.0)
lamp("walkin", "POINT", (-0.85, -5.0, 3.0), 150, (1.0, 0.85, 0.7), 0.5)
fire = lamp("fire", "POINT", (WOK[0], WOK[1] - 0.2, WOK[2] + 0.4), 30, (1.0, 0.55, 0.2), 0.2)

world = bpy.data.worlds.new("sky")
world.use_nodes = True
bg = world.node_tree.nodes["Background"]
bg.inputs["Color"].default_value = (0.03, 0.025, 0.06, 1.0)
bg.inputs["Strength"].default_value = 1.0
scene.world = world

# ---------- render settings ----------
scene.render.engine = "CYCLES"
scene.cycles.device = "CPU"
scene.cycles.samples = 10
scene.cycles.use_adaptive_sampling = True
scene.cycles.use_denoising = True
scene.cycles.denoising_prefilter = "FAST"
scene.cycles.max_bounces = 2
scene.cycles.diffuse_bounces = 1
scene.cycles.glossy_bounces = 1
scene.cycles.caustics_reflective = False
scene.cycles.caustics_refractive = False
scene.cycles.transmission_bounces = 0
scene.cycles.volume_bounces = 0
scene.render.use_persistent_data = True
try:
    scene.view_settings.view_transform = "AgX"
    scene.view_settings.look = "AgX - Punchy"
except Exception:
    scene.view_settings.view_transform = "Standard"
scene.render.resolution_x, scene.render.resolution_y = 720, 1280
scene.render.resolution_percentage = 100
scene.render.fps = FPS
try:   # soft glow around lights
    scene.use_nodes = True
    nt = scene.node_tree
    rl, comp = nt.nodes["Render Layers"], nt.nodes["Composite"]
    glare = nt.nodes.new("CompositorNodeGlare")
    glare.glare_type, glare.quality, glare.threshold, glare.size = "FOG_GLOW", "MEDIUM", 0.9, 8
    nt.links.new(rl.outputs["Image"], glare.inputs["Image"])
    nt.links.new(glare.outputs["Image"], comp.inputs["Image"])
except Exception as e:
    print(f"no glow ({e})")

part = int(ARGS[ARGS.index("--part") + 1]) if "--part" in ARGS else 0
parts = int(ARGS[ARGS.index("--parts") + 1]) if "--parts" in ARGS else 1
per = math.ceil(N / parts)
first, last = 1 + part * per, min(N, (part + 1) * per)

# ---------- animate only this part's frames ----------
chef_key = next((k for k, c in CAST.items() if c.get("kind") == "pig"), None)
kid_key = next((k for k in CAST if k != chef_key), None)
for f in range(first, last + 1):
    t = (f - 1) / FPS
    for k in CAST:
        pose(k, t, f)
    pose_folk(t, f)
    fl = flare(t)
    for k, fo in enumerate(FLAMES):   # the stove flame flickers, and jumps up while หมูเชฟ cooks
        h = 0.7 + 0.3 * math.sin(t * 17 + k * 2.1) + 3.2 * fl * (0.8 + 0.2 * math.sin(t * 23 + k))
        fo.scale = (1.0 + 0.6 * fl, 1.0 + 0.6 * fl, h)
        fo.keyframe_insert("scale", frame=f)
    fire.data.energy = 30 + 10 * math.sin(t * 15) + 260 * fl
    fire.data.keyframe_insert("energy", frame=f)
    for ob, (bx, by, bz), off in STEAM:
        q = ((t + off) % 2.0) / 2.0
        ob.location = (bx + 0.1 * math.sin(q * 6 + off * 3), by, bz + q * 0.9)
        s = max(0.001, math.sin(math.pi * q) * (1.0 + 1.2 * fl))
        ob.scale = (s, s, s)
        ob.keyframe_insert("location", frame=f)
        ob.keyframe_insert("scale", frame=f)
    if SERVE is not None and chef_key and kid_key:   # the dish: pops into หมูเชฟ's hands, then goes to น้องต้น
        if t < SERVE:
            loc, s = hand_point(chef_key, t), 0.001
        else:
            a = hand_point(chef_key, t, z=1.24)
            b = hand_point(kid_key, t, reach=0.55, z=1.16)
            q = smooth((t - HAND_OVER) / 0.6) if HAND_OVER is not None else 0.0
            loc = tuple(u + (v - u) * q for u, v in zip(a, b))
            loc = (loc[0], loc[1], loc[2] + 0.25 * math.sin(math.pi * q))
            s = max(0.001, ease_back((t - SERVE) / 0.3))
        dish.location, dish.scale = loc, (s, s, s)
        dish.rotation_euler = (0, 0, t * 0.4)
        for p in ("location", "scale", "rotation_euler"):
            dish.keyframe_insert(p, frame=f)
        for k, ob in enumerate(DISH_STEAM):
            q = ((t + k * 0.5) % 2.0) / 2.0
            ob.location = (0.06 * math.sin(q * 7 + k), 0.06 * math.cos(q * 5 + k), 0.2 + q * 0.6)
            ss = max(0.001, math.sin(math.pi * q))
            ob.scale = (ss, ss, ss)
            ob.keyframe_insert("location", frame=f)
            ob.keyframe_insert("scale", frame=f)
    for sp, hx, hy, z0, delay, speed in SPARKS:
        k = t - (SPARKLE if SPARKLE is not None else 1e9) - delay
        s = 0.001 if k < 0 else max(0.001, ease_back(k / 0.3) * (1 - smooth((k - 2.4) / 0.6)))
        sp.location = (hx + 0.15 * math.sin(t * 2 + hx), hy, z0 + max(0.0, k) * speed)
        sp.rotation_euler = (math.radians(45), math.radians(35), t * 2.0 + hx)
        sp.scale = (s, s, s)
        for p in ("location", "rotation_euler", "scale"):
            sp.keyframe_insert(p, frame=f)
    cpos, tpos, lens, fstop = view(t)
    cam.location, target.location = cpos, tpos
    cam_data.lens, cam_data.dof.aperture_fstop = lens, fstop
    cam.keyframe_insert("location", frame=f)
    target.keyframe_insert("location", frame=f)
    cam_data.keyframe_insert("lens", frame=f)
    cam_data.dof.keyframe_insert("aperture_fstop", frame=f)

scene.frame_start, scene.frame_end = first, last
scene.render.image_settings.file_format = "PNG"
scene.render.image_settings.color_mode = "RGB"
(OUT / "render").mkdir(parents=True, exist_ok=True)
scene.render.filepath = str(OUT / "render" / "f")
print(f"clip has {N} frames ({DUR:.1f} s); this part renders {first}-{last}; {len(bpy.data.objects)} objects")
start = time.time()
if first <= last:
    bpy.ops.render.render(animation=True)
done = max(1, last - first + 1)
print(f"render done in {(time.time() - start) / 60:.1f} min ({(time.time() - start) / done:.2f} s per frame)")

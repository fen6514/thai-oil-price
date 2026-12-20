"""
Builds the neon night town + two blocky characters in Blender and films the story.
Run inside Blender (no window):
  blender -b -noaudio -P finance-report/story_scene.py -- finance-report/story-out --part 0 --parts 16
Reads story-out/timeline.json (made by story_clip.py voice): who talks when (lip-sync),
the camera shot of each line, and the story events (walk in, wave, reset, reveal, hearts).
All our own design. Writes story-out/render/f0001.png, ...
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


def ev(kind):
    return [e["t"] for e in EVENTS if e["type"] == kind]


RESETS = ev("reset")
REVEAL = (ev("reveal") or [None])[0]
HEARTS = (ev("hearts") or [None])[0]
END_T = HEARTS if HEARTS is not None else DUR - 3.0
WALK_D = 6.0     # the player walks in this far (from the spawn pad)

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
rnd = random.Random(TL.get("seed", 5))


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
FLICKER = []    # town neon that flickers when the world resets


def mat(rgb, emit=0.0, flicker=False, rough=0.6):
    key = (tuple(rgb), emit, flicker)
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
            if flicker:
                FLICKER.append((b.inputs["Emission Strength"], emit))
        _mats[key] = m
    return _mats[key]


def finish(name, bm, loc, rgb, parent, rot, emit, flicker=False):
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    ob = bpy.data.objects.new(name, me)
    scene.collection.objects.link(ob)
    ob.data.materials.append(mat(rgb, emit, flicker))
    if parent is not None:
        ob.parent = parent
    ob.location = loc
    ob.rotation_euler = rot
    return ob


def box(name, size, loc, rgb, parent=None, pivot=(0, 0, 0), rot=(0, 0, 0), emit=0.0, flicker=False):
    """Box of size (x, y, z); `pivot` (-0.5..0.5 per side) is the point placed at `loc`."""
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts:
        v.co.x = (v.co.x - pivot[0]) * size[0]
        v.co.y = (v.co.y - pivot[1]) * size[1]
        v.co.z = (v.co.z - pivot[2]) * size[2]
    return finish(name, bm, loc, rgb, parent, rot, emit, flicker)


def cubes(name, items, rgb, loc=(0, 0, 0), parent=None, emit=0.0, flicker=False):
    """Many boxes as ONE object: items = [((cx, cy, cz), (sx, sy, sz)), ...]."""
    bm = bmesh.new()
    for (cx, cy, cz), (sx, sy, sz) in items:
        made = bmesh.ops.create_cube(bm, size=1.0)
        for v in made["verts"]:
            v.co.x, v.co.y, v.co.z = v.co.x * sx + cx, v.co.y * sy + cy, v.co.z * sz + cz
    return finish(name, bm, loc, rgb, parent, (0, 0, 0), emit, flicker)


def cyl(name, r, h, loc, rgb, parent=None, rot=(0, 0, 0), segs=24, emit=0.0, flicker=False):
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=segs, radius1=r, radius2=r, depth=h)
    return finish(name, bm, loc, rgb, parent, rot, emit, flicker)


def ball(name, r, loc, rgb, parent=None, emit=0.0):
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=12, v_segments=8, radius=r)
    return finish(name, bm, loc, rgb, parent, (0, 0, 0), emit)


def empty(name, parent=None, loc=(0, 0, 0)):
    ob = bpy.data.objects.new(name, None)
    scene.collection.objects.link(ob)
    if parent is not None:
        ob.parent = parent
    ob.location = loc
    return ob


HEART = [".XX.XX.", "XXXXXXX", "XXXXXXX", ".XXXXX.", "..XXX..", "...X..."]


def pixel_heart(name, cell, rgb, emit, loc=(0, 0, 0)):
    """Pixel heart standing up, facing -y, bottom centre at its origin."""
    rows = len(HEART)
    items = [(((c - 3) * cell, 0, (rows - 1 - r) * cell + cell / 2), (cell, cell, cell))
             for r, line in enumerate(HEART) for c, ch in enumerate(line) if ch == "X"]
    ob = cubes(name, items, rgb, emit=emit)
    ob.location = loc
    return ob


# ---------- the neon town ----------
NEON = [(255, 70, 190), (60, 220, 255), (170, 90, 255), (255, 210, 70), (90, 255, 170)]
WIN = [(255, 214, 140), (120, 220, 255), (255, 150, 220)]
WALLS = [(40, 32, 70), (30, 30, 58), (56, 36, 80), (34, 44, 72)]

box("ground", (300, 300, 0.2), (0, 0, -0.1), (22, 18, 38))
box("plaza", (18, 48, 0.04), (0, -6, 0.02), (46, 40, 76), )
grid = [((x, -6, 0.045), (0.06, 48, 0.01)) for x in range(-8, 9, 4)]
grid += [((0, y, 0.045), (18, 0.06, 0.01)) for y in range(-28, 17, 4)]
cubes("grid", grid, (60, 200, 255), emit=1.2, flicker=True)


def building(cx, cy, sx, sy, h, nx, ny):
    """A block of flats; (nx, ny) = the way its front faces."""
    box(f"b{cx}_{cy}", (sx, sy, h), (cx, cy, h / 2), rnd.choice(WALLS))
    along_x = ny != 0
    width = sx if along_x else sy
    wins, glow = [], rnd.choice(WIN)
    cols = max(1, int((width - 1.0) / 1.1))
    for r in range(int((h - 1.6) / 1.4)):
        for c in range(cols):
            if rnd.random() < 0.55:
                u = (c - (cols - 1) / 2) * 1.1
                z = 1.4 + r * 1.4
                if along_x:
                    wins.append(((cx + u, cy + ny * (sy / 2 + 0.03), z), (0.55, 0.06, 0.75)))
                else:
                    wins.append(((cx + nx * (sx / 2 + 0.03), cy + u, z), (0.06, 0.55, 0.75)))
    if wins:
        cubes(f"w{cx}_{cy}", wins, glow, emit=2.5, flicker=True)
    neon = rnd.choice(NEON)
    if along_x:   # glowing strip along the roof edge
        box(f"rs{cx}_{cy}", (sx, 0.14, 0.14), (cx, cy + ny * sy / 2, h), neon, emit=5, flicker=True)
    else:
        box(f"rs{cx}_{cy}", (0.14, sy, 0.14), (cx + nx * sx / 2, cy, h), neon, emit=5, flicker=True)
    if rnd.random() < 0.55:   # a neon sign board or our coin sign
        z = rnd.uniform(3.0, max(3.2, h - 2.0))
        col = rnd.choice(NEON)
        if along_x and rnd.random() < 0.35:
            cyl(f"coin{cx}_{cy}", 0.9, 0.2, (cx, cy + ny * (sy / 2 + 0.12), z), (255, 205, 60),
                rot=(math.pi / 2, 0, 0), emit=4, flicker=True)
        elif along_x:
            box(f"sg{cx}_{cy}", (2.2, 0.12, 1.1), (cx, cy + ny * (sy / 2 + 0.1), z), col, emit=4.5, flicker=True)
        else:
            box(f"sg{cx}_{cy}", (0.12, 2.2, 1.1), (cx + nx * (sx / 2 + 0.1), cy, z), col, emit=4.5, flicker=True)


x = -18.0
while x < 18:                       # back row, behind the surprise spot
    w = rnd.uniform(4.2, 6.0)
    building(x + w / 2, 21.0, w, 6, rnd.uniform(7, 15), 0, -1)
    x += w + 0.4
x = -18.0
while x < 18:                       # far row, behind the player as they walk in
    w = rnd.uniform(4.2, 6.0)
    building(x + w / 2, -34.0, w, 6, rnd.uniform(7, 14), 0, 1)
    x += w + 0.4
for side in (-1, 1):                # left and right rows
    y = -30.0
    while y < 17:
        d = rnd.uniform(4.5, 6.5)
        building(side * 12.5, y + d / 2, 5, d, rnd.uniform(6, 13), -side, 0)
        y += d + 0.4

for y in range(-22, 12, 8):        # street lamps
    for s in (-1, 1):
        cyl(f"pole{s}{y}", 0.07, 3.4, (s * 6.2, y, 1.7), (90, 90, 110))
        box(f"lamp{s}{y}", (0.5, 0.5, 0.18), (s * 6.2, y, 3.45), (255, 222, 170), emit=5, flicker=True)
for y in range(-18, 8, 8):         # blocky trees
    for s in (-1, 1):
        cyl(f"trunk{s}{y}", 0.15, 1.3, (s * 7.6, y + 4, 0.65), (90, 64, 50))
        sz = rnd.uniform(1.3, 1.7)
        box(f"leaf{s}{y}", (sz, sz, sz), (s * 7.6, y + 4, 1.3 + sz / 2), (40, 96, 96))
cyl("spawn", 0.75, 0.04, (-0.85, -WALK_D - 0.2, 0.05), (60, 220, 255), emit=4, flicker=True, segs=32)
cyl("spawn2", 0.58, 0.05, (-0.85, -WALK_D - 0.2, 0.06), (30, 40, 70), segs=32)
ball("moon", 6, (-45, 140, 62), (235, 232, 255), emit=2.5)


# ---------- the characters (blocky, our own design; face -y before turning) ----------
def character(key, c):
    skin, top, pants = tuple(c["skin"]), tuple(c["top"]), tuple(c.get("pants", (50, 50, 80)))
    root = empty(key)
    P = {"root": root}
    P["legs"] = []
    for s in (-1, 1):
        leg = box(f"{key}leg{s}", (0.3, 0.32, 0.62), (s * 0.19, 0, 0.62), pants, root, pivot=(0, 0, 0.5))
        box(f"{key}shoe{s}", (0.32, 0.42, 0.12), (0, -0.04, -0.57), (34, 30, 44), leg)
        P["legs"].append(leg)
    box(f"{key}torso", (0.76, 0.44, 0.78), (0, 0, 1.01), top, root)
    if c.get("apron"):
        box(f"{key}apron", (0.56, 0.04, 0.6), (0, -0.235, 0.92), tuple(c["apron"]), root)
        box(f"{key}pocket", (0.22, 0.02, 0.14), (0, -0.258, 0.84), tuple(c.get("clip", (255, 120, 170))), root)
    else:
        cyl(f"{key}badge", 0.12, 0.04, (0, -0.235, 1.12), (255, 205, 60), root, rot=(math.pi / 2, 0, 0))
    P["arms"] = []
    for s in (-1, 1):
        arm = box(f"{key}arm{s}", (0.22, 0.26, 0.56), (s * 0.5, 0, 1.38), top, root, pivot=(0, 0, 0.5))
        box(f"{key}hand{s}", (0.2, 0.24, 0.16), (0, 0, -0.64), skin, arm)
        P["arms"].append(arm)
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
    hair = tuple(c.get("hair", (60, 40, 30)))
    style = c.get("style", "short")
    if style == "cap":
        box(f"{key}hairb", (0.8, 0.3, 0.5), (0, 0.24, 0.42), hair, hp)
        box(f"{key}cap", (0.82, 0.76, 0.2), (0, 0, 0.78), tuple(c.get("cap", (40, 90, 200))), hp)
        box(f"{key}brim", (0.7, 0.34, 0.06), (0, -0.5, 0.7), tuple(c.get("cap", (40, 90, 200))), hp)
    elif style == "long":
        box(f"{key}hairt", (0.84, 0.78, 0.18), (0, 0, 0.8), hair, hp)
        box(f"{key}hairb", (0.84, 0.2, 1.0), (0, 0.33, 0.3), hair, hp)
        box(f"{key}bangs", (0.84, 0.06, 0.16), (0, -0.37, 0.66), hair, hp)
        for s in (-1, 1):
            box(f"{key}side{s}", (0.08, 0.6, 0.78), (s * 0.43, 0, 0.36), hair, hp)
        box(f"{key}clip", (0.14, 0.06, 0.1), (0.26, -0.4, 0.66), tuple(c.get("clip", (255, 110, 170))), hp)
    else:
        box(f"{key}hairt", (0.82, 0.76, 0.16), (0, 0, 0.78), hair, hp)
        box(f"{key}hairb", (0.82, 0.22, 0.44), (0, 0.27, 0.48), hair, hp)
    if c.get("marker"):   # the floating diamond that game NPCs have
        P["marker"] = box(f"{key}marker", (0.22, 0.22, 0.22), (0, 0, 2.6), (255, 220, 70), root,
                          rot=(math.radians(45), math.radians(35), 0), emit=6)
    return P


PARTS = {k: character(k, c) for k, c in CAST.items()}

FOLK = []   # other players walking past in the background (they forget everything at a reset)
for k in range(4):
    c = {"skin": rnd.choice([(238, 192, 152), (214, 160, 120), (246, 210, 180)]),
         "top": rnd.choice([(230, 120, 60), (90, 120, 230), (240, 200, 70), (150, 90, 200), (60, 170, 120)]),
         "pants": rnd.choice([(40, 40, 60), (70, 60, 50), (50, 70, 110)]),
         "hair": rnd.choice([(40, 30, 30), (120, 80, 40), (200, 180, 120)]), "style": "short"}
    FOLK.append((character(f"folk{k}", c), rnd.uniform(-10, 10), 11.0 + k * 1.3,
                 rnd.choice([-1, 1]) * rnd.uniform(1.0, 1.5)))

# ---------- the surprise: a little house, built block by block ----------
HX, HY = 0.0, 6.0
PIECES = []


def piece(ob):
    PIECES.append((ob, tuple(ob.location)))


piece(box("hfloor", (3.8, 3.2, 0.2), (HX, HY, 0.1), (120, 96, 150)))
WOOD = [(214, 170, 226), (236, 196, 240), (196, 154, 218)]
for layer in range(3):
    z = 0.5 + layer * 0.6
    spots = ([(x, HY - 0.9, "f") for x in (-1.2, -0.6, 0.0, 0.6, 1.2)] +
             [(s * 1.2, HY + y, "s") for s in (-1, 1) for y in (-0.3, 0.3)] +
             [(x, HY + 0.9, "b") for x in (1.2, 0.6, 0.0, -0.6, -1.2)])
    for n, (x, y, where) in enumerate(spots):
        if where == "f" and x == 0.0 and layer < 2:
            continue                                      # the door
        window = layer == 1 and ((where == "f" and abs(x) == 0.6) or (where == "s" and y < HY))
        if window:
            piece(box(f"hb{layer}_{n}", (0.58, 0.58, 0.58), (x, y, z), (255, 210, 140), emit=3))
        else:
            piece(box(f"hb{layer}_{n}", (0.58, 0.58, 0.58), (x, y, z), WOOD[(n + layer) % 3]))
piece(box("hdoor", (0.56, 0.06, 1.16), (HX, HY - 1.17, 0.78), (130, 76, 70)))
for k, (w, d, z) in enumerate([(3.8, 3.2, 2.15), (2.8, 2.3, 2.4), (1.8, 1.4, 2.65)]):
    piece(box(f"hroof{k}", (w, d, 0.25), (HX, HY, z), (92, 60, 130)))
for k in range(9):
    x = -1.6 + k * 0.4
    piece(ball(f"bulb{k}", 0.07, (x, HY - 1.66, 2.0), NEON[k % 3], emit=6))
piece(cubes("bench", [((0, 0, 0.45), (1.3, 0.42, 0.1)), ((-0.55, 0, 0.22), (0.1, 0.36, 0.44)),
                      ((0.55, 0, 0.22), (0.1, 0.36, 0.44)), ((0, 0.19, 0.75), (1.3, 0.06, 0.5))],
            (150, 100, 80), loc=(-2.7, HY - 1.4, 0)))
for s in (-1, 1):
    piece(box(f"fbox{s}", (0.5, 0.3, 0.26), (s * 0.78, HY - 1.45, 0.13), (130, 84, 60)))
    piece(cubes(f"flowers{s}", [((dx, 0, 0), (0.12, 0.12, 0.12)) for dx in (-0.15, 0.0, 0.15)],
                (255, 120, 180) if s < 0 else (255, 214, 80), loc=(s * 0.78, HY - 1.45, 0.33)))
piece(pixel_heart("bigheart", 0.13, (255, 80, 170), 6, (HX, HY - 0.55, 2.78)))

if REVEAL is not None:
    after = [ln["start"] for ln in LINES if ln["start"] > REVEAL + 0.1]
    span = clamp(((after[0] if after else END_T) - REVEAL) - 1.0, 2.0, 4.2)
    BUILD = [REVEAL + 0.35 + span * i / len(PIECES) for i in range(len(PIECES))]
else:
    BUILD = [-1.0] * len(PIECES)

# floating hearts at the end
HEART_FX = []
for k in range(12):
    h = pixel_heart(f"fx{k}", 0.06, rnd.choice([(255, 90, 180), (255, 150, 210), (255, 70, 120)]), 6)
    HEART_FX.append((h, rnd.uniform(-2.4, 2.4), rnd.uniform(-1.2, 3.0), rnd.uniform(0.4, 1.6),
                     rnd.uniform(0.0, 1.8), rnd.uniform(0.5, 0.9)))


# ---------- acting (who stands where, faces which way, waves, talks) ----------
def sx(k):
    return CAST[k].get("x", 0.0)


def face_partner(k):
    return (math.pi / 2 - 0.45) if sx(k) < 0 else -(math.pi / 2 - 0.45)


def face_house(k):
    return math.pi if sx(k) < 0 else -math.pi


def near(k):   # the arm nearer the camera
    return -1 if sx(k) < 0 else 1


WALK = {}
for i, ln in enumerate(LINES):
    if "walkin" in ln["tags"]:
        stop = LINES[i + 1]["start"] - 0.35 if i + 1 < len(LINES) else ln["end"] + 0.5
        WALK[ln["who"]] = (0.0, max(1.5, stop))
RESET_WHO = next((ln["who"] for ln in LINES if "reset" in ln["tags"]), None)
HEAD = {k: [(0.0, (math.pi if sx(k) < 0 else -math.pi) if k in WALK else face_partner(k))] for k in CAST}
for k, (w0, w1) in WALK.items():
    HEAD[k].append((w1 - 0.15, face_partner(k)))
GEST = {k: [] for k in CAST}    # (kind, start, stop)
SAD = {k: [] for k in CAST}
for i, ln in enumerate(LINES):
    nxt = LINES[i + 1]["start"] if i + 1 < len(LINES) else END_T
    who = ln["who"]
    if "reveal" in ln["tags"]:
        for k in CAST:
            HEAD[k].append((ln["start"] - 0.1 if k == who else ln["start"] + 0.35, face_house(k)))
        GEST[who].append(("point", ln["start"] + 0.2, ln["start"] + 2.0))
    if "turnback" in ln["tags"]:
        for k in CAST:
            HEAD[k].append((ln["start"] if k == who else nxt, face_partner(k)))
    if "wave" in ln["tags"]:
        GEST[who].append(("wave", ln["start"] - 0.2, ln["start"] + 1.8))
    if "sad" in ln["tags"]:
        SAD[who].append((ln["start"] - 0.2, nxt))
if HEARTS is not None:
    for n, k in enumerate(CAST):
        HEAD[k].append((HEARTS + 0.1 + 0.3 * n, face_house(k)))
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


def weight(spans, t, fade=0.25):
    return max([smooth((t - a) / fade) * smooth((b - t) / fade) for a, b in spans] or [0.0])


def mood(k, t):
    if HEARTS is not None and t >= HEARTS:
        return "smile"
    m = "neutral"
    for i, ln in enumerate(LINES):
        nxt = LINES[i + 1]["start"] if i + 1 < len(LINES) else END_T
        if ln["who"] == k and ln["start"] - 0.1 <= t < nxt:
            m = "sad" if "sad" in ln["tags"] else "smile" if "smile" in ln["tags"] else "neutral"
    if m == "neutral" and REVEAL is not None and t >= REVEAL + 1.5:
        m = "smile"
    return m


def char_pos(k, t):
    if k in WALK:
        w0, w1 = WALK[k]
        q = clamp((t - w0) / (w1 - w0))
        return sx(k), -WALK_D * (1 - q), q < 1
    return sx(k), 0.0, False


def pose(k, t, f):
    P = PARTS[k]
    x, y, walking = char_pos(k, t)
    ph = (WALK_D - abs(y)) / 0.9 * math.pi if walking else 0.0
    P["root"].location = (x, y, 0.05 * abs(math.sin(ph)) if walking else 0.0)
    P["root"].rotation_euler = (0, 0, heading(k, t))
    vis = 1.0
    if k == RESET_WHO:   # this player "logs off" for a moment while the world resets
        for r in RESETS:
            if 0 <= t - r < 0.6 and int((t - r) * 20) % 2 == 0:
                vis = 0.001
    P["root"].scale = (vis, vis, vis)
    sw = weight(SAD[k], t, 0.4)
    for s, leg, arm in zip((-1, 1), P["legs"], P["arms"]):
        leg.rotation_euler = (s * 0.55 * math.sin(ph) if walking else 0.0, 0, 0)
        base = (-s * 0.5 * math.sin(ph) if walking
                else 0.04 * math.sin(t * 1.7 + s + len(k)) - 0.15 * sw)
        rot = [base, 0.0, 0.0]
        for kind, a, b in GEST[k]:
            g = smooth((t - a) / 0.25) * smooth((b - t) / 0.25)
            if g <= 0 or s != near(k):
                continue
            if kind == "wave":
                rot = [base * (1 - g), -s * (2.5 + 0.35 * math.sin(t * 14)) * g, 0.0]
            else:   # point at the surprise
                rot = [base * (1 - g) - 1.9 * g, 0.0, 0.0]
        arm.rotation_euler = rot
    i = f - 1
    lvl = MOUTH.get(k, [])[i] if i < len(MOUTH.get(k, [])) else 0.0
    P["head"].rotation_euler = (0.3 * sw + 0.05 * math.sin(t * 7) * lvl, 0, 0)
    md = mood(k, t)
    mx = 1.35 if md == "smile" else 0.75 if md == "sad" else 1.0
    mz = (0.6 if md == "smile" else 1.0) + 2.4 * lvl
    P["mouth"].scale = (mx, 1, mz)
    blink = ((t + len(k) * 0.9) % 3.3) < 0.13
    ez = 0.12 if blink else (0.75 if md == "sad" else 1.0)
    for eye in P["eyes"]:
        eye.scale = (1, 1, ez)
    objs = [(P["root"], ("location", "rotation_euler", "scale")), (P["head"], ("rotation_euler",)),
            (P["mouth"], ("scale",))] + [(o, ("rotation_euler",)) for o in P["legs"] + P["arms"]] + \
           [(o, ("scale",)) for o in P["eyes"]]
    if "marker" in P:
        P["marker"].location = (0, 0, 2.6 + 0.08 * math.sin(t * 2.5))
        P["marker"].rotation_euler = (math.radians(45), math.radians(35), t * 1.6)
        objs.append((P["marker"], ("location", "rotation_euler")))
    for ob, props in objs:
        for p in props:
            ob.keyframe_insert(p, frame=f)


def pose_folk(t, f):
    last = max([r for r in RESETS if r <= t] or [0.0])
    for P, x0, y0, v in FOLK:
        x = ((x0 + v * (t - last) + 11) % 22) - 11
        ph = t * v * 3.4
        P["root"].location = (x, y0, 0.04 * abs(math.sin(ph)))
        P["root"].rotation_euler = (0, 0, math.pi / 2 if v > 0 else -math.pi / 2)
        P["root"].keyframe_insert("location", frame=f)
        P["root"].keyframe_insert("rotation_euler", frame=f)
        for s, leg, arm in zip((-1, 1), P["legs"], P["arms"]):
            leg.rotation_euler = (s * 0.5 * math.sin(ph), 0, 0)
            arm.rotation_euler = (-s * 0.45 * math.sin(ph), 0, 0)
            leg.keyframe_insert("rotation_euler", frame=f)
            arm.keyframe_insert("rotation_euler", frame=f)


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
        # ahead of the walker, on the side away from everyone else (never inside another character)
        s = -1 if x < 0 else 1
        return (x + s * 1.5, y + 3.4, 1.7), (x, y, 1.3), 35, 5.6
    if name.startswith("close_"):
        x, y, _ = char_pos(name[6:], t)
        s = -1 if x < 0 else 1
        # aim a little below the face so the face sits high and the subtitles stay off it
        return (x - s * (1.55 + 0.15 * p), y - 2.0 + 0.15 * p, 1.85), (x, y, 1.45), 40, 2.0
    if name == "wide":
        return (7 - 2 * p, -13 - 0.6 * p, 7.5), (0, 3, 1.0), 26, 8
    if name == "reveal":
        return (0.0, -3.6 - 1.4 * e, 1.5 + 1.8 * e), (0, HY, 1.6 + 0.3 * e), 30, 8
    if name == "end":
        return (1.6 + 3.2 * e, -4.5 - 6 * e, 1.7 + 4.6 * e), (0, 3, 1.4), 30, 8
    return (0.15 - 0.3 * p, -5.4 + 0.8 * p, 1.95), (0, 0, 1.4), 32, 5.6   # "two": both of them


# ---------- light, sky ----------
moon = bpy.data.objects.new("moonlight", bpy.data.lights.new("moonlight", "SUN"))
moon.data.energy, moon.data.color, moon.data.angle = 0.4, (0.55, 0.6, 1.0), 0.1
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


lamp("key", "AREA", (0, -4.5, 4.5), 320, (1.0, 0.88, 0.92), size=4, aim=(0, 0, 1.2))
lamp("rimpink", "POINT", (2.6, 2.4, 2.6), 260, (1.0, 0.3, 0.7), 0.5)
lamp("rimcyan", "POINT", (-2.6, 2.4, 2.6), 240, (0.3, 0.8, 1.0), 0.5)
lamp("backpink", "POINT", (-6, 16, 5), 700, (1.0, 0.25, 0.75), 1.0)
lamp("backcyan", "POINT", (6, 16, 5), 700, (0.25, 0.8, 1.0), 1.0)
lamp("spawnlight", "POINT", (-0.85, -5.0, 3.2), 160, (0.6, 0.85, 1.0), 0.5)
house_light = lamp("houselight", "POINT", (HX, HY - 2.2, 1.8), 0.0, (1.0, 0.75, 0.5), 0.6)

world = bpy.data.worlds.new("sky")
world.use_nodes = True
bg = world.node_tree.nodes["Background"]
NIGHT, DAWN = (0.02, 0.015, 0.05, 1.0), (0.55, 0.30, 0.40, 1.0)
bg.inputs["Color"].default_value = NIGHT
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
try:   # soft neon glow around bright things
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
FLICK = [0.05, 1.0, 0.2, 0.0, 1.0, 0.1, 0.6]
for f in range(first, last + 1):
    t = (f - 1) / FPS
    for k in CAST:
        pose(k, t, f)
    pose_folk(t, f)
    for (ob, final), tk in zip(PIECES, BUILD):
        if t < tk:
            loc, s = final, 0.001
        else:
            q = clamp((t - tk) / 0.28)
            loc, s = (final[0], final[1], final[2] + 3.0 * (1 - q) ** 2), max(0.001, ease_back(q))
        ob.location, ob.scale = loc, (s, s, s)
        ob.keyframe_insert("location", frame=f)
        ob.keyframe_insert("scale", frame=f)
    for h, hx, hy, z0, delay, speed in HEART_FX:
        k = t - (HEARTS if HEARTS is not None else 1e9) - delay
        s = 0.001 if k < 0 else max(0.001, ease_back(k / 0.3) * (1 - smooth((k - 2.6) / 0.6)))
        h.location = (hx + 0.15 * math.sin(t * 2 + hx), hy, z0 + max(0.0, k) * speed)
        h.rotation_euler = (0, 0, 0.3 * math.sin(t * 1.5 + hy))
        h.scale = (s, s, s)
        for p in ("location", "rotation_euler", "scale"):
            h.keyframe_insert(p, frame=f)
    fl = 1.0
    for r in RESETS:
        if 0 <= t - r < 0.7:
            fl = FLICK[int((t - r) * 12) % len(FLICK)]
    for sock, base in FLICKER:
        sock.default_value = base * fl
        sock.keyframe_insert("default_value", frame=f)
    dawn = smooth((t - END_T) / 3.0) if HEARTS is not None else 0.0
    bg.inputs["Color"].default_value = tuple(a + (b - a) * dawn for a, b in zip(NIGHT, DAWN))
    bg.inputs["Color"].keyframe_insert("default_value", frame=f)
    moon.data.energy = 0.4 + 1.8 * dawn
    moon.data.color = (0.55 + 0.45 * dawn, 0.6 + 0.05 * dawn, 1.0 - 0.45 * dawn)
    moon.data.keyframe_insert("energy", frame=f)
    moon.data.keyframe_insert("color", frame=f)
    house_light.data.energy = 0.0 if REVEAL is None else 140 * smooth((t - BUILD[-1]) / 0.8)
    house_light.data.keyframe_insert("energy", frame=f)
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

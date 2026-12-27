"""
Builds one of six places (night market, floating market, beach, kitchen, rice field, mountain
camp) + blocky หมูเชฟ (chef pig) and a guest in Blender and films the food story. The timeline's
"look" says which place, camera style, cooking station, dish and side to use. Run inside Blender (no window):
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
LOOK = TL.get("look", {})
PLACE, CAM, STATION = LOOK.get("place", "market"), LOOK.get("camera", "classic"), LOOK.get("station", "wok")
SIDE, FLIP, ENTER = LOOK.get("side", 1), LOOK.get("flip", 1), LOOK.get("enter", "front")   # SIDE 1: chef on the right
WALK_D = 6.0 if ENTER == "front" else 4.0
HOME = {"kid": (-0.85 * SIDE, 0.0), "chef": (0.85 * SIDE, 0.3)}   # where each one stands
STALL_Y = 1.25                                       # หมูเชฟ's stall, behind him
WOK = (0.85 * SIDE, 1.12, 1.24)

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
    key = (tuple(rgb), emit, rough)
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


PETS = LOOK.get("channel") == "pets"
HEALTH = LOOK.get("channel") == "health"
BEAUTY = LOOK.get("channel") == "beauty"
if PETS or HEALTH or BEAUTY:       # these channels use the same film set with their own cast, table and places
    exec(compile((Path(__file__).resolve().parent / "pet_parts.py").read_text(encoding="utf-8"), "pet_parts.py", "exec"), globals())
if HEALTH:
    exec(compile((Path(__file__).resolve().parent / "health_parts.py").read_text(encoding="utf-8"), "health_parts.py", "exec"), globals())
if BEAUTY:
    exec(compile((Path(__file__).resolve().parent / "beauty_parts.py").read_text(encoding="utf-8"), "beauty_parts.py", "exec"), globals())

# ---------- the places (each clip is somewhere else) ----------
AWNING = [(220, 60, 60), (40, 150, 90), (250, 170, 40), (60, 120, 220), (230, 90, 160), (150, 90, 210)]
BULBS = [(255, 214, 120), (255, 150, 90), (255, 240, 200), (255, 120, 160)]
WALLS = [(70, 52, 60), (60, 56, 76), (84, 60, 52), (56, 66, 74)]
WOOD, WOOD2 = (150, 104, 68), (120, 82, 54)
# sky colour (linear), its strength, sun strength, sun colour, sun angles (x, z in degrees), front lamp, glow threshold
LIGHT = {
    "clinic": ((0.62, 0.92, 1.0), 0.75, 2.4, (1.0, 0.95, 0.88), (42, -30), 90, 2.6),
    "living": ((1.0, 0.84, 0.6), 0.75, 2.4, (1.0, 0.88, 0.7), (42, 30), 100, 2.6),
    "park": ((0.25, 0.60, 1.0), 0.95, 2.9, (1.0, 0.95, 0.84), (50, 35), 60, 2.6),
    "market": ((0.03, 0.025, 0.06), 1.0, 0.35, (0.55, 0.62, 1.0), (55, 30), 320, 0.9),
    "river": ((0.25, 0.60, 1.0), 1.0, 2.6, (1.0, 0.93, 0.8), (48, 35), 60, 2.6),
    "beach": ((1.0, 0.36, 0.22), 0.8, 2.0, (1.0, 0.6, 0.35), (-72, 20), 420, 1.6),
    "kitchen": ((0.95, 0.88, 0.78), 0.6, 2.0, (1.0, 0.92, 0.8), (42, -30), 90, 2.6),
    "field": ((0.22, 0.55, 1.0), 0.95, 2.9, (1.0, 0.82, 0.55), (58, -40), 60, 2.6),
    "mountain": ((0.035, 0.05, 0.13), 1.0, 0.6, (0.6, 0.7, 1.0), (50, -35), 300, 0.9),
}
EXPOSURE = {"river": 0.7, "beach": 0.5, "kitchen": 0.75, "field": 0.65, "clinic": 1.0, "living": 0.95, "park": 0.8}.get(PLACE, 0.0)    # daytime is brighter
if PETS and PLACE == "beach":      # the food channel's beach is at sunset, the pets' beach is in the daytime
    LIGHT["beach"], EXPOSURE = ((0.25, 0.62, 1.0), 1.0, 2.8, (1.0, 0.94, 0.82), (48, 30), 60, 2.6), 0.7
if HEALTH:
    LIGHT.update(HEALTH_LIGHT)
    EXPOSURE = HEALTH_EXPOSURE.get(PLACE, 0.7)
if BEAUTY:
    LIGHT.update(BEAUTY_LIGHT)
    EXPOSURE = BEAUTY_EXPOSURE.get(PLACE, 0.8)
NIGHT = PLACE in ("market", "mountain")
FOLK_LANES, FOLK_BOATS = [], False    # y positions where people walk past behind the stall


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
            fruit(f"{name}food{k}", (x, y, 1.12))


def fruit(name, loc, n=3):
    m = (n - 1) / 2
    cubes(name, [(((a - m) * 0.14, (b - m) * 0.14, 0), (0.12, 0.12, 0.08)) for a in range(n) for b in range(n)],
          rnd.choice([(250, 180, 70), (120, 200, 90), (240, 110, 80), (250, 230, 200), (190, 70, 160)]), loc=loc)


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


def lights(yy, half=6.4, top=4.6, lanterns=True, emit=6):
    """A string of lights (with lanterns) hanging across the view."""
    if CAM == "diorama" and yy < 0:      # the high camera would look straight through it
        return
    for k in range(17):
        u = -half + k * half / 8
        z = top - 0.7 * (1 - (u / half) ** 2)
        ball(f"bulb{yy}_{k}", 0.08, (u, yy, z), BULBS[k % len(BULBS)], emit=emit)
        if lanterns and k % 4 == 2:
            box(f"lan{yy}_{k}", (0.34, 0.34, 0.44), (u, yy, z - 0.45), (230, 60, 50), emit=emit * 0.37)


def palm(x, y, h=4.5):
    lean = rnd.uniform(-0.1, 0.1)
    for k in range(6):
        box(f"trunk{x}{y}{k}", (0.3, 0.3, h / 6 + 0.02), (x + lean * k * h / 6, y, (k + 0.5) * h / 6),
            (140, 104, 70) if k % 2 else (124, 90, 60))
    top = (x + lean * h, y, h)
    for k in range(7):
        a = k * math.tau / 7 + rnd.uniform(-0.2, 0.2)
        for r, z, s in ((0.6, 0.12, 0.42), (1.25, -0.05, 0.36), (1.8, -0.45, 0.26)):
            box(f"leaf{x}{y}{k}{r}", (0.75, s, 0.07), (top[0] + r * math.cos(a), top[1] + r * math.sin(a), top[2] + z),
                (64, 150, 70) if k % 2 else (84, 172, 80), rot=(0, 0.25 + r * 0.25, a))
    for k in range(3):
        ball(f"coco{x}{y}{k}", 0.15, (top[0] + 0.22 * math.cos(k * 2.1), top[1] + 0.22 * math.sin(k * 2.1), top[2] - 0.15),
             (120, 80, 46))


def tree(x, y, s=1.0, colour=(70, 140, 70)):
    box(f"tt{x}{y}", (0.35 * s, 0.35 * s, 1.6 * s), (x, y, 0.8 * s), WOOD2)
    cubes(f"tl{x}{y}", [((0, 0, 0), (2.0, 2.0, 1.2)), ((0.3, 0.2, 0.9), (1.4, 1.4, 0.9)), ((-0.8, 0.3, -0.1), (1.0, 1.1, 0.8)),
                        ((0.8, -0.4, 0.1), (1.0, 1.0, 0.9))] if s == 1.0 else
          [((0, 0, 0), (2.0 * s, 2.0 * s, 1.2 * s)), ((0.2 * s, 0.2 * s, 0.9 * s), (1.4 * s, 1.4 * s, 0.9 * s))],
          colour, loc=(x, y, 2.1 * s))


def pine(x, y, s=1.0):
    box(f"pt{x}{y}", (0.3 * s, 0.3 * s, 1.0 * s), (x, y, 0.5 * s), WOOD2)
    for k in range(4):
        w = (2.0 - k * 0.45) * s
        box(f"pl{x}{y}{k}", (w, w, 0.75 * s), (x, y, (1.2 + k * 0.72) * s), (36 + k * 6, 86 + k * 8, 66 + k * 6))


def cloud(x, y, z, s=1.0):
    cubes(f"cl{x}{y}", [((0, 0, 0), (5 * s, 2 * s, 1.1 * s)), ((0.6 * s, 0, 0.8 * s), (3 * s, 1.8 * s, 1.0 * s)),
                        ((-2 * s, 0.2, 0.3 * s), (2 * s, 1.6 * s, 0.9 * s))], (252, 252, 255), loc=(x, y, z), emit=0.5)


def hut(name, x, y, turn=0.0, base=0.0, wall=(176, 120, 78), roof=(150, 74, 54), s=1.0):
    """A little Thai wooden house on posts."""
    r = empty(name, loc=(x, y, base))
    r.rotation_euler, r.scale = (0, 0, turn), (s, s, s)
    for dx in (-1.6, 1.6):
        for dy in (-1.2, 1.2):
            box(f"{name}p{dx}{dy}", (0.2, 0.2, 1.8), (dx, dy, 0.3), WOOD2, r)
    box(f"{name}floor", (4.2, 3.4, 0.18), (0, 0, 1.2), WOOD, r)
    box(f"{name}wall", (3.4, 2.6, 2.0), (0, 0.2, 2.25), wall, r)
    box(f"{name}door", (0.8, 0.06, 1.4), (-0.7, -1.12, 1.98), (90, 58, 40), r)
    box(f"{name}win", (0.8, 0.06, 0.7), (0.8, -1.12, 2.4), (255, 224, 160), r, emit=0.6)
    for k in range(5):
        box(f"{name}roof{k}", (4.6 - k * 0.9, 3.8 - k * 0.35, 0.32), (0, 0.1, 3.38 + k * 0.32),
            roof if k % 2 else tuple(int(c * 1.12) for c in roof), r)


def hull(name, parent, colour, length=3.2):
    box(f"{name}h", (length, 0.95, 0.4), (0, 0, 0.2), colour, parent)
    box(f"{name}in", (length - 0.3, 0.75, 0.04), (0, 0, 0.41), WOOD2, parent)
    for s in (-1, 1):
        box(f"{name}e{s}", (0.75, 0.6, 0.3), (s * (length / 2 + 0.2), 0, 0.38), colour, parent, rot=(0, -s * 0.45, 0))


def umbrella(name, x, y, colour, h=2.3, r=1.2, base=0.0):
    cyl(f"{name}pole", 0.035, h, (x, y, base + h / 2), (230, 230, 225), segs=8)
    cyl(f"{name}top", r, 0.45, (x, y, base + h), colour, r2=0.05, segs=12)
    cyl(f"{name}rim", r * 0.62, 0.1, (x, y, base + h + 0.13), (250, 248, 240), r2=r * 0.45, segs=12)


def table_set(tx, ty, top=(230, 230, 225), seat=None):
    cyl(f"tbl{tx}{ty}", 0.5, 0.06, (tx, ty, 0.75), top, segs=20)
    cyl(f"tleg{tx}{ty}", 0.05, 0.72, (tx, ty, 0.37), (150, 150, 160), segs=8)
    for a in (0.6, 3.7):
        cyl(f"stool{tx}{ty}{a}", 0.18, 0.45, (tx + 0.8 * math.cos(a), ty + 0.8 * math.sin(a), 0.22),
            seat or rnd.choice(AWNING), segs=12)


def stars(n, dist=110):
    pts = []
    for _ in range(n):
        a, e = rnd.uniform(0, math.tau), rnd.uniform(0.12, 1.2)
        s = rnd.uniform(0.18, 0.5)
        pts.append(((dist * math.cos(e) * math.cos(a), dist * math.cos(e) * math.sin(a), dist * math.sin(e)), (s, s, s)))
    cubes("stars", pts, (235, 240, 255), emit=5)


def market():
    global FOLK_LANES
    FOLK_LANES = [4.4, 5.3, 6.2]
    box("ground", (300, 300, 0.2), (0, 0, -0.1), (34, 30, 38))
    box("street", (11, 60, 0.03), (0, -6, 0.015), (52, 46, 54))
    for y in range(-34, 16, 3):     # paving lines
        box(f"pave{y}", (11, 0.05, 0.01), (0, y, 0.035), (64, 58, 66))
    x = -8.0
    while x < 8.5:                                      # back row, across the street behind the chef
        stall(f"bk{x}", x, 7.8, -1, rnd.choice(AWNING), w=rnd.uniform(2.2, 2.8))
        x += 3.2
    for s in (-1, 1):                                   # left and right rows
        y = -18.0
        while y < 3:
            stall(f"sd{s}{y}", s * 5.8, y, "x+" if s < 0 else "x-", rnd.choice(AWNING), w=rnd.uniform(2.2, 2.8))
            y += 3.3
    x = -8.0                                            # far end
    while x < 8.5:
        stall(f"fr{x}", x, -24.0, 1, rnd.choice(AWNING), w=rnd.uniform(2.2, 2.8))
        x += 3.2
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
    for yy in (-12.0, -5.5, 4.4):
        lights(yy)
    for tx, ty in ((-3.2, -2.6), (3.4, -3.6), (-3.4, -8.0), (3.0, -9.5)):
        table_set(tx, ty)


def river():
    """A floating market in the morning: a wooden deck, boats full of fruit, houses on posts."""
    global FOLK_LANES, FOLK_BOATS
    FOLK_LANES, FOLK_BOATS = [5.4, 7.2, 9.0], True
    water = box("water", (400, 400, 0.1), (0, 0, -0.5), (58, 128, 118))
    water.data.materials[0] = mat((58, 128, 118), rough=0.12)
    for k in range(70):    # little waves
        box(f"wave{k}", (rnd.uniform(0.8, 2.4), 0.06, 0.03), (rnd.uniform(-22, 22), rnd.choice([-1, 1]) * rnd.uniform(4, 24),
                                                               -0.44), (120, 190, 180))
    for k in range(28):    # deck planks
        y = -10.0 + k * 0.5
        box(f"plank{k}", (11, 0.46, 0.16), (0, y, -0.08), [(166, 118, 78), (152, 106, 70), (176, 128, 86)][k % 3])
    for x in (-5.4, 5.4):
        for y in (-9.8, -6.2, -2.4, 1.2, 3.4):
            box(f"dp{x}{y}", (0.24, 0.24, 1.5), (x, y, 0.1), WOOD2)
    for k, (x, y, turn) in enumerate(((-7.6, -7.5, 1.4), (7.4, -5.0, 1.7), (-7.8, -1.2, 1.6), (7.6, 1.4, 1.5), (-3.0, -13.0, 0.1),
                                      (3.4, -15.0, -0.1), (-6.5, 5.6, 0.3))):
        b = empty(f"boat{k}", loc=(x, y, -0.55))
        b.rotation_euler = (0, 0, turn)
        hull(f"boat{k}", b, rnd.choice([(150, 90, 56), (60, 120, 140), (190, 70, 60), (90, 130, 80)]))
        for u in (-0.9, -0.2, 0.5):
            m = [(((a - 1) * 0.2, (c - 1) * 0.2, (a + c) % 2 * 0.06), (0.18, 0.18, 0.16)) for a in range(3) for c in range(3)]
            cubes(f"load{k}{u}", m, rnd.choice([(250, 180, 60), (120, 200, 80), (240, 100, 70), (200, 70, 150), (250, 225, 120)]),
                  loc=(u, 0, 0.52), parent=b)
        if k % 2 == 0:
            umbrella(f"um{k}", x, y, rnd.choice(AWNING), h=2.0, base=-0.1)
    for k, x in enumerate((-15, -9, -3, 3.4, 9.5, 15.5)):
        hut(f"hb{k}", x, 14.5, base=-0.5, wall=rnd.choice([(176, 120, 78), (120, 160, 150), (200, 150, 96), (150, 100, 84)]),
            roof=rnd.choice([(150, 74, 54), (90, 110, 100), (170, 96, 60)]))
        hut(f"hf{k}", x + 1, -24.0, turn=math.pi, base=-0.5)
    for s in (-1, 1):
        for k, y in enumerate((-16, -9, -2, 6)):
            hut(f"hs{s}{k}", s * 14.5, y, turn=s * math.pi / 2, base=-0.5,
                wall=rnd.choice([(176, 120, 78), (120, 160, 150), (200, 150, 96)]))
    for x, y in ((-11.5, 11.5), (0.2, 19), (12, 11.8), (-11, -19), (10.5, -19), (-6.2, 19), (7, 19)):
        palm(x, y, rnd.uniform(4.5, 6.5))
    for x, y, z in ((-22, 70, 26), (12, 80, 32), (34, 60, 22), (-20, -70, 26), (18, -74, 30)):
        cloud(x, y, z, 2.2)
    for x, y in ((-4.6, -6.5), (4.6, -8.5), (-4.7, 2.2), (4.7, -3.6)):       # flower pots on the deck
        cyl(f"fp{x}", 0.24, 0.4, (x, y, 0.2), (190, 100, 70), segs=12, r2=0.3)
        fruit(f"fl{x}", (x, y, 0.5), 4)
    lights(4.0, top=4.2, emit=1.5)


def beach():
    """A beach at sunset: palms, umbrellas, huts, the sun over the sea."""
    global FOLK_LANES
    FOLK_LANES = [5.0, 6.4]
    box("sand", (300, 160, 0.2), (0, -70.6, -0.1), (226, 190, 140))
    sea = box("sea", (500, 300, 0.1), (0, 159, -0.12), (70, 110, 150))
    sea.data.materials[0] = mat((70, 110, 150), rough=0.18)
    for k in range(3):
        box(f"foam{k}", (300, 0.35 - k * 0.08, 0.05), (0, 9.4 + k * 1.3, -0.04), (250, 240, 235))
    for k in range(40):
        box(f"glint{k}", (rnd.uniform(0.6, 3.0), 0.1, 0.03), (-8 + rnd.uniform(-1, 1) * (3 + k * 0.12), 13 + k * 1.6, -0.05),
            (255, 190, 120), emit=2.5)
    ball("sun", 7.0, (-14, 150, 11), (255, 170, 90), emit=6)
    for k, (x, z, w) in enumerate(((-30, 24, 26), (16, 30, 34), (30, 18, 22), (-6, 38, 30))):
        box(f"sc{k}", (w, 1, 1.6), (x, 150, z), (255, 150, 140), emit=1.0)
    for x, y in ((-5.6, 4.6), (6.0, 6.8), (-7.4, -4.0), (7.2, -5.5), (-6.2, -13), (6.4, -14), (-11, 2), (11.5, 0.5)):
        palm(x, y, rnd.uniform(4.6, 6.4))
    for k, (x, y) in enumerate(((-5.2, -7.8), (5.2, -1.8), (4.8, -10.5), (-8.5, 6.8), (9.0, 4.4))):
        umbrella(f"um{k}", x, y, AWNING[k % len(AWNING)], h=2.2, r=1.3)
        box(f"lounge{k}", (0.7, 1.7, 0.14), (x + 0.5, y, 0.32), (250, 246, 236))
        box(f"loungeb{k}", (0.7, 0.14, 0.7), (x + 0.5, y + 0.8, 0.6), (250, 246, 236), rot=(-0.4, 0, 0))
    for k, x in enumerate((-14, -8, 8, 14)):
        hut(f"h{k}", x, -21, turn=math.pi, wall=(200, 160, 110), roof=(170, 130, 74))
    for k in range(5):
        box(f"surf{k}", (0.5, 0.12, 2.0), (-8.6 + k * 0.62, -10.5, 1.0), AWNING[k], rot=(0.15, 0, 0))
    b = empty("bt", loc=(6.0, 16.0, -0.2))
    b.rotation_euler = (0, 0, 0.35)
    hull("bt", b, (60, 120, 170), 5)
    box("btflag", (0.08, 0.08, 1.6), (2.7, 0, 1.0), (240, 90, 80), b)
    for k in range(26):
        s = rnd.uniform(0.06, 0.14)
        box(f"shell{k}", (s, s, s * 0.6), (rnd.uniform(-5, 5), rnd.uniform(-12, 7), 0.02), rnd.choice([(255, 236, 220), (240, 160, 140)]))
    for x in (-6.4, 6.4):
        for y in (-6.0, 3.6):
            cyl(f"bp{x}{y}", 0.06, 4.6, (x, y, 2.3), (190, 150, 90), segs=8)
    lights(-6.0, emit=5)
    lights(3.6, emit=5)


def kitchen():
    """หมูเชฟ's own kitchen, bright and tidy, with a cat."""
    tiles = {0: [], 1: []}
    for a in range(-7, 7):
        for b in range(-14, 6):
            tiles[(a + b) % 2].append(((a + 0.5, b + 0.5, 0.0), (1, 1, 0.1)))
    cubes("tileA", tiles[0], (236, 226, 208), loc=(0, 0, -0.05))
    cubes("tileB", tiles[1], (206, 140, 116), loc=(0, 0, -0.05))
    box("under", (300, 300, 0.1), (0, 0, -0.3), (190, 200, 180))
    wall = rnd.choice([(150, 200, 190), (246, 206, 130), (240, 176, 160), (160, 190, 226)])
    dark = tuple(int(c * 0.86) for c in wall)
    box("wb", (14.2, 0.2, 5), (0, 5.9, 2.5), wall)
    box("wf", (14.2, 0.2, 5), (0, -14.0, 2.5), wall)
    for s in (-1, 1):
        box(f"ws{s}", (0.2, 20, 5), (s * 7.0, -4, 2.5), dark)
        box(f"wst{s}", (0.24, 20, 1.1), (s * 6.98, -4, 0.55), (250, 246, 236))
    box("wbt", (14.2, 0.24, 1.1), (0, 5.88, 0.55), (250, 246, 236))
    for x in (-3.4, 3.6):      # windows with a garden outside
        box(f"wf{x}", (2.6, 0.12, 2.0), (x, 5.76, 2.9), (250, 250, 246))
        box(f"wg{x}", (2.3, 0.14, 1.7), (x, 5.74, 2.9), (150, 214, 250), emit=1.2)
        box(f"wh{x}", (2.3, 0.15, 0.5), (x, 5.73, 2.3), (110, 190, 100), emit=0.7)
        box(f"wm{x}", (0.1, 0.17, 1.8), (x, 5.72, 2.9), (250, 250, 246))
        for s in (-1, 1):
            box(f"cur{x}{s}", (0.5, 0.16, 2.3), (x + s * 1.35, 5.66, 2.85), (240, 110, 100))
    box("cab", (14, 0.9, 1.0), (0, 5.3, 0.5), (110, 150, 140))
    box("cabt", (14, 1.0, 0.1), (0, 5.3, 1.05), (240, 232, 220))
    for k in range(9):
        fruit(f"kf{k}", (-5.6 + k * 1.4, 5.2, 1.16)) if k % 2 else cyl(
            f"kj{k}", 0.17, 0.42, (-5.6 + k * 1.4, 5.3, 1.31), rnd.choice([(230, 120, 80), (120, 170, 110), (250, 210, 120)]))
    box("fridge", (1.4, 1.2, 3.0), (-6.1, 3.6, 1.5), (226, 90, 84))
    box("fridgeh", (0.06, 0.08, 0.9), (-5.38, 3.2, 1.9), (240, 240, 240))
    for z in (2.0, 2.9):       # shelves on both side walls
        for s in (-1, 1):
            box(f"sh{z}{s}", (0.5, 5.0, 0.1), (s * 6.65, -4.0, z), WOOD)
            for k in range(6):
                cyl(f"jar{z}{s}{k}", 0.17, 0.42, (s * 6.6, -6.0 + k * 0.8, z + 0.27),
                    rnd.choice([(230, 120, 80), (120, 170, 110), (250, 210, 120), (180, 110, 160), (240, 240, 235)]), segs=14)
    box("dt", (2.6, 1.4, 0.12), (4.0, -8.2, 0.9), WOOD)
    for dx in (-1.1, 1.1):
        for dy in (-0.5, 0.5):
            box(f"dl{dx}{dy}", (0.12, 0.12, 0.86), (4.0 + dx, -8.2 + dy, 0.43), WOOD2)
    fruit("dfr", (4.0, -8.2, 1.02), 4)
    for x in (-5.6, 5.8):
        cyl(f"pl{x}", 0.3, 0.6, (x, -1.6 if x > 0 else -10.5, 0.3), (240, 236, 226), segs=14)
        for k in range(7):
            box(f"plf{x}{k}", (0.16, 0.42, 1.0), (x + 0.2 * math.cos(k), (-1.6 if x > 0 else -10.5) + 0.2 * math.sin(k), 1.0),
                (70, 150, 84) if k % 2 else (100, 176, 100), rot=(0.4 * math.sin(k), 0.4 * math.cos(k), k))
    c = empty("cat", loc=(-4.4 * SIDE, 0.6, 0))        # the cat sits and watches
    c.rotation_euler = (0, 0, 0.7 * -SIDE)
    fur = rnd.choice([(240, 160, 80), (90, 90, 104), (244, 240, 232)])
    box("catb", (0.42, 0.5, 0.55), (0, 0.05, 0.28), fur, c)
    box("cath", (0.5, 0.42, 0.42), (0, -0.12, 0.74), fur, c)
    box("catt", (0.1, 0.5, 0.1), (0.2, 0.45, 0.1), fur, c)
    for s in (-1, 1):
        box(f"cate{s}", (0.14, 0.08, 0.16), (s * 0.16, -0.1, 1.0), fur, c, rot=(0, s * 0.3, 0))
        box(f"caty{s}", (0.07, 0.02, 0.1), (s * 0.12, -0.34, 0.78), (30, 40, 30), c)
    box("catn", (0.06, 0.02, 0.04), (0, -0.34, 0.68), (240, 130, 140), c)


def field():
    """Golden rice fields in the morning: a dirt path, a hut, buffalo, hills."""
    global FOLK_LANES
    FOLK_LANES = [5.0]
    box("grass", (400, 400, 0.2), (0, 0, -0.1), (126, 166, 76))
    box("path", (8.4, 60, 0.03), (0, -8, 0.015), (190, 148, 100))
    box("path2", (80, 2.0, 0.03), (0, 5.0, 0.02), (190, 148, 100))
    for tone_, colour in enumerate(((214, 190, 84), (176, 186, 80), (236, 204, 100))):
        tufts = []
        for _ in range(520):
            if rnd.random() < 0.45:
                x, y = rnd.uniform(-30, 30), rnd.uniform(6.6, 34)
            else:
                x, y = rnd.choice([-1, 1]) * rnd.uniform(5.0, 24), rnd.uniform(-26, 3.6)
            h = rnd.uniform(0.5, 0.95)
            tufts.append(((x, y, h / 2), (0.16, 0.16, h)))
        cubes(f"rice{tone_}", tufts, colour)
    for k, (x, y, s) in enumerate(((-46, 90, 26), (-8, 104, 32), (34, 92, 28), (70, 80, 22), (-80, 76, 24), (-40, -90, 26),
                                   (10, -100, 30), (52, -86, 24))):
        cyl(f"hill{k}", s, s * 0.75, (x, y, s * 0.3), [(96, 146, 100), (84, 132, 104), (110, 156, 110)][k % 3], r2=s * 0.12, segs=9)
    hut("fh", -9.5, 9.5, turn=0.3, roof=(190, 160, 90))
    hut("fh2", 10.5, -15, turn=2.6, roof=(190, 160, 90))
    for x, y, s in ((8.5, 11, 1.4), (-14, -6, 1.3), (13, -4, 1.2), (-9, -19, 1.5), (3, 26, 1.6), (17, 18, 1.5)):
        tree(x, y, s, rnd.choice([(84, 150, 70), (70, 136, 74), (112, 160, 70)]))
    for k, (x, y, turn) in enumerate(((5.6, 8.2, 2.2), (-7.2, -9.5, 0.9))):      # buffalo
        b = empty(f"buf{k}", loc=(x, y, 0))
        b.rotation_euler = (0, 0, turn)
        grey = (92, 88, 96)
        box(f"bb{k}", (0.9, 1.8, 0.85), (0, 0, 1.0), grey, b)
        box(f"bh{k}", (0.55, 0.6, 0.55), (0, -1.15, 1.2), grey, b)
        box(f"bs{k}", (0.42, 0.2, 0.3), (0, -1.5, 1.08), (150, 140, 144), b)
        for s in (-1, 1):
            box(f"bn{k}{s}", (0.6, 0.14, 0.14), (s * 0.5, -1.05, 1.55), (60, 54, 56), b, rot=(0, -s * 0.5, 0))
            box(f"be{k}{s}", (0.08, 0.03, 0.1), (s * 0.16, -1.46, 1.32), (20, 16, 20), b)
            for d in (-0.65, 0.65):
                box(f"bl{k}{s}{d}", (0.26, 0.26, 0.6), (s * 0.28, d, 0.3), (78, 74, 82), b)
    r = empty("crow", loc=(-6.4, -1.0, 0))      # scarecrow
    r.rotation_euler = (0, 0, 0.5)
    box("crp", (0.1, 0.1, 2.0), (0, 0, 1.0), WOOD2, r)
    box("cra", (1.6, 0.1, 0.1), (0, 0, 1.5), WOOD2, r)
    box("crs", (0.7, 0.24, 0.7), (0, 0, 1.35), (220, 90, 80), r)
    box("crh", (0.42, 0.4, 0.42), (0, 0, 1.95), (236, 206, 140), r)
    cyl("crhat", 0.5, 0.35, (0, 0, 2.3), (200, 160, 80), r, r2=0.08, segs=12)
    for x, y, z in ((-24, 90, 34), (14, 96, 42), (46, 80, 30), (-30, -80, 32), (22, -90, 40)):
        cloud(x, y, z, 2.4)
    for s in (-1, 1):       # fence and flowers along the path
        for k in range(7):
            box(f"fn{s}{k}", (0.12, 0.12, 0.8), (s * 4.5, -14 + k * 2.4, 0.4), WOOD)
        box(f"fr{s}", (0.07, 14.6, 0.09), (s * 4.5, -6.8, 0.62), WOOD)
        cubes(f"flw{s}", [((s * rnd.uniform(3.6, 4.3), rnd.uniform(-14, 3), 0.14), (0.1, 0.1, 0.22)) for _ in range(40)],
              (240, 110, 150) if s < 0 else (250, 240, 120))


def mountain():
    """A camp in the northern hills at night: tents, a fire, stars and sky lanterns."""
    global FOLK_LANES
    FOLK_LANES = [6.0]
    box("ground", (300, 300, 0.2), (0, 0, -0.1), (52, 76, 62))
    cyl("yard", 6.2, 0.04, (0, -2.0, 0.02), (92, 78, 66), segs=28)
    stars(320)
    ball("moon", 6, (34, 100, 58), (255, 246, 220), emit=4)
    for k, (x, y, s) in enumerate(((-50, 84, 34), (0, 100, 40), (48, 90, 36), (84, 60, 30), (-84, 50, 30), (-50, -84, 34),
                                   (0, -100, 38), (50, -88, 34))):
        cyl(f"mt{k}", s, s * 0.95, (x, y, s * 0.4), [(36, 50, 78), (44, 60, 88), (32, 46, 70)][k % 3], r2=s * 0.06, segs=8)
    for _ in range(38):
        a, r = rnd.uniform(0, math.tau), rnd.uniform(11.5, 27)
        pine(round(r * math.cos(a), 2), round(r * math.sin(a) - 1, 2), rnd.uniform(1.0, 1.9))
    for k, (x, y, colour) in enumerate(((-6.4, 5.8, (240, 140, 60)), (6.6, 6.6, (80, 170, 200)), (-6.8, -8.5, (230, 90, 110)),
                                        (6.6, -9.0, (250, 200, 90)))):    # glowing tents
        t = empty(f"tent{k}", loc=(x, y, 0))
        t.rotation_euler = (0, 0, rnd.uniform(-0.4, 0.4) + (math.pi if y < 0 else 0))
        for r in range(6):
            box(f"tn{k}{r}", (2.6 - r * 0.44, 2.4, 0.32), (0, 0, 0.16 + r * 0.32), colour, t, emit=0.8)
        box(f"td{k}", (0.8, 0.06, 1.1), (0, -1.2, 0.55), (255, 226, 150), t, emit=3)
    for k in range(18):      # paper lanterns floating up
        box(f"kl{k}", (0.5, 0.5, 0.7), (rnd.uniform(-20, 20), rnd.choice([-1, 1]) * rnd.uniform(13, 40), rnd.uniform(6, 22)),
            (255, 176, 80), emit=4)
    for k in range(3):       # camp fire
        box(f"log{k}", (0.9, 0.16, 0.16), (-3.9, -4.6, 0.12), WOOD2, rot=(0, 0, k * 1.05))
        box(f"cf{k}", (0.24, 0.24, 0.7 - k * 0.16), (-3.9 + 0.12 * k, -4.6 - 0.08 * k, 0.4), (255, 150 + 30 * k, 50),
            emit=7, rot=(0, 0, k * 0.6))
    for k, (x, y) in enumerate(((-5.0, -5.4), (-2.9, -5.6), (4.4, -3.2), (4.2, -6.4))):
        cyl(f"st{k}", 0.3, 0.42, (x, y, 0.21), WOOD, segs=12)
    for x in (-5.6, 5.6):
        for y in (-7.0, 3.8):
            cyl(f"lp{x}{y}", 0.06, 4.4, (x, y, 2.2), WOOD, segs=8)
    lights(-7.0, half=5.6, top=4.4)
    lights(3.8, half=5.6, top=4.4, lanterns=False)


globals()["xmas" if PETS and LOOK.get("event") else PLACE]()       # builds the place (a function with the same name)

# ---------- หมูเชฟ's own stall and what is cooking on it ----------
SX = 0.9 * SIDE
CY = STALL_Y + 0.1
if PETS:                     # the vet's exam table (pet_parts.py)
    PESTLE, FLAME_UP = None, 0.0
    FLAMES, STEAM = pet_counter()
elif HEALTH:                 # weights, bottles and a banner (health_parts.py)
    PESTLE, FLAME_UP = None, 0.0
    FLAMES, STEAM = health_corner()
elif BEAUTY:                 # the dressing table (beauty_parts.py)
    PESTLE, FLAME_UP = None, 0.0
    FLAMES, STEAM = beauty_corner()
else:
    SIGN = {"market": (255, 200, 90), "river": (255, 235, 190), "beach": (120, 235, 230), "kitchen": None,
            "field": None, "mountain": (255, 170, 90)}[PLACE]
    if PLACE == "kitchen":       # a kitchen island, no roof
        box("island", (2.7, 0.8, 1.0), (SX, CY, 0.5), (246, 242, 232))
        box("islandt", (2.9, 0.95, 0.09), (SX, CY, 1.04), WOOD)
        for k in range(4):
            box(f"idr{k}", (0.58, 0.03, 0.7), (SX - 0.98 + k * 0.65, CY - 0.41, 0.5), (110, 160, 150))
    elif PLACE in ("beach", "field", "river"):    # bamboo bar with a thatched roof
        for k in range(12):
            cyl(f"bam{k}", 0.115, 1.0, (SX - 1.27 + k * 0.231, CY - 0.34, 0.5), [(206, 170, 100), (190, 154, 88)][k % 2], segs=10)
        box("barb", (2.7, 0.5, 0.98), (SX, CY + 0.1, 0.49), WOOD2)
        box("bart", (2.9, 0.95, 0.09), (SX, CY, 1.04), (222, 184, 120))
        for dx in (-1, 1):
            for dy in (-1, 1):
                cyl(f"bpost{dx}{dy}", 0.05, 2.7, (SX + dx * 1.36, CY + dy * 0.68, 1.35), (190, 150, 86), segs=8)
        for k in range(4):
            box(f"thatch{k}", (3.4 - k * 0.55, 1.95 - k * 0.42, 0.2), (SX, CY, 2.75 + k * 0.19), [(212, 176, 100), (196, 158, 86)][k % 2])
    else:
        stall("chef", SX, CY, -1, (220, 60, 60) if PLACE == "market" else (60, 120, 170), w=2.6, sign=False, goods=False)
    if SIGN:
        lit = 3.5 if NIGHT or PLACE == "beach" else 0.5
        box("chefsign", (1.9, 0.1, 0.55), (SX, CY - (0.85 if NIGHT else 1.02), 3.05), SIGN, emit=lit)
        box("chefsign2", (1.6, 0.11, 0.3), (SX, CY - (0.86 if NIGHT else 1.03), 3.05), (220, 60, 60), emit=lit * 0.4)

    PESTLE = None
    FLAME_UP = {"wok": 2.4, "pot": 0.5, "grill": 0.3, "mortar": 0.0}[STATION]
    if STATION != "mortar":
        box("stove", (0.62, 0.5, 0.12), (WOK[0], WOK[1], 1.13), (50, 50, 56))
    if STATION == "wok":
        cyl("wok", 0.2, 0.15, WOK, (46, 46, 52), r2=0.37, segs=28)
        cyl("wokfood", 0.27, 0.05, (WOK[0], WOK[1], WOK[2] + 0.06), (240, 150, 60), segs=24)
        cyl("handle", 0.03, 0.45, (WOK[0] + 0.5 * SIDE, WOK[1], WOK[2] + 0.05), (90, 60, 40), rot=(0, math.pi / 2, 0), segs=8)
    elif STATION == "pot":       # a big soup pot
        cyl("bigpot", 0.33, 0.4, (WOK[0], WOK[1], 1.39), (196, 200, 210), segs=28)
        cyl("soup", 0.3, 0.03, (WOK[0], WOK[1], 1.585), (236, 120, 50), segs=24)
        for s in (-1, 1):
            box(f"potear{s}", (0.14, 0.12, 0.05), (WOK[0] + s * 0.38, WOK[1], 1.5), (150, 150, 160))
        for k in range(7):
            box(f"soupbit{k}", (0.07, 0.07, 0.04), (WOK[0] + 0.2 * math.cos(k * 0.9), WOK[1] + 0.2 * math.sin(k * 0.9), 1.6),
                [(100, 180, 80), (240, 70, 50), (250, 236, 210)][k % 3])
    elif STATION == "grill":     # charcoal grill with skewers
        box("grill", (0.95, 0.5, 0.2), (WOK[0], WOK[1], 1.24), (56, 54, 60))
        box("coal", (0.85, 0.4, 0.03), (WOK[0], WOK[1], 1.345), (255, 90, 40), emit=1.6)
        for k in range(5):
            x = WOK[0] - 0.34 + k * 0.17
            box(f"stick{k}", (0.025, 0.7, 0.025), (x, WOK[1] - 0.06, 1.4), (226, 190, 130))
            cubes(f"meat{k}", [((0, d, 0), (0.1, 0.11, 0.08)) for d in (-0.13, 0, 0.13)], [(200, 110, 60), (226, 140, 70)][k % 2],
                  loc=(x, WOK[1], 1.42))
    else:                        # clay mortar and wooden pestle
        cyl("mortar", 0.2, 0.42, (WOK[0], WOK[1], 1.29), (176, 104, 70), r2=0.33, segs=26)
        cyl("mfood", 0.27, 0.03, (WOK[0], WOK[1], 1.49), (170, 206, 110), segs=22)
        for k in range(8):
            box(f"mbit{k}", (0.08, 0.06, 0.05), (WOK[0] + 0.17 * math.cos(k * 0.8), WOK[1] + 0.17 * math.sin(k * 0.8), 1.52),
                [(240, 70, 50), (250, 226, 150), (120, 180, 80)][k % 3])
        PESTLE = cyl("pestle", 0.055, 0.75, (WOK[0], WOK[1] - 0.05, 1.8), (200, 156, 100), rot=(-0.12, 0, 0), segs=12)
    FLAMES = [] if STATION == "mortar" else [
        box(f"flame{k}", (0.12, 0.12, 0.16), (WOK[0] + 0.16 * math.cos(k * 1.26), WOK[1] + 0.16 * math.sin(k * 1.26), 1.17),
            (255, 150 + 20 * (k % 3), 40), emit=8, pivot=(0, 0, -0.5)) for k in range(5)]
    STEAM = []
    for src, n in (((WOK[0], WOK[1], {"pot": 1.62, "grill": 1.45}.get(STATION, 1.34)), 0 if STATION == "mortar" else 5),
                   ((SX + 0.85 * SIDE, CY, 1.36), 4)):
        for k in range(n):
            STEAM.append((box(f"steam{src[0]}{k}", (0.08, 0.08, 0.08), src, (240, 240, 245), emit=0.6), src, rnd.uniform(0, 2.0)))
    cyl("pot1", 0.2, 0.3, (SX + 0.85 * SIDE, CY, 1.2), (190, 190, 200))
    cyl("pot2", 0.2, 0.3, (SX - 0.85 * SIDE, CY, 1.2), (200, 70, 60))
    for k in range(4):
        cyl(f"bowlstack{k}", 0.15, 0.06, (SX + 0.5 * SIDE, CY + 0.28, 1.11 + k * 0.065), (250, 250, 245), r2=0.11)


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
    if c.get("skirt"):
        box(f"{key}skirt", (0.84, 0.52, 0.3), (0, 0, 0.6), tuple(c["skirt"]), root)
    if c.get("bag"):
        box(f"{key}bag", (0.56, 0.22, 0.6), (0, 0.32, 1.05), tuple(c["bag"]), root)   # little backpack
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
    hat = c.get("hat", "cap")
    if hat == "cap":
        box(f"{key}cap", (0.82, 0.76, 0.2), (0, 0, 0.78), cap, hp)
        box(f"{key}brim", (0.7, 0.34, 0.06), (0, -0.5, 0.7), cap, hp)
    elif hat == "straw":     # farmer's hat
        cyl(f"{key}straw", 0.72, 0.42, (0, 0, 0.88), cap, hp, r2=0.08, segs=18)
    elif hat in ("long", "bob", "bun", "pony"):      # women's hair
        box(f"{key}hairt", (0.84, 0.8, 0.18), (0, 0.02, 0.78), hair, hp)
        box(f"{key}bang", (0.8, 0.08, 0.14), (0, -0.35, 0.66), hair, hp)
        drop = {"long": 1.0, "bob": 0.66, "bun": 0.42, "pony": 0.42}[hat]
        for s in (-1, 1):
            box(f"{key}lock{s}", (0.09, 0.5, drop), (s * 0.41, 0.06, 0.8 - drop / 2), hair, hp)
            ball(f"{key}erg{s}", 0.04, (s * 0.43, -0.26, 0.16), (240, 196, 100), hp)
        box(f"{key}hairl", (0.84, 0.16, drop + 0.06), (0, 0.38, 0.8 - drop / 2), hair, hp)
        if hat == "bun":
            ball(f"{key}bun", 0.24, (0, 0.12, 1.04), hair, hp)
        elif hat == "pony":
            box(f"{key}tie", (0.2, 0.12, 0.2), (0, 0.5, 0.66), (250, 110, 150), hp)
            box(f"{key}tail", (0.24, 0.2, 0.8), (0, 0.6, 0.28), hair, hp, rot=(0.18, 0, 0))
    else:                    # just hair, combed up
        box(f"{key}hairt", (0.82, 0.76, 0.18), (0, 0.02, 0.78), hair, hp)
        box(f"{key}quiff", (0.6, 0.24, 0.2), (0.08, -0.3, 0.9), hair, hp, rot=(0.25, 0, 0))
    if c.get("moustache"):
        box(f"{key}mst", (0.34, 0.05, 0.08), (0, -0.375, 0.27), hair, hp)
    if c.get("glasses"):
        for s in (-1, 1):
            box(f"{key}gl{s}", (0.24, 0.02, 0.05), (s * 0.17, -0.39, 0.51), (30, 30, 36), hp)
            box(f"{key}gm{s}", (0.24, 0.02, 0.04), (s * 0.17, -0.39, 0.3), (30, 30, 36), hp)
            box(f"{key}gs{s}", (0.04, 0.02, 0.24), (s * 0.29, -0.39, 0.4), (30, 30, 36), hp)
        box(f"{key}gb", (0.1, 0.02, 0.04), (0, -0.39, 0.42), (30, 30, 36), hp)
    return P


def robot(key, c):
    """A small friendly robot guest."""
    body, trim, grey = tuple(c["top"]), tuple(c["cap"]), (208, 214, 222)
    root = empty(key)
    P = {"root": root, "legs": [], "arms": [], "eyes": []}
    for s in (-1, 1):
        leg = box(f"{key}leg{s}", (0.2, 0.22, 0.6), (s * 0.2, 0, 0.62), grey, root, pivot=(0, 0, 0.5))
        box(f"{key}shoe{s}", (0.34, 0.44, 0.14), (0, -0.04, -0.55), body, leg)
        P["legs"].append(leg)
    box(f"{key}torso", (0.8, 0.54, 0.76), (0, 0, 1.0), body, root)
    box(f"{key}panel", (0.46, 0.03, 0.34), (0, -0.28, 1.05), (40, 56, 70), root)
    for k in range(3):
        box(f"{key}led{k}", (0.09, 0.02, 0.09), (-0.14 + k * 0.14, -0.3, 1.08), [(255, 110, 90), (255, 220, 90), (120, 255, 150)][k],
            root, emit=2.5)
    for s in (-1, 1):
        arm = box(f"{key}arm{s}", (0.17, 0.19, 0.56), (s * 0.5, 0, 1.36), grey, root, pivot=(0, 0, 0.5))
        box(f"{key}hand{s}", (0.24, 0.26, 0.18), (0, 0, -0.64), trim, arm)
        P["arms"].append(arm)
    hp = empty(f"{key}neck", root, (0, 0, 1.42))
    P["head"] = hp
    box(f"{key}head", (0.86, 0.7, 0.68), (0, 0, 0.38), body, hp)
    box(f"{key}face", (0.7, 0.03, 0.48), (0, -0.355, 0.38), (34, 46, 60), hp)
    for s in (-1, 1):
        P["eyes"].append(box(f"{key}eye{s}", (0.13, 0.03, 0.17), (s * 0.18, -0.375, 0.46), (130, 250, 240), hp, emit=2.5))
        cyl(f"{key}ear{s}", 0.14, 0.1, (s * 0.47, 0, 0.4), trim, hp, rot=(0, math.pi / 2, 0), segs=14)
    P["mouth"] = box(f"{key}mouth", (0.22, 0.03, 0.05), (0, -0.375, 0.24), (130, 250, 240), hp, emit=2.5)
    box(f"{key}ant", (0.05, 0.05, 0.26), (0, 0, 0.84), grey, hp)
    ball(f"{key}antb", 0.09, (0, 0, 1.0), trim, hp, emit=2)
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


PARTS = {k: chef_pig(k) if c.get("kind") == "pig" else pig_vet(k) if c.get("kind") == "pigvet" else coach_pig(k) if c.get("kind") == "pigcoach" else style_pig(k) if c.get("kind") == "pigstyle" else robot(k, c) if c.get("kind") == "robot" else human(k, c)
         for k, c in CAST.items()}
for k, c in CAST.items():
    PARTS[k]["root"].scale = (c.get("scale", 1.0),) * 3

FOLK = []   # shoppers walking past behind หมูเชฟ's stall


def folk_char(key):
    c = {"skin": rnd.choice([(238, 192, 152), (214, 160, 120), (246, 210, 180)]),
         "top": rnd.choice([(230, 120, 60), (90, 120, 230), (240, 200, 70), (150, 90, 200), (60, 170, 120)]),
         "pants": rnd.choice([(40, 40, 60), (70, 60, 50), (50, 70, 110)]),
         "hair": rnd.choice([(40, 30, 30), (120, 80, 40)]), "cap": rnd.choice(AWNING),
         "hat": rnd.choice(["cap", "none"])}
    if PLACE in ("river", "field"):
        c["hat"], c["cap"] = "straw", (226, 190, 110)
    P = human(key, c)
    if FOLK_BOATS:       # people paddle past instead of walking
        hull(key + "bt", empty(key + "hull", P["root"], (0, 0, 0.0)), rnd.choice([(150, 90, 56), (60, 120, 140), (190, 70, 60)]))
        bpy.data.objects[key + "hull"].rotation_euler = (0, 0, math.pi / 2)
    return P


for k in range(2 * len(FOLK_LANES)):
    FOLK.append((folk_char(f"folk{k}"), -10 + k * 20 / max(1, 2 * len(FOLK_LANES)) + rnd.uniform(-1, 1),
                 FOLK_LANES[k % len(FOLK_LANES)], (1 if k % len(FOLK_LANES) % 2 else -1) * rnd.uniform(0.9, 1.2)))

# the dish หมูเชฟ serves at the end
dish = empty("dish")
DISH = LOOK.get("dish", {"kind": "bowl", "food": [250, 160, 60], "bits": [90, 180, 80]})
food_c, bits_c, HOT = tuple(DISH["food"]), tuple(DISH["bits"]), DISH["kind"] in ("bowl", "plate")
if PETS:
    HOT = False
    treat(DISH["kind"], dish)
elif HEALTH:
    HOT = False
    health_treat(DISH["kind"], dish)
elif BEAUTY:
    HOT = False
    beauty_treat(DISH["kind"], dish)
elif DISH["kind"] == "glass":
    cyl("dishglass", 0.13, 0.36, (0, 0, 0.18), food_c, dish, r2=0.16, segs=20)
    cyl("dishfoam", 0.16, 0.07, (0, 0, 0.39), bits_c, dish, segs=20)
    cyl("dishstraw", 0.02, 0.4, (0.05, 0, 0.5), (230, 60, 80), dish, rot=(0, 0.25, 0), segs=8)
elif DISH["kind"] == "fruit":      # a leaf with a pile of fruit
    box("dishleaf", (0.6, 0.42, 0.03), (0, 0, 0.05), (70, 150, 76), dish)
    for k in range(9):
        box(f"dishbit{k}", (0.13, 0.13, 0.12), (0.15 * (k % 3 - 1), 0.12 * (k // 3 - 1), 0.12 + 0.05 * (k % 2)),
            bits_c if k % 3 == 1 else food_c, dish, rot=(0, 0, k * 0.5))
else:
    if DISH["kind"] == "bowl":
        cyl("dishbowl", 0.15, 0.14, (0, 0, 0.07), (250, 250, 245), dish, r2=0.22, segs=24)
        cyl("dishfood", 0.19, 0.05, (0, 0, 0.14), food_c, dish, segs=24)
    else:
        cyl("dishplate", 0.2, 0.05, (0, 0, 0.04), (250, 250, 245), dish, r2=0.3, segs=26)
        cyl("dishfood", 0.2, 0.14, (0, 0, 0.12), food_c, dish, r2=0.1, segs=18)
    for k in range(6):
        box(f"dishbit{k}", (0.07, 0.07, 0.05), (0.13 * math.cos(k * 1.05), 0.13 * math.sin(k * 1.05), 0.18),
            bits_c if k % 2 else (230, 60, 50), dish)
PETS_ON_SET = make_pets() if PETS else ()
if PETS and LOOK.get("event"):
    dress_up()
if HEALTH or BEAUTY:
    make_gear()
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
HEAD = {k: [(0.0, face_partner(k) if k not in WALK else face_stall(k) if ENTER == "front" else -near(k) * math.pi / 2)]
        for k in CAST}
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
        early = ln["start"] - 0.4       # already facing the stove when the camera cuts there
        HEAD[who] = [h for h in HEAD[who] if not early <= h[0] <= ln["start"]] + [(early, face_stall(who))]
        HEAD[who].append((ln["end"] + 0.1, face_partner(who)))
        for arm_side in (1, -1):
            GEST[who].append(("pound" if STATION == "mortar" and arm_side == SIDE else "stir", ln["start"] + 0.3, ln["end"],
                              arm_side))
        COOK.append((ln["start"] + 0.5, ln["end"]))
    if "tocam" in ln["tags"]:                  # speaks to the viewers
        HEAD[who].append((ln["start"] - 0.1, 0.25 * near(who) * -1))
        HEAD[who].append((ln["end"] + 0.1, face_partner(who)))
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
        if ENTER == "side":
            return hx + near(k) * WALK_D * (1 - q), hy - 0.4 * (1 - q), q < 1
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
    ph = (WALK_D - math.dist((x, y), HOME.get(k, (x, y)))) / 0.9 * math.pi if walking else 0.0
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
            elif kind == "pound":
                rot = [base * (1 - g) + (-1.55 + 0.3 * math.sin(t * 15)) * g, 0.0, 0.0]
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
    if HEALTH or BEAUTY:     # doing something together (health_parts.py / beauty_parts.py)
        objs += move_pose(k, t, P)
    for ob, props in objs:
        for p in props:
            ob.keyframe_insert(p, frame=f)


def pose_folk(t, f):
    for P, x0, y0, v in FOLK:
        x = ((x0 + v * t + 12) % 24) - 12
        ph = t * abs(v) * 3.4
        P["root"].location = (x, y0, -0.55 + 0.04 * math.sin(t * 1.5 + x0) if FOLK_BOATS else 0.04 * abs(math.sin(ph)))
        if FOLK_BOATS:
            ph = 0.0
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


def around(cx, cy, r, deg, z):
    """A camera position on a circle: 0 degrees = straight in front, + = to the right."""
    a = math.radians(deg)
    return (cx + r * math.sin(a), cy - r * math.cos(a), z)


def view(t):
    """Where the camera is, what it looks at, zoom and focus - in this clip's camera style (CAM)."""
    name, p = shot_at(t)
    e, F = smooth(p), FLIP
    kind = name.split("_")[0]
    if kind in ("follow", "close"):
        x, y, _ = char_pos(name.split("_")[1], t)
        s = -1 if x < 0 else 1
    if kind == "follow" and ENTER == "side":     # the guest walks in from the side
        if CAM == "orbit":
            return (x - s * 0.6, y - 3.7, 1.5), (x - s * 0.3, y, 1.3), 34, 4.0
        if CAM == "hero":
            return (x + s * 2.7, y - 1.1, 0.95), (x - s * 1.2, y + 0.2, 1.5), 28, 4.0
        if CAM == "diorama":
            return (x - s * 2.6, y - 4.6, 4.8), (x - s * 0.4, y, 1.0), 38, 2.8
        return (x - s * 3.2, y - 1.7, 1.7), (x, y, 1.35), 34, 4.0
    if kind == "follow":
        if CAM == "orbit":
            return (x + s * (3.0 - 0.6 * p), y + 1.4 - 2.6 * e, 1.5), (x, y, 1.3), 32, 4.0
        if CAM == "hero":                        # behind the guest, the stall ahead
            return (x + s * 0.95, y - 2.7, 1.0), (x - s * 0.3, y + 1.6, 1.5), 27, 4.0
        if CAM == "diorama":
            return (x + s * 1.6, y + 4.2, 5.0), (x, y, 1.0), 38, 2.8
        return (x + s * 1.5, y + 3.4, 1.7), (x, y, 1.3), 35, 5.6
    if kind == "close":
        up = 1.62 * CAST[name.split("_")[1]].get("scale", 1.0)      # keeps the eyes below the fact card
        if CAM == "orbit":
            return around(x, y, 2.55, -s * (52 - 34 * e), 1.75), (x, y, up), 34, 2.0
        if CAM == "hero":
            return (x - s * (1.0 - 0.2 * p), y - 2.25 + 0.2 * p, 1.0), (x, y, 1.58), 32, 2.4
        if CAM == "diorama":
            return (x - s * 1.5, y - 2.6 + 0.2 * p, 3.1), (x, y, 1.42), 44, 1.6
        return (x - s * (1.55 + 0.15 * p), y - 2.0 + 0.15 * p, 1.85), (x, y, up), 36, 2.0
    if kind == "pet":
        return pet_view(p)
    if kind == "move":
        return move_view(name, p)
    wx = WOK[0]
    if name == "cook":
        if CAM == "orbit":                       # swings round behind the counter
            return (wx + SIDE * (1.5 - 1.0 * e), 2.9 + 0.3 * e, 1.85), (wx, 0.5, 1.55), 31, 3.2
        if CAM == "hero":                        # low, over the flames
            return (wx - SIDE * (0.75 - 0.3 * p), 3.5, 1.65), (wx, 0.3, 1.72), 32, 4.0
        if CAM == "diorama":                     # looking down into the pan
            return (wx - SIDE * (1.1 - 0.3 * p), 3.25, 2.75), (wx, 0.6, 1.4), 33, 2.4
        return (wx - SIDE * (0.4 - 0.25 * p), 3.5, 2.3), (wx, 0.3, 1.5), 34, 4.0   # from behind the counter
    if name == "serve":
        if CAM == "orbit":
            return around(0, 0.1, 3.7, F * (40 - 34 * e), 1.6), (0, 0.1, 1.3), 31, 3.2
        if CAM == "hero":
            return (F * 0.3, -3.5 + 0.3 * e, 0.7), (0, 0.1, 1.42), 29, 3.2
        if CAM == "diorama":
            return (F * 0.5, -3.7 + 0.3 * e, 4.2), (0, 0.1, 1.15), 34, 2.0
        return (F * 0.2, -3.7 + 0.4 * e, 1.35), (0, 0.1, 1.3), 32, 4.0
    if name == "wide":                           # shows the whole place
        if CAM == "orbit":
            return around(0, 0.5, 8.2 - 2.0 * e, F * (34 - 40 * e), 2.6 - 0.5 * e), (0, 0.6, 1.5), 28, 8
        if CAM == "hero":
            return (F * (1.6 - 1.0 * e), -8.4 + 2.6 * e, 0.6 + 0.2 * e), (0, 0.6, 1.8), 25, 8
        if CAM == "diorama":
            return (F * (4.6 - 1.6 * e), -10.5 + 2.6 * e, 9.6 - 2.6 * e), (0, 0.4, 0.8), 46, 1.8
        return (F * 0.8, -9.0 + 2.8 * e, 3.2 - 1.0 * e), (0, 0.6, 1.5), 30, 8
    if name == "end":
        if CAM == "orbit":
            return around(0, 0.3, 5.0 + 2.4 * e, F * (-18 + 50 * e), 1.8 + 1.8 * e), (0, 0.6, 1.4), 30, 8
        if CAM == "hero":
            return (F * 0.4, -4.3 - 5.0 * e, 0.6 + 0.7 * e), (0, 0.8, 1.5 + 0.7 * e), 27, 8
        if CAM == "diorama":
            return (F * (2.8 + 2.0 * e), -7 - 4.5 * e, 6.0 + 4.0 * e), (0, 0.6, 1.0), 48, 2.0
        return (F * (1.6 + 3.2 * e), -4.5 - 6 * e, 1.7 + 4.6 * e), (0, 2.0, 1.4), 30, 8
    if CAM == "orbit":                           # "two": both of them
        return around(0, 0.15, 5.5 - 0.4 * p, F * (30 - 48 * p), 1.75), (0, 0.15, 1.4), 32, 5.6
    if CAM == "hero":
        return (F * (0.9 - 0.7 * p), -4.5 + 0.3 * p, 0.75), (0, 0.15, 1.55), 27, 5.6
    if CAM == "diorama":
        return (F * (3.2 - 0.7 * p), -7.2 + 0.5 * p, 5.6), (0, 0.25, 1.05), 54, 1.8
    return (F * (0.15 - 0.3 * p), -5.4 + 0.8 * p, 1.95), (0, 0.15, 1.4), 32, 5.6


# ---------- light, sky ----------
sky, sky_power, sun_power, sun_colour, (sun_x, sun_z), key_power, GLOW = LIGHT[PLACE]
moon = bpy.data.objects.new("sunlight", bpy.data.lights.new("sunlight", "SUN"))
moon.data.energy, moon.data.color, moon.data.angle = sun_power, sun_colour, 0.1
moon.rotation_euler = (math.radians(sun_x), 0, math.radians(sun_z))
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


lamp("key", "AREA", (0, -4.5, 4.5), key_power, (1.0, 0.9, 0.85), size=4, aim=(0, 0, 1.2))
kx = HOME["kid"][0]
if NIGHT or PLACE == "beach":
    lamp("stallwarm", "POINT", (SX, 0.7, 2.4), 110 if NIGHT else 90, (1.0, 0.72, 0.45), 0.5)
    lamp("walkin", "POINT", (kx, -5.0, 3.0), 150, (1.0, 0.85, 0.7), 0.5)
    lamp("rim", "POINT", (kx * 3, 2.0, 2.8), 200, (1.0, 0.45, 0.6) if PLACE != "mountain" else (0.5, 0.65, 1.0), 0.5)
if PLACE == "market":
    lamp("backwarm1", "POINT", (-4, 7, 2.6), 450, (1.0, 0.6, 0.35), 1.0)
    lamp("backwarm2", "POINT", (4, 7, 2.6), 450, (1.0, 0.6, 0.35), 1.0)
    lamp("streetwarm", "POINT", (0, -8, 3.5), 400, (1.0, 0.7, 0.45), 1.0)
elif PLACE == "mountain":
    lamp("campfire", "POINT", (-3.9, -4.6, 1.2), 260, (1.0, 0.5, 0.2), 0.4)
    lamp("tents1", "POINT", (-4.5, 4.6, 1.6), 200, (1.0, 0.6, 0.3), 0.6)
    lamp("tents2", "POINT", (4.8, 5.2, 1.6), 200, (0.5, 0.8, 1.0), 0.6)
elif not NIGHT:     # daylight: soft light under the roof so faces at the stove aren't dark
    lamp("bounce", "AREA", (SX, 3.6, 2.2), 70, (1.0, 0.92, 0.82), size=2.5, aim=(WOK[0], 0.3, 1.5))
fire = lamp("fire", "POINT", (WOK[0], WOK[1] - 0.2, WOK[2] + 0.4), 30, (1.0, 0.55, 0.2), 0.2)

world = bpy.data.worlds.new("sky")
world.use_nodes = True
bg = world.node_tree.nodes["Background"]
bg.inputs["Color"].default_value = (*sky, 1.0)
bg.inputs["Strength"].default_value = sky_power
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
scene.view_settings.exposure = EXPOSURE
scene.render.resolution_x, scene.render.resolution_y = 720, 1280
scene.render.resolution_percentage = 100
scene.render.fps = FPS
try:   # soft glow around lights
    scene.use_nodes = True
    nt = scene.node_tree
    rl, comp = nt.nodes["Render Layers"], nt.nodes["Composite"]
    glare = nt.nodes.new("CompositorNodeGlare")
    glare.glare_type, glare.quality, glare.threshold, glare.size = "FOG_GLOW", "MEDIUM", GLOW, 8
    nt.links.new(rl.outputs["Image"], glare.inputs["Image"])
    nt.links.new(glare.outputs["Image"], comp.inputs["Image"])
except Exception as e:
    print(f"no glow ({e})")

part = int(ARGS[ARGS.index("--part") + 1]) if "--part" in ARGS else 0
parts = int(ARGS[ARGS.index("--parts") + 1]) if "--parts" in ARGS else 1
per = math.ceil(N / parts)
FRAMES = list(range(1 + part * per, min(N, (part + 1) * per) + 1))
if "--stills" in ARGS:     # looks test: only a few frames, spread over the clip
    count = int(ARGS[ARGS.index("--stills") + 1])
    FRAMES = sorted({min(N, 1 + int(N * (k + 0.5) / count)) for k in range(count)})

# ---------- animate only this part's frames ----------
chef_key = next((k for k, c in CAST.items() if c.get("kind") in ("pig", "pigvet", "pigcoach", "pigstyle")), None)
kid_key = next((k for k in CAST if k != chef_key), None)
for f in FRAMES:
    t = (f - 1) / FPS
    for k in CAST:
        pose(k, t, f)
    pose_folk(t, f)
    if PETS:
        pose_pets(t, f)
    fl = flare(t)
    for k, fo in enumerate(FLAMES):   # the stove flame flickers, and jumps up while หมูเชฟ cooks
        h = 0.7 + 0.3 * math.sin(t * 17 + k * 2.1) + FLAME_UP * fl * (0.8 + 0.2 * math.sin(t * 23 + k))
        fo.scale = (1.0 + 0.6 * fl, 1.0 + 0.6 * fl, h)
        fo.keyframe_insert("scale", frame=f)
    fire.data.energy = (12 if STATION == "grill" else 24) + 8 * math.sin(t * 15) + 80 * FLAME_UP * fl
    if PETS or HEALTH or BEAUTY:
        fire.data.energy = 0.0
    fire.data.keyframe_insert("energy", frame=f)
    for ob, (bx, by, bz), off in STEAM:
        q = ((t + off) % 2.0) / 2.0
        # blows away to the outside, so it never covers หมูเชฟ's face
        ob.location = (bx + SIDE * 0.75 * q + 0.06 * math.sin(q * 6 + off * 3), by, bz + q * 0.7)
        s = max(0.001, math.sin(math.pi * q) * (1.0 + 0.5 * fl))
        ob.scale = (s, s, s)
        ob.keyframe_insert("location", frame=f)
        ob.keyframe_insert("scale", frame=f)
    if PESTLE is not None:
        PESTLE.location.z = 1.86 + (0.16 * math.sin(t * 15) if any(a <= t <= b for a, b in COOK) else 0.0)
        PESTLE.keyframe_insert("location", frame=f)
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
            ss = max(0.001, math.sin(math.pi * q)) if HOT else 0.001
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

scene.frame_start, scene.frame_end = (FRAMES[0], FRAMES[-1]) if FRAMES else (1, 1)
scene.render.image_settings.file_format = "PNG"
scene.render.image_settings.color_mode = "RGB"
(OUT / "render").mkdir(parents=True, exist_ok=True)
scene.render.filepath = str(OUT / "render" / "f")
print(f"clip has {N} frames ({DUR:.1f} s); look: {PLACE}/{CAM}/{STATION}; this part films {len(FRAMES)}; {len(bpy.data.objects)} objects")
start = time.time()
if "--stills" in ARGS:
    for f in FRAMES:
        scene.frame_set(f)
        scene.render.filepath = str(OUT / "render" / f"f{f:04d}.png")
        bpy.ops.render.render(write_still=True)
elif FRAMES:
    bpy.ops.render.render(animation=True)
done = max(1, len(FRAMES))
print(f"render done in {(time.time() - start) / 60:.1f} min ({(time.time() - start) / done:.2f} s per frame)")

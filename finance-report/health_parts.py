# Extra parts for the HEALTH channel. food_scene.py loads this file into itself (exec, right after
# pet_parts.py, whose room() and pot_plant() are used here too) when the look says channel = "health".
# Contains: 4 more places, โค้ชหมู (pig coach), the training corner, treats, and the exercises.

LIME, NAVY, ORANGE = (170, 220, 70), (44, 66, 120), (250, 130, 50)
HEALTH_LIGHT = {     # same meaning as LIGHT in food_scene.py; everything here is in the daytime
    "gym": ((0.72, 0.86, 1.0), 0.75, 2.4, (1.0, 0.95, 0.88), (42, -30), 95, 2.6),
    "studio": ((1.0, 0.88, 0.7), 0.75, 2.4, (1.0, 0.9, 0.76), (42, 30), 95, 2.6),
    "track": ((0.25, 0.60, 1.0), 0.95, 2.9, (1.0, 0.95, 0.84), (50, 35), 60, 2.6),
    "rooftop": ((0.32, 0.62, 1.0), 0.95, 2.8, (1.0, 0.9, 0.74), (54, -35), 60, 2.6),
    "beach": ((0.25, 0.62, 1.0), 1.0, 2.8, (1.0, 0.94, 0.82), (48, 30), 60, 2.6),
}
HEALTH_EXPOSURE = {"gym": 0.95, "studio": 0.95, "track": 0.75, "rooftop": 0.75, "beach": 0.7, "field": 0.65}


# ---------- places ----------
def dumbbell(name, loc, colour, parent=None, s=1.0, rot=(0, 0, 0)):
    d = empty(name, parent, loc)
    d.rotation_euler, d.scale = rot, (s, s, s)
    cyl(f"{name}h", 0.03, 0.3, (0, 0, 0), (200, 204, 212), d, rot=(0, math.pi / 2, 0), segs=8)
    for k in (-1, 1):
        cyl(f"{name}w{k}", 0.11, 0.1, (k * 0.16, 0, 0), colour, d, rot=(0, math.pi / 2, 0), segs=8)
    return d


def gym():
    """A bright gym: mirrors, a dumbbell rack, treadmills, a punching bag."""
    room(rnd.choice([(214, 226, 240), (250, 226, 190), (206, 232, 214)]), (92, 100, 116), (104, 112, 130), windows=(-4.2, 4.4),
         curtain=rnd.choice([ORANGE, LIME, (80, 150, 230)]))
    box("mirf", (3.9, 0.1, 2.5), (0.1, 5.76, 2.3), (240, 240, 244))
    mir = box("mir", (3.6, 0.12, 2.2), (0.1, 5.74, 2.3), (176, 206, 226))
    mir.data.materials[0] = mat((176, 206, 226), rough=0.15)
    for r in range(2):               # rack along the back wall
        box(f"rk{r}", (4.6, 0.5, 0.08), (0.1, 5.2, 0.4 + r * 0.5), (60, 66, 80))
        for k in range(8):
            dumbbell(f"rd{r}{k}", (-1.9 + k * 0.57, 5.15, 0.56 + r * 0.5), [(230, 80, 80), LIME, (70, 150, 230), ORANGE][(k + r) % 4],
                     rot=(0, 0, math.pi / 2))
    for s in (-1, 1):
        for k, y in enumerate((2.2, -2.6, -6.2)):       # treadmills, looking into the room
            t = empty(f"tm{s}{k}", loc=(s * 5.5, y, 0))
            t.rotation_euler = (0, 0, -s * math.pi / 2)
            box(f"tmb{s}{k}", (0.9, 1.9, 0.2), (0, 0, 0.14), (50, 54, 66), t)
            box(f"tmr{s}{k}", (0.66, 1.8, 0.02), (0, 0, 0.25), (30, 32, 40), t)
            for d in (-0.4, 0.4):
                box(f"tmp{s}{k}{d}", (0.07, 0.07, 1.3), (d, 0.85, 0.8), (190, 196, 206), t)
            box(f"tms{s}{k}", (0.9, 0.12, 0.42), (0, 0.85, 1.5), (40, 46, 60), t, rot=(-0.3, 0, 0))
            box(f"tml{s}{k}", (0.6, 0.02, 0.24), (0, 0.78, 1.52), LIME, t, rot=(-0.3, 0, 0), emit=1.2)
    cyl("bagr", 0.03, 1.4, (-3.4, 3.6, 3.9), (170, 176, 186), segs=8)
    cyl("bag", 0.36, 1.5, (-3.4, 3.6, 2.4), (214, 62, 62), segs=20)
    cyl("bags", 0.37, 0.18, (-3.4, 3.6, 2.7), (250, 250, 250), segs=20)
    for k in range(3):
        ball(f"gb{k}", 0.42 - k * 0.06, (3.3 + k * 0.85, 4.3, 0.42 - k * 0.06), [(90, 170, 240), (250, 150, 190), (255, 210, 80)][k])
    pot_plant(6.1, 4.3, 1.3)
    pot_plant(-6.1, 4.6, 1.3)


def studio():
    """A calm yoga room: wooden floor, mats, big plants, candles."""
    room(rnd.choice([(246, 226, 200), (220, 232, 214), (240, 214, 206), (216, 220, 238)]), (206, 162, 112), (196, 150, 102),
         curtain=rnd.choice([(250, 244, 230), (150, 190, 160)]))
    cyl("sun", 0.95, 0.06, (0.1, 5.74, 3.0), (250, 190, 110), rot=(math.pi / 2, 0, 0), segs=36)
    for k in range(3):
        box(f"swv{k}", (1.7 - k * 0.3, 0.04, 0.1), (0.1, 5.68, 2.75 - k * 0.22), (252, 244, 230))
    for k, (x, y) in enumerate(((-4.4, 2.6), (4.4, 2.6), (-4.6, -4.2), (4.6, -4.2), (-4.6, -7.4), (4.6, -7.4))):
        c = [(150, 120, 200), (90, 180, 170), (240, 140, 130), (250, 190, 90)][k % 4]
        box(f"ym{k}", (0.95, 2.3, 0.04), (x, y, 0.03), c)
        cyl(f"yr{k}", 0.13, 0.95, (x, y + 1.3, 0.14), c, rot=(0, math.pi / 2, 0), segs=14)
        if k % 2:
            box(f"yb{k}", (0.34, 0.2, 0.2), (x + 0.3, y - 0.8, 0.14), (255, 226, 150))
    for x, y, s in ((-6.0, 4.6, 1.7), (6.0, 4.6, 1.7), (-6.2, 0.4, 1.4), (6.2, 0.2, 1.4), (-6.0, -10.5, 1.5), (6.0, -10.5, 1.5)):
        pot_plant(x, y, s)
    for k in range(5):
        cyl(f"cd{k}", 0.1, 0.24 + 0.1 * (k % 3), (-1.1 + k * 0.55, 5.35, 0.14 + 0.05 * (k % 3)), (255, 248, 232), segs=12)
        box(f"cdf{k}", (0.05, 0.05, 0.1), (-1.1 + k * 0.55, 5.35, 0.34 + 0.1 * (k % 3)), (255, 190, 80), emit=4)
    ball("bigball", 0.5, (-3.0, 4.6, 0.5), (150, 200, 220))


def track():
    """A running track around a green field, with stands and trees."""
    global FOLK_LANES
    FOLK_LANES = [5.4, 6.6]
    box("grass", (400, 400, 0.2), (0, 0, -0.1), (112, 182, 90))
    box("trk", (9.8, 70, 0.03), (0, -8, 0.015), (206, 92, 70))
    box("trk2", (120, 3.6, 0.03), (0, 6.0, 0.018), (206, 92, 70))
    for k in range(6):               # white lanes
        box(f"ln{k}", (0.07, 70, 0.012), (-4.75 + k * 1.9, -8, 0.036), (250, 250, 250))
    for k in range(3):
        box(f"lm{k}", (120, 0.07, 0.012), (0, 4.3 + k * 1.7, 0.04), (250, 250, 250))
    for k, x in enumerate((-13, -4.4, 4.4, 13)):       # stands behind
        for r in range(4):
            box(f"sd{k}{r}", (8.2, 0.9, 0.5 + r * 0.5), (x, 12.0 + r * 0.9, 0.25 + r * 0.25), [(120, 150, 200), (240, 240, 244)][r % 2])
            for c in range(7):
                if rnd.random() < 0.6:
                    box(f"ss{k}{r}{c}", (0.5, 0.4, 0.4), (x - 3.4 + c * 1.12, 12.0 + r * 0.9, 0.7 + r * 0.5), rnd.choice(AWNING))
        box(f"sr{k}", (8.4, 3.0, 0.16), (x, 14.2, 4.6), (250, 250, 250))
        for d in (-3.9, 3.9):
            cyl(f"sp{k}{d}", 0.08, 4.6, (x + d, 15.2, 2.3), (180, 186, 196), segs=8)
    for s in (-1, 1):
        for k, y in enumerate((-3.4, -6.4, -9.4)):     # hurdles and cones at the side
            box(f"hb{s}{k}", (1.3, 0.08, 0.16), (s * 6.4, y, 0.9), (250, 250, 250))
            box(f"hc{s}{k}", (0.4, 0.09, 0.16), (s * 6.4, y, 0.9), (230, 70, 70))
            for d in (-0.55, 0.55):
                box(f"hl{s}{k}{d}", (0.07, 0.07, 0.9), (s * 6.4 + d, y, 0.45), (200, 206, 214))
        for k in range(5):
            cyl(f"cone{s}{k}", 0.17, 0.42, (s * 5.15, -12 + k * 3.1, 0.24), ORANGE, r2=0.04, segs=12)
    for x, y, s in ((-10, 2.5, 1.5), (10.5, 1.5, 1.4), (-10.5, -9, 1.6), (11, -8, 1.5), (-8, -22, 1.6), (8.5, -24, 1.7), (-20, 9, 1.8),
                    (21, 9, 1.8), (0, -48, 1.8), (-5, -46, 1.6), (5.5, -47, 1.7)):
        tree(x, y, s, rnd.choice([(80, 166, 80), (104, 184, 84), (66, 148, 84)]))
    for k, (x, y, w, h) in enumerate(((-26, 46, 8, 11), (-14, 50, 8, 15), (0, 48, 9, 12), (13, 51, 8, 16), (26, 47, 8, 11),
                                      (-14, -62, 9, 12), (3, -64, 9, 15), (17, -61, 8, 11))):
        box(f"far{k}", (w, 5, h), (x, y, h / 2), [(176, 200, 220), (196, 206, 226), (220, 206, 200)][k % 3])
    for x, y, z in ((-22, 80, 32), (12, 90, 38), (36, 70, 28), (-20, -80, 30), (18, -84, 34)):
        cloud(x, y, z, 2.3)


def rooftop():
    """A rooftop garden high above the city."""
    box("roof", (14, 24, 0.3), (0, -4, -0.15), (214, 206, 196))
    for a in range(7):
        box(f"rl{a}", (0.05, 24, 0.01), (-6 + a * 2, -4, 0.006), (190, 182, 172))
    for b in range(12):
        box(f"rm{b}", (14, 0.05, 0.01), (0, -15 + b * 2, 0.007), (190, 182, 172))
    box("deck", (7.4, 6.4, 0.04), (0, 0.2, 0.0), (190, 142, 96))
    for k in range(14):
        box(f"dk{k}", (7.4, 0.03, 0.012), (0, -2.8 + k * 0.46, 0.022), (160, 116, 76))
    for y in (7.9, -15.9):           # the railing
        box(f"ry{y}", (14, 0.2, 0.5), (0, y, 0.25), (240, 236, 228))
        box(f"rty{y}", (14, 0.1, 0.1), (0, y, 1.3), (90, 100, 116))
        for k in range(15):
            box(f"rpy{y}{k}", (0.06, 0.06, 0.9), (-7 + k, y, 0.85), (90, 100, 116))
    for x in (-6.9, 6.9):
        box(f"rx{x}", (0.2, 24, 0.5), (x, -4, 0.25), (240, 236, 228))
        box(f"rtx{x}", (0.1, 24, 0.1), (x, -4, 1.3), (90, 100, 116))
        for k in range(25):
            box(f"rpx{x}{k}", (0.06, 0.06, 0.9), (x, -16 + k, 0.85), (90, 100, 116))
    for k, (x, y) in enumerate(((-5.6, 6.6), (-3.2, 6.9), (3.4, 6.9), (5.7, 6.6), (-5.9, 1.5), (5.9, 1.2), (-5.9, -6), (5.9, -6.5),
                                (-5.6, -13.5), (5.6, -13.5))):
        box(f"pb{k}", (1.4, 0.9, 0.6), (x, y, 0.3), [(236, 150, 100), (120, 170, 190), (250, 246, 238)][k % 3])
        for j in range(4):
            box(f"pg{k}{j}", (0.5, 0.5, 0.6 + 0.25 * (j % 2)), (x - 0.42 + 0.28 * j, y, 0.85), [(80, 160, 84), (110, 184, 90)][j % 2],
                rot=(0, 0, j * 0.4))
        if k % 2:
            box(f"pf{k}", (0.9, 0.5, 0.16), (x, y, 1.2), rnd.choice([(250, 120, 150), (255, 220, 90), (255, 160, 80)]))
    colours = [(150, 176, 206), (186, 196, 216), (222, 200, 186), (166, 190, 196), (206, 186, 206)]
    for k in range(46):              # the city below and around (never on the roof itself)
        a = k / 46 * math.tau + rnd.uniform(-0.05, 0.05)
        r = rnd.uniform(30, 74)
        w, top = rnd.uniform(5, 9), rnd.uniform(-3, 13) * (0.55 + r / 74 * 0.7)
        x, y = r * math.cos(a), r * math.sin(a) - 4
        c = colours[k % 5]
        box(f"ct{k}", (w, w, top + 40), (x, y, top / 2 - 20), c)
        if top > 0:
            cubes(f"cw{k}", [((0, 0, top - 1.2 - 1.8 * j), (w + 0.06, w + 0.06, 0.7)) for j in range(4)],
                  tuple(int(v * 0.72) for v in c), loc=(x, y, 0))
    box("street", (500, 500, 0.2), (0, 0, -40), (150, 160, 160))
    for x, y, z in ((-22, 80, 32), (12, 90, 38), (36, 70, 28), (-20, -80, 32), (18, -84, 36)):
        cloud(x, y, z, 2.3)


# ---------- โค้ชหมู, the pig coach ----------
HEART = ("0110110", "1111111", "1111111", "0111110", "0011100", "0001000")


def heart(name, x, y, z, s, parent=None):
    """A pixel heart: x, z = its middle, s = size of one pixel."""
    cubes(name, [(((c - 3) * s, 0, (2.5 - r) * s), (s * 1.02, 0.03, s * 1.02)) for r, row in enumerate(HEART)
                 for c, on in enumerate(row) if on == "1"], (240, 70, 84), loc=(x, y, z), parent=parent)


def coach_pig(key):
    skin, dark = (250, 192, 192), (236, 148, 154)
    root = empty(key)
    P = {"root": root, "legs": [], "arms": [], "eyes": []}
    for s in (-1, 1):
        leg = box(f"{key}leg{s}", (0.32, 0.34, 0.58), (s * 0.2, 0, 0.58), NAVY, root, pivot=(0, 0, 0.5))
        box(f"{key}lstr{s}", (0.02, 0.1, 0.5), (s * 0.165, 0, -0.27), (255, 255, 255), leg)
        box(f"{key}shoe{s}", (0.34, 0.44, 0.13), (0, -0.05, -0.52), ORANGE, leg)
        box(f"{key}sole{s}", (0.35, 0.46, 0.04), (0, -0.05, -0.565), (255, 255, 255), leg)
        P["legs"].append(leg)
    box(f"{key}torso", (0.86, 0.52, 0.82), (0, 0, 0.99), LIME, root)                       # sports shirt
    box(f"{key}hem", (0.87, 0.53, 0.08), (0, 0, 0.62), NAVY, root)
    for s in (-1, 1):
        box(f"{key}side{s}", (0.03, 0.4, 0.8), (s * 0.43, 0, 0.99), NAVY, root)
    heart(f"{key}hr", -0.25, -0.265, 1.02, 0.036, root)                                    # a heart on the shirt
    for s in (-1, 1):                                                                       # whistle on a cord
        box(f"{key}cord{s}", (0.035, 0.03, 0.36), (s * 0.11, -0.275, 1.2), (240, 60, 70), root, rot=(0, -s * 0.5, 0))
    box(f"{key}whis", (0.13, 0.08, 0.09), (0, -0.3, 1.0), (255, 210, 60), root)
    for k, (x, z) in enumerate(((0, 0.8), (0.07, 0.86), (0, 0.92), (-0.05, 0.86))):         # curly tail
        box(f"{key}tail{k}", (0.08, 0.08, 0.08), (x, 0.3 + k * 0.035, z), dark, root)
    for s in (-1, 1):
        arm = box(f"{key}arm{s}", (0.23, 0.27, 0.52), (s * 0.55, 0, 1.36), skin, root, pivot=(0, 0, 0.5))
        box(f"{key}slv{s}", (0.26, 0.3, 0.2), (0, 0, -0.09), LIME, arm)
        box(f"{key}wrist{s}", (0.25, 0.29, 0.1), (0, 0, -0.44), ORANGE, arm)
        box(f"{key}hand{s}", (0.22, 0.26, 0.16), (0, 0, -0.6), skin, arm)
        P["arms"].append(arm)
    hp = P["head"] = empty(f"{key}neck", root, (0, 0, 1.42))
    box(f"{key}head", (0.86, 0.76, 0.76), (0, 0, 0.38), skin, hp)
    box(f"{key}snout", (0.36, 0.14, 0.24), (0, -0.43, 0.28), dark, hp)
    for s in (-1, 1):
        box(f"{key}nostril{s}", (0.07, 0.02, 0.1), (s * 0.08, -0.505, 0.28), (110, 40, 60), hp)
        eye = box(f"{key}eye{s}", (0.11, 0.03, 0.16), (s * 0.21, -0.385, 0.47), (30, 20, 26), hp)
        box(f"{key}shine{s}", (0.04, 0.01, 0.055), (0.025, -0.018, 0.035), (255, 255, 255), eye)
        P["eyes"].append(eye)
        box(f"{key}cheek{s}", (0.13, 0.02, 0.07), (s * 0.33, -0.382, 0.25), (242, 118, 140), hp)
        ear = box(f"{key}ear{s}", (0.26, 0.12, 0.26), (s * 0.38, 0.02, 0.82), dark, hp, rot=(0, s * 0.5, 0))
        box(f"{key}eari{s}", (0.14, 0.02, 0.14), (0, -0.065, 0), (252, 206, 206), ear)
    P["mouth"] = box(f"{key}mouth", (0.16, 0.03, 0.05), (0, -0.385, 0.09), (110, 30, 46), hp)
    box(f"{key}band", (0.89, 0.79, 0.12), (0, 0, 0.645), (240, 70, 80), hp)                 # headband
    box(f"{key}bandw", (0.9, 0.8, 0.03), (0, 0, 0.645), (255, 255, 255), hp)
    return P


# ---------- the training corner behind the coach ----------
def health_corner():
    """Returns (flames, steam): none of either here. A low rack of weights and bottles under a heart banner."""
    cx, cy = SX, CY + 0.15
    box("rack", (2.6, 0.6, 0.1), (cx, cy, 0.72), WOOD)
    box("rack2", (2.6, 0.6, 0.1), (cx, cy, 0.26), WOOD)
    for dx in (-1.25, 1.25):
        box(f"rkl{dx}", (0.1, 0.6, 0.76), (cx + dx, cy, 0.38), (60, 70, 90))
    for k in range(4):
        dumbbell(f"cd{k}", (cx - 0.95 + k * 0.62, cy - 0.05, 0.42), [(230, 80, 80), LIME, (70, 150, 230), ORANGE][k], s=1.15, rot=(0, 0, 0.3))
    for k in range(2):               # kettlebells
        ball(f"kb{k}", 0.15, (cx - 0.95 + k * 0.42, cy, 0.91), [(70, 90, 160), (230, 90, 80)][k])
        box(f"kbh{k}", (0.17, 0.05, 0.05), (cx - 0.95 + k * 0.42, cy, 1.11), (70, 76, 90))
        for d in (-0.07, 0.07):
            box(f"kbs{k}{d}", (0.04, 0.05, 0.1), (cx - 0.95 + k * 0.42 + d, cy, 1.05), (70, 76, 90))
    for k in range(3):               # water bottles
        cyl(f"wb{k}", 0.075, 0.28, (cx + 0.1 + k * 0.24, cy, 0.91), [(110, 200, 240), LIME, (250, 150, 180)][k], segs=12)
        cyl(f"wbc{k}", 0.05, 0.07, (cx + 0.1 + k * 0.24, cy, 1.08), (60, 70, 90), segs=10)
    for k in range(3):               # folded towels
        box(f"tw{k}", (0.42, 0.36, 0.08), (cx + 0.98, cy, 0.81 + k * 0.085), [(255, 255, 255), (250, 180, 190), (150, 210, 240)][k])
    for dx in (-1.4, 1.4):           # banner
        cyl(f"bnp{dx}", 0.045, 3.4, (cx + dx, cy + 0.35, 1.7), (220, 224, 230), segs=8)
    box("bnr", (2.8, 0.06, 0.8), (cx, cy + 0.33, 2.95), (255, 255, 255))
    box("bnr2", (2.8, 0.07, 0.1), (cx, cy + 0.33, 2.58), LIME)
    heart("bnh", cx - 0.95, cy + 0.28, 3.0, 0.075)
    for k, (dx, h) in enumerate(((-0.45, 0.05), (-0.25, 0.05), (-0.1, 0.2), (0.02, 0.5), (0.14, 0.32), (0.27, 0.05), (0.47, 0.05),
                                 (0.66, 0.05), (0.8, 0.24), (0.92, 0.42), (1.05, 0.05), (1.2, 0.05))):     # heartbeat line
        box(f"bnl{k}", (0.15 if h < 0.1 else 0.07, 0.05, h), (cx + dx, cy + 0.29, 2.99), (60, 170, 120))
    box("mat", (4.6, 2.7, 0.03), (0, 0.1, 0.03), rnd.choice([(120, 130, 210), (90, 176, 170), (240, 150, 120)]))
    return [], []


def health_treat(kind, parent):
    """What the guest gets at the end."""
    if kind == "apple":
        ball("tra", 0.18, (0, 0, 0.17), (230, 60, 60), parent)
        box("trs", (0.03, 0.03, 0.12), (0, 0, 0.38), (110, 76, 50), parent)
        box("trl", (0.14, 0.07, 0.03), (0.08, 0, 0.42), (100, 190, 80), parent, rot=(0, -0.4, 0))
    elif kind == "banana":
        for k in range(7):
            a = -1.05 + k * 0.35
            tip = k in (0, 6)
            box(f"trb{k}", (0.09, 0.07, 0.07) if tip else (0.13, 0.13, 0.13), (0.27 * math.sin(a), 0, 0.42 - 0.27 * math.cos(a)),
                (130, 96, 50) if tip else (255, 214, 40), parent, rot=(0, -a, 0))
    elif kind == "salad":
        cyl("trbowl", 0.17, 0.15, (0, 0, 0.08), (250, 250, 246), parent, r2=0.26, segs=24)
        for k in range(9):
            box(f"trv{k}", (0.12, 0.12, 0.08), (0.14 * math.cos(k * 0.75), 0.14 * math.sin(k * 0.75), 0.19 + 0.03 * (k % 2)),
                [(110, 196, 90), (240, 80, 70), (150, 214, 100), (255, 190, 70)][k % 4], parent, rot=(0.2, 0.2, k))
    else:                        # a bottle of water
        cyl("trw", 0.12, 0.38, (0, 0, 0.19), (120, 206, 244), parent, segs=16)
        cyl("trwl", 0.123, 0.12, (0, 0, 0.2), (255, 255, 255), parent, segs=16)
        cyl("trwc", 0.07, 0.08, (0, 0, 0.42), (50, 120, 200), parent, segs=12)


# ---------- the exercises ----------
# A line filmed with shot "move_<exercise>" shows both of them doing it, facing the viewers.
GEAR = {}          # things in their hands, only there during "lift" and "drink"


def make_gear():
    for k in CAST:
        GEAR[k] = {"lift": [], "drink": []}
        for s, arm in zip((-1, 1), PARTS[k]["arms"]):
            GEAR[k]["lift"].append(dumbbell(f"{k}db{s}", (0, -0.05, -0.62), ORANGE if s > 0 else LIME, arm, s=1.2))
        b = empty(f"{k}btl", PARTS[k]["arms"][1], (0, -0.12, -0.62))
        cyl(f"{k}btl1", 0.08, 0.3, (0, -0.1, 0), (120, 206, 244), b, rot=(math.pi / 2, 0, 0), segs=12)
        cyl(f"{k}btl2", 0.05, 0.08, (0, -0.29, 0), (50, 120, 200), b, rot=(math.pi / 2, 0, 0), segs=10)
        GEAR[k]["drink"].append(b)


def move_pose(k, t, P):
    """Changes the pose if an exercise is being filmed; returns the extra things to keyframe."""
    name = shot_at(t)[0]
    mv = name.split("_", 1)[1] if name.startswith("move_") else ""
    for leg in P["legs"]:
        leg.scale = (1, 1, 1)
    gear = [(o, g) for g, obs in GEAR[k].items() for o in obs]
    for o, g in gear:
        s = 0.001 if g != mv else 1.2 if g == "lift" else 1.0
        o.scale = (s, s, s)
    extra = [(leg, ("scale",)) for leg in P["legs"]] + [(o, ("scale",)) for o, _ in gear]
    if not mv:
        return extra
    side, coach = near(k), CAST[k].get("kind") == "pigcoach"
    t = t if coach else t - 0.1                            # the guest follows the coach
    x, y, z = 1.05 * side, HOME[k][1] - 0.1, 0.045
    tilt = turn = lean = 0.0
    legs, arms, head = [[0.0, 0.0], [0.0, 0.0]], [[0.0, 0.0, 0.0], [0.0, 0.0, 0.0]], 0.0
    wave_ = lambda period: 0.5 - 0.5 * math.cos(math.tau * t / period)      # 0 -> 1 -> 0
    if mv == "squat":
        c = smooth(wave_(1.9))
        z -= 0.27 * c
        tilt = 0.2 * c
        head = -0.2 * c
        for s, leg, a, l in zip((-1, 1), P["legs"], arms, legs):
            leg.scale = (1 + 0.12 * c, 1 + 0.25 * c, 1 - 0.27 * c / 0.6)
            l[1] = -s * 0.12
            a[0] = -0.25 - 1.45 * c
    elif mv == "jack":
        c = smooth(wave_(0.95))
        z += 0.16 * abs(math.sin(math.tau * t / 0.95))
        for s, a, l in zip((-1, 1), arms, legs):
            a[1], l[1] = -s * (0.15 + 2.55 * c), -s * 0.36 * c
    elif mv == "march":
        ph = math.tau * t / 0.95
        z += 0.05 * abs(math.sin(ph))
        for s, a, l in zip((-1, 1), arms, legs):
            l[0] = -1.15 * max(0.0, s * math.sin(ph))
            a[0] = 0.95 * s * math.sin(ph)
    elif mv == "stretch":
        lean = 0.16 * math.sin(math.tau * t / 3.4)
        for s, a in zip((-1, 1), arms):
            a[1] = -s * 2.85
        head = -0.05
    elif mv == "lift":
        for s, a in zip((-1, 1), arms):
            a[0] = -0.15 - 1.75 * smooth(0.5 - 0.5 * math.cos(math.tau * t / 1.5 + (math.pi if s > 0 else 0)))
    elif mv == "breathe":
        c = smooth(wave_(4.2))
        z += 0.03 * c
        head = -0.12 * c
        for s, a in zip((-1, 1), arms):
            a[1] = -s * (0.2 + 2.3 * c)
        for eye in P["eyes"]:
            eye.scale = (1, 1, 0.12)
    elif mv == "punch":
        ph = math.tau * t / 0.9
        turn = 0.22 * math.sin(ph)
        for s, a, l in zip((-1, 1), arms, legs):
            hit = max(0.0, s * math.sin(ph)) ** 0.6
            a[0], a[2] = -1.3 - 0.27 * hit, -s * 0.35 * (1 - hit)      # fists stay below the face
            l[0] = s * 0.18
        z += 0.03 * abs(math.sin(ph))
    elif mv == "drink":
        c = smooth(clamp(1.6 * wave_(3.2)))
        arms[1] = [-1.25 - 0.55 * c, 0.0, -0.62 * c]
        head = -0.16 * c
    elif mv == "balance":                                  # standing on one leg, arms out
        c = smooth(t * 0 + clamp(1.8 * wave_(4.6)))
        legs[1][0] = -1.05 * c
        lean = 0.05 * math.sin(t * 3.1) * c
        for s, a in zip((-1, 1), arms):
            a[1] = -s * (0.2 + 1.25 * c)
    elif mv == "plank":                                    # side by side, heads to the right
        c = smooth(wave_(2.0))
        tilt, turn = 1.2 + 0.09 * c, math.pi / 2
        x, y, z = -0.95 + (0.15 if coach else 0.0), 0.75 if coach else -0.65, 0.22
        head = -0.95
        for a in arms:
            a[0] = -tilt
    P["root"].location = (x, y, z)
    P["root"].rotation_euler = (tilt, lean, turn)
    P["head"].rotation_euler = (head + P["head"].rotation_euler[0], 0, 0)
    for leg, l in zip(P["legs"], legs):
        leg.rotation_euler = (l[0], l[1], 0)
    for arm, a in zip(P["arms"], arms):
        arm.rotation_euler = a
    return extra


def move_view(name, p):
    """Both of them from head to toe, in this clip's camera style."""
    e = smooth(p)
    if name == "move_plank":
        if CAM == "diorama":
            return (3.0 - 0.4 * e, -4.6, 3.3), (0, 0.1, 0.5), 40, 2.8
        return (3.1 - 0.7 * e, -4.7, 1.15 if CAM == "hero" else 1.55), (0.0, 0.1, 0.62), 36, 5.6
    if CAM == "orbit":
        return around(0, 0.1, 6.1, FLIP * (24 - 44 * e), 1.7), (0, 0.1, 1.32), 32, 5.6
    if CAM == "hero":
        return (FLIP * (0.9 - 0.8 * p), -5.7 + 0.3 * p, 0.55), (0, 0.1, 1.42), 30, 5.6
    if CAM == "diorama":
        return (FLIP * (2.8 - 0.6 * p), -6.6 + 0.4 * p, 4.6), (0, 0.15, 1.05), 45, 2.4
    return (FLIP * (0.4 - 0.6 * p), -6.2 + 0.5 * p, 1.7), (0, 0.1, 1.3), 32, 5.6

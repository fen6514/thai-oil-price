# Extra parts for the BEAUTY channel. food_scene.py loads this file into itself (exec, right after
# pet_parts.py, whose room(), pot_plant() and words() are used here too) when the look says channel = "beauty".
# Contains: 6 places, หมูปัง (pig stylist), the dressing table, treats, and the actions.

ROSE, GOLD, CREAM, PLUM = (244, 120, 164), (240, 196, 100), (255, 246, 236), (120, 60, 130)
CLOTHES = [(240, 110, 130), (120, 190, 220), (250, 200, 110), (150, 120, 210), (110, 190, 150), (250, 248, 242), (60, 60, 84)]
BEAUTY_LIGHT = {     # same meaning as LIGHT in food_scene.py; everything here is in the daytime
    "boutique": ((1.0, 0.86, 0.84), 0.75, 2.4, (1.0, 0.94, 0.88), (42, -30), 95, 2.6),
    "salon": ((0.92, 0.88, 1.0), 0.75, 2.4, (1.0, 0.95, 0.9), (42, 30), 95, 2.6),
    "closet": ((1.0, 0.88, 0.74), 0.75, 2.4, (1.0, 0.9, 0.78), (42, -30), 95, 2.6),
    "runway": ((0.84, 0.78, 1.0), 0.7, 2.2, (1.0, 0.94, 0.96), (40, 25), 130, 2.2),
    "shopstreet": ((0.28, 0.62, 1.0), 0.95, 2.8, (1.0, 0.94, 0.84), (50, 35), 60, 2.6),
    "garden": ((0.30, 0.62, 1.0), 0.95, 2.8, (1.0, 0.92, 0.80), (52, -35), 60, 2.6),
}
BEAUTY_EXPOSURE = {"boutique": 0.55, "salon": 0.6, "closet": 0.55, "runway": 0.5, "shopstreet": 0.45, "garden": 0.45}


# ---------- things that several places use ----------
def dress(name, x, y, z, colour, s=1.0, turn=0.0):
    """A dress on a hanger; z = the shoulders."""
    d = empty(name, loc=(x, y, z))
    d.rotation_euler, d.scale = (0, 0, turn), (s, s, s)
    box(f"{name}a", (0.42, 0.1, 0.4), (0, 0, -0.2), colour, d)
    box(f"{name}b", (0.56, 0.12, 0.3), (0, 0, -0.52), colour, d)
    box(f"{name}c", (0.7, 0.13, 0.24), (0, 0, -0.76), tuple(int(c * 0.9) for c in colour), d)
    box(f"{name}d", (0.43, 0.11, 0.05), (0, 0, -0.39), GOLD, d)
    box(f"{name}h", (0.03, 0.03, 0.16), (0, 0, 0.07), (150, 150, 160), d)


def rail(name, x, y, turn=0.0, w=2.4, n=6):
    """A clothes rail full of dresses."""
    r = empty(name, loc=(x, y, 0))
    r.rotation_euler = (0, 0, turn)
    cyl(f"{name}bar", 0.035, w, (0, 0, 1.75), GOLD, r, rot=(0, math.pi / 2, 0), segs=8)
    for s in (-1, 1):
        cyl(f"{name}leg{s}", 0.035, 1.75, (s * w / 2, 0, 0.88), GOLD, r, segs=8)
        box(f"{name}ft{s}", (0.08, 0.6, 0.06), (s * w / 2, 0, 0.03), GOLD, r)
    for k in range(n):
        c = CLOTHES[(k + int(abs(x) * 3 + abs(y))) % len(CLOTHES)]
        u = (k - (n - 1) / 2) * (w - 0.4) / n
        box(f"{name}t{k}", (0.13, 0.46, 0.5), (u, 0, 1.45), c, r)
        box(f"{name}u{k}", (0.15, 0.62, 0.36), (u, 0, 1.03), tuple(int(v * 0.92) for v in c), r)


def mannequin(name, x, y, colour, turn=0.0):
    m = empty(name, loc=(x, y, 0))
    m.rotation_euler = (0, 0, turn)
    cyl(f"{name}base", 0.3, 0.05, (0, 0, 0.03), GOLD, m, segs=18)
    cyl(f"{name}pole", 0.035, 0.7, (0, 0, 0.38), GOLD, m, segs=8)
    box(f"{name}sk", (0.86, 0.6, 0.5), (0, 0, 0.8), colour, m)
    box(f"{name}sk2", (0.66, 0.48, 0.3), (0, 0, 1.18), colour, m)
    box(f"{name}to", (0.54, 0.34, 0.5), (0, 0, 1.55), colour, m)
    box(f"{name}be", (0.56, 0.36, 0.07), (0, 0, 1.32), GOLD, m)
    box(f"{name}ne", (0.16, 0.16, 0.2), (0, 0, 1.88), (250, 232, 214), m)
    ball(f"{name}hd", 0.09, (0, 0, 2.02), GOLD, m)


def big_mirror(name, x, y, z, w, h, bulbs=True):
    """A mirror on a wall (or standing) facing -y, with light bulbs around it."""
    box(f"{name}f", (w + 0.16, 0.08, h + 0.16), (x, y, z), GOLD)
    m = box(f"{name}g", (w, 0.1, h), (x, y - 0.01, z), (196, 216, 232))
    m.data.materials[0] = mat((196, 216, 232), rough=0.15)
    if bulbs:
        for s in (-1, 1):
            for k in range(4):
                ball(f"{name}b{s}{k}", 0.06, (x + s * (w / 2 + 0.08), y - 0.08, z + (k - 1.5) * h / 3.6), (255, 240, 200), emit=3)


def bottles(name, x, y, z, n=4, step=0.24):
    """A row of beauty products."""
    for k in range(n):
        c = [ROSE, (150, 200, 230), CREAM, GOLD, (180, 140, 220)][(k + int(abs(x) * 5)) % 5]
        px = x + (k - (n - 1) / 2) * step
        if k % 3 == 0:                # bottle with a cap
            cyl(f"{name}{k}", 0.075, 0.24, (px, y, z + 0.12), c, segs=12)
            cyl(f"{name}c{k}", 0.045, 0.08, (px, y, z + 0.28), GOLD, segs=10)
        elif k % 3 == 1:              # cream jar
            cyl(f"{name}{k}", 0.095, 0.11, (px, y, z + 0.055), c, segs=14)
            cyl(f"{name}c{k}", 0.1, 0.05, (px, y, z + 0.135), (255, 255, 255), segs=14)
        else:                         # lipstick
            cyl(f"{name}{k}", 0.05, 0.14, (px, y, z + 0.07), (50, 44, 60), segs=10)
            cyl(f"{name}g{k}", 0.042, 0.06, (px, y, z + 0.17), GOLD, segs=10)
            cyl(f"{name}c{k}", 0.036, 0.09, (px, y, z + 0.24), (226, 50, 80), segs=10, r2=0.02)


# ---------- places ----------
def boutique():
    """A bright clothes shop: rails, mannequins, shelves of bags and shoes."""
    room(rnd.choice([(250, 216, 222), (252, 234, 210), (214, 232, 230)]), (246, 236, 228), (232, 214, 208),
         windows=(-4.6, 4.7), curtain=ROSE)
    box("bsign", (3.4, 0.08, 0.8), (0, 5.72, 3.7), CREAM)
    words("bsignt", "FASHION", 0.62, (0, 5.62, 3.7), ROSE)
    for r in range(3):               # shelves with bags and shoes
        box(f"bsh{r}", (4.4, 0.5, 0.08), (0, 5.4, 0.6 + r * 0.85), GOLD)
        for k in range(6):
            x, z, c = -1.8 + k * 0.72, 0.64 + r * 0.85, CLOTHES[(k + r * 2) % 6]
            if (k + r) % 2:
                box(f"bg{r}{k}", (0.4, 0.2, 0.32), (x, 5.35, z + 0.16), c)
                box(f"bgh{r}{k}", (0.22, 0.05, 0.16), (x, 5.35, z + 0.38), tuple(int(v * 0.8) for v in c))
            else:
                for d in (-0.1, 0.1):
                    box(f"sh{r}{k}{d}", (0.13, 0.36, 0.1), (x + d, 5.33, z + 0.06), c)
                    box(f"shh{r}{k}{d}", (0.12, 0.12, 0.2), (x + d, 5.46, z + 0.1), c)
    for s in (-1, 1):
        for k, y in enumerate((3.0, -1.0, -5.0, -9.0)):
            rail(f"rl{s}{k}", s * 5.6, y, math.pi / 2)
        mannequin(f"mq{s}", s * 3.6, 4.3, CLOTHES[2 + s], -s * 0.3)
        mannequin(f"mr{s}", s * 4.9, -11.4, CLOTHES[3 - s], math.pi - s * 0.5)
    cyl("brug", 2.7, 0.03, (0, -0.8, 0.02), (244, 176, 196), segs=32)
    cyl("brug2", 2.1, 0.03, (0, -0.8, 0.035), CREAM, segs=32)
    pot_plant(-6.2, 5.0, 1.2)
    pot_plant(6.2, 5.0, 1.2)


def salon():
    """A beauty salon: mirrors with bulbs, chairs, shelves of products."""
    room(rnd.choice([(228, 216, 246), (206, 232, 226), (252, 222, 216)]), (250, 248, 250), (222, 210, 232),
         windows=(-5.2, 5.3), curtain=(180, 150, 220))
    for k, x in enumerate((-2.4, 0.0, 2.4)):
        big_mirror(f"sm{k}", x, 5.72, 2.5, 1.5, 1.9)
        box(f"sd{k}", (1.9, 0.6, 0.1), (x, 5.45, 1.05), (255, 255, 255))
        bottles(f"sb{k}", x, 5.4, 1.1, 5, 0.3)
        chair = empty(f"sc{k}", loc=(x, 4.3, 0))
        cyl(f"scb{k}", 0.34, 0.06, (0, 0, 0.03), (200, 206, 216), chair, segs=18)
        cyl(f"scp{k}", 0.06, 0.5, (0, 0, 0.28), (200, 206, 216), chair, segs=10)
        box(f"scs{k}", (0.8, 0.7, 0.18), (0, 0, 0.6), ROSE, chair)
        box(f"scr{k}", (0.8, 0.16, 0.7), (0, -0.36, 1.0), ROSE, chair)
    for s in (-1, 1):
        for z in (1.3, 2.1, 2.9):
            box(f"ssh{s}{z}", (0.5, 5.4, 0.08), (s * 6.65, -4.0, z), (255, 255, 255))
            for k in range(8):
                cyl(f"spr{s}{z}{k}", 0.12, 0.34, (s * 6.6, -6.4 + k * 0.7, z + 0.21), CLOTHES[(k + int(z * 3)) % 6], segs=12)
        for k, y in enumerate((-1.2, -9.0)):          # hair dryer chairs
            box(f"hd{s}{k}", (0.9, 0.9, 0.5), (s * 5.4, y, 0.35), (250, 250, 252))
            box(f"hdb{s}{k}", (0.2, 0.9, 1.0), (s * 5.8, y, 1.0), (250, 250, 252))
            cyl(f"hdp{s}{k}", 0.05, 2.1, (s * 6.1, y, 1.05), (190, 196, 206), segs=8)
            ball(f"hdd{s}{k}", 0.36, (s * 5.55, y, 2.05), ROSE)
    pot_plant(-6.1, 3.9, 1.3)
    pot_plant(6.1, 3.9, 1.3)


def closet():
    """A dream dressing room: open wardrobes, a standing mirror, a soft rug."""
    room(rnd.choice([(250, 230, 204), (214, 226, 244), (250, 214, 214)]), (206, 164, 120), (196, 152, 108),
         windows=(-0.1,), curtain=rnd.choice([(250, 180, 190), (150, 180, 220)]))
    for k, x in enumerate((-4.4, 4.4)):               # open wardrobes along the back wall
        box(f"wdb{k}", (3.8, 0.1, 3.3), (x, 5.7, 1.65), (250, 244, 234))
        for u in (-1.9, 0.0, 1.9):
            box(f"wdp{k}{u}", (0.1, 0.8, 3.3), (x + u, 5.35, 1.65), (255, 252, 246))
        box(f"wdt{k}", (3.9, 0.85, 0.1), (x, 5.35, 3.3), (255, 252, 246))
        for u in (-0.95, 0.95):
            cyl(f"wdr{k}{u}", 0.03, 1.8, (x + u, 5.35, 2.75), GOLD, rot=(0, math.pi / 2, 0), segs=8)
            box(f"wds{k}{u}", (1.8, 0.7, 0.08), (x + u, 5.35, 1.2), (255, 252, 246))
            for j in range(3):
                dress(f"wdd{k}{u}{j}", x + u - 0.55 + j * 0.55, 5.3, 2.62, CLOTHES[(j + k * 3 + (u > 0)) % 7], 0.8)
                box(f"wdx{k}{u}{j}", (0.44, 0.42, 0.28), (x + u - 0.55 + j * 0.55, 5.3, 1.4), [ROSE, CREAM, GOLD][j])
            for j in range(3):
                box(f"wdw{k}{u}{j}", (0.36, 0.4, 0.2), (x + u - 0.55 + j * 0.55, 5.2, 0.2), CLOTHES[(j + 2) % 6])
    cyl("rug", 2.8, 0.03, (0, -0.8, 0.02), rnd.choice([(244, 170, 190), (170, 196, 232)]), segs=32)
    cyl("rug2", 2.2, 0.03, (0, -0.8, 0.035), CREAM, segs=32)
    box("bed", (3.0, 4.2, 0.5), (-5.0, -5.8, 0.35), (255, 255, 255))
    box("bedc", (3.04, 2.8, 0.54), (-5.0, -6.5, 0.37), ROSE)
    box("bedh", (0.2, 4.4, 1.3), (-6.7, -5.8, 0.65), GOLD)
    for k in range(3):
        box(f"pil{k}", (0.6, 0.8, 0.26), (-6.0, -4.9 - k * 0.9, 0.75), [CREAM, (255, 214, 224), GOLD][k])
    for k, y in enumerate((1.6, -2.4, -6.4)):
        rail(f"cr{k}", 5.9, y, math.pi / 2, 2.6, 7)
    mannequin("cm", -5.4, 1.6, CLOTHES[3], 0.6)
    pot_plant(5.9, -9.6, 1.4)


def runway():
    """A fashion show: a white stage, curtains, rows of guests, a big sign."""
    global FOLK_LANES
    FOLK_LANES = []
    box("floor", (300, 300, 0.1), (0, 0, -0.35), (92, 70, 120))
    box("stage", (4.8, 24, 0.3), (0, -5.6, -0.15), (252, 250, 252))
    box("stage2", (12.6, 7.6, 0.3), (0, 2.6, -0.151), (252, 250, 252))
    for s in (-1, 1):                # glowing edges
        box(f"edge{s}", (0.1, 16.4, 0.1), (s * 2.4, -9.4, -0.02), (255, 190, 220), emit=2.0)
    for k in range(26):              # curtain
        box(f"ct{k}", (0.6, 0.3 + 0.16 * (k % 2), 6.4), (-7.5 + k * 0.6, 6.3, 2.9), [(214, 90, 150), (232, 116, 170)][k % 2])
    box("rsign", (6.2, 0.16, 1.5), (0, 5.95, 4.1), CREAM)
    box("rsign2", (6.5, 0.1, 1.8), (0, 6.02, 4.1), GOLD, emit=0.6)
    words("rsignt", "STYLE SHOW", 0.84, (0, 5.84, 4.1), (214, 70, 140))
    for s in (-1, 1):
        cyl(f"col{s}", 0.3, 6.0, (s * 5.7, 5.2, 2.9), (250, 246, 250), segs=20)
        for k in range(3):           # flowers on stands
            ball(f"rf{s}{k}", 0.3, (s * (4.4 + 0.2 * (k - 1)), 4.4, 1.2 + 0.24 * (k % 2)), [ROSE, CREAM, (250, 180, 200)][k])
        cyl(f"rfs{s}", 0.1, 1.1, (s * 4.4, 4.4, 0.55), GOLD, segs=12)
        for r in range(2):           # the audience
            for k in range(9):
                x, y, z = s * (3.7 + r * 1.3), -16.5 + k * 1.75, -0.3 + r * 0.25
                c = CLOTHES[(k * 2 + r) % 7]
                box(f"au{s}{r}{k}", (0.6, 0.6, 0.4), (x, y, z + 0.25), (250, 246, 240))
                box(f"ab{s}{r}{k}", (0.42, 0.5, 0.62), (x, y, z + 0.76), c)
                box(f"ah{s}{r}{k}", (0.42, 0.42, 0.42), (x, y, z + 1.3), [(240, 196, 160), (214, 164, 124), (250, 214, 186)][k % 3])
                box(f"ai{s}{r}{k}", (0.46, 0.46, 0.18), (x, y, z + 1.52), [(50, 36, 34), (120, 78, 50), (30, 26, 34)][(k + r) % 3])
        box(f"wall{s}", (0.3, 34, 8), (s * 9.4, -8, 3.4), (168, 128, 190))
    box("wallf", (20, 0.3, 8), (0, -24, 3.4), (168, 128, 190))
    for y in (-11.0, 3.4):
        lights(y, half=6.0, top=5.6, lanterns=False, emit=4)


def shopstreet():
    """A pretty shopping street: shop windows with mannequins, awnings, lamps, trees."""
    global FOLK_LANES
    FOLK_LANES = [4.3, 5.4]
    box("ground", (300, 300, 0.2), (0, 0, -0.1), (206, 198, 190))
    box("street", (8.6, 60, 0.03), (0, -6, 0.015), (236, 222, 206))
    for y in range(-34, 16, 2):
        box(f"pv{y}", (8.6, 0.05, 0.01), (0, y, 0.035), (216, 198, 182))
    walls = [(250, 214, 206), (206, 226, 238), (252, 236, 200), (222, 212, 240), (208, 234, 214)]

    def shop(name, x, y, turn, k, text=""):
        r = empty(name, loc=(x, y, 0))
        r.rotation_euler = (0, 0, turn)
        h = [5.6, 6.6, 5.0, 7.2][k % 4]
        box(f"{name}w", (4.4, 4.0, h), (0, 2.0, h / 2), walls[k % 5], r)
        box(f"{name}top", (4.6, 4.2, 0.24), (0, 2.0, h), (255, 252, 246), r)
        box(f"{name}gf", (2.5, 0.1, 1.9), (-0.6, -0.02, 1.35), (255, 252, 246), r)
        box(f"{name}gl", (2.3, 0.12, 1.7), (-0.6, -0.03, 1.35), (255, 232, 196), r, emit=0.5)
        box(f"{name}dr", (0.9, 0.12, 2.0), (1.45, -0.03, 1.0), CLOTHES[k % 5], r)
        for j in range(2):           # dresses in the window
            c = CLOTHES[(k + j * 2) % 6]
            box(f"{name}da{j}", (0.36, 0.1, 0.44), (-1.1 + j, -0.12, 1.65), c, r)
            box(f"{name}db{j}", (0.6, 0.12, 0.6), (-1.1 + j, -0.12, 1.14), c, r)
        for j in range(6):           # awning
            box(f"{name}a{j}", (0.72, 0.9, 0.1), (-1.8 + j * 0.72, -0.4, 2.7), (255, 252, 246) if j % 2 else CLOTHES[(k + 1) % 5], r,
                rot=(0.35, 0, 0))
        for j in range(3):
            box(f"{name}wi{j}", (0.8, 0.08, 1.0), (-1.4 + j * 1.4, -0.02, 4.1), (170, 206, 230), r)
        if text:
            box(f"{name}sg", (2.6, 0.1, 0.56), (0, -0.06, 3.2), PLUM, r)
            words(f"{name}st", text, 0.42, (x, y - 0.14, 3.2), (255, 240, 220))

    for k, (x, text) in enumerate(((-9.4, ""), (-4.7, "BEAUTY"), (0.0, "STYLE"), (4.7, "SHOES"), (9.4, ""))):
        shop(f"bk{k}", x, 7.6, 0.0, k, text)
    for s in (-1, 1):
        for k in range(7):
            shop(f"sd{s}{k}", s * 7.4, -26 + k * 4.6, s * math.pi / 2 * -1, k + (s > 0) * 2)
        for k, y in enumerate((-14.0, -8.6, -3.2, 2.6)):
            cyl(f"tub{s}{k}", 0.42, 0.5, (s * 4.7, y, 0.25), (250, 246, 238), segs=16)
            tree(s * 4.7, y, 0.62, [(240, 160, 190), (120, 186, 100)][k % 2])
        for k, y in enumerate((-11.2, -7.6)):
            cyl(f"lp{s}{k}", 0.05, 3.0, (s * 4.9, y, 1.5), (70, 66, 84), segs=8)
            ball(f"lpb{s}{k}", 0.2, (s * 4.9, y, 3.1), (255, 244, 214), emit=0.8)
    for k in range(5):
        shop(f"fr{k}", -9.4 + k * 4.7, -30.0, math.pi, k + 1)
    table_set(-3.3, -6.4, (255, 252, 246), ROSE)
    table_set(3.2, -9.4, (255, 252, 246), GOLD)
    for x, y, z in ((-22, 80, 32), (12, 90, 38), (36, 70, 28), (-20, -80, 30), (18, -84, 34)):
        cloud(x, y, z, 2.3)


def garden():
    """A flower garden photo spot: a flower arch, rows of tulips, a fountain."""
    global FOLK_LANES
    FOLK_LANES = [6.2]
    box("grass", (400, 400, 0.2), (0, 0, -0.1), (128, 190, 100))
    box("path", (7.0, 60, 0.03), (0, -8, 0.015), (244, 226, 206))
    box("path2", (90, 2.4, 0.03), (0, 6.2, 0.02), (244, 226, 206))
    colours = [(250, 110, 150), (255, 214, 90), (180, 120, 220), (255, 160, 110), (255, 246, 246)]
    for k, c in enumerate(colours):  # rows of flowers behind and beside the path
        pts = []
        for j in range(46):
            pts.append(((-14 + j * 0.62 + rnd.uniform(-0.15, 0.15), 8.4 + k * 1.1, 0.42), (0.26, 0.26, 0.28)))
        for s in (-1, 1):
            for j in range(34):
                if abs(-18.5 + j * 0.64) < 1.3:      # a gap where the guest walks in
                    continue
                pts.append(((s * (4.2 + k * 0.85), -18.5 + j * 0.64 + rnd.uniform(-0.15, 0.15), 0.42), (0.26, 0.26, 0.28)))
        cubes(f"fl{k}", pts, c)
        cubes(f"fs{k}", [((x, y, 0.15), (0.06, 0.06, 0.34)) for (x, y, _), _ in pts], (76, 150, 76))
    for s in (-1, 1):                # the flower arch
        box(f"ar{s}", (0.4, 0.4, 3.6), (s * 2.9, 4.4, 1.8), (110, 170, 96))
    box("art", (6.2, 0.4, 0.4), (0, 4.4, 3.7), (110, 170, 96))
    for k in range(34):
        q = k / 33
        if q < 0.33:
            x, z = -2.9, 0.3 + q / 0.33 * 3.4
        elif q < 0.67:
            x, z = -2.9 + (q - 0.33) / 0.34 * 5.8, 3.75
        else:
            x, z = 2.9, 3.7 - (q - 0.67) / 0.33 * 3.4
        ball(f"arf{k}", rnd.uniform(0.2, 0.3), (x + rnd.uniform(-0.1, 0.1), 4.16, z), colours[k % 5])
    cyl("ft1", 1.7, 0.5, (-9.0, -4.0, 0.25), (236, 232, 226), segs=28)
    cyl("ft2", 1.5, 0.05, (-9.0, -4.0, 0.51), (110, 190, 226), segs=28)
    cyl("ft3", 0.2, 1.6, (-9.0, -4.0, 1.0), (236, 232, 226), segs=14)
    cyl("ft4", 0.4, 0.2, (-9.0, -4.0, 1.8), (236, 232, 226), segs=18, r2=0.8)
    for x, y, s in ((-9.5, 1.5, 1.4), (9.8, 0.5, 1.5), (-11, -12, 1.5), (11, -10, 1.6), (-7, 15.5, 1.7), (5, 16.5, 1.8), (13, 13, 1.6),
                    (-15, 11, 1.6), (0, -30, 1.8), (-6, -28, 1.6), (6.5, -29, 1.7)):
        tree(x, y, s, rnd.choice([(250, 180, 204), (104, 180, 96), (84, 162, 88), (252, 204, 218)]))
    for s in (-1, 1):
        box(f"gb{s}", (0.6, 2.0, 0.12), (s * 3.2, -9.5, 0.5), (255, 252, 246))
        box(f"gbb{s}", (0.1, 2.0, 0.6), (s * 3.5, -9.5, 0.9), (255, 252, 246))
        box(f"gbl{s}", (0.4, 1.6, 0.45), (s * 3.2, -9.5, 0.23), GOLD)
    for k in range(5):               # butterflies
        x, y, z = rnd.uniform(-4, 4), rnd.uniform(2.4, 4.0), rnd.uniform(2.4, 3.4)
        for s in (-1, 1):
            box(f"bf{k}{s}", (0.12, 0.02, 0.14), (x + s * 0.06, y, z), colours[k], rot=(0, 0, s * 0.5))
    for x, y, z in ((-22, 80, 32), (12, 90, 38), (36, 70, 28), (-20, -80, 30), (18, -84, 34)):
        cloud(x, y, z, 2.3)


# ---------- หมูปัง, the pig stylist ----------
def style_pig(key):
    skin, dark, jacket = (250, 192, 192), (236, 148, 154), (222, 74, 150)
    root = empty(key)
    P = {"root": root, "legs": [], "arms": [], "eyes": []}
    for s in (-1, 1):
        leg = box(f"{key}leg{s}", (0.32, 0.34, 0.58), (s * 0.2, 0, 0.58), CREAM, root, pivot=(0, 0, 0.5))
        box(f"{key}shoe{s}", (0.34, 0.44, 0.13), (0, -0.05, -0.525), PLUM, leg)
        box(f"{key}buck{s}", (0.14, 0.02, 0.07), (0, -0.28, -0.51), GOLD, leg)
        P["legs"].append(leg)
    box(f"{key}shirt", (0.34, 0.5, 0.8), (0, -0.01, 1.0), (52, 44, 66), root)
    for s in (-1, 1):                                    # open pink blazer with gold edges
        box(f"{key}jk{s}", (0.29, 0.53, 0.86), (s * 0.29, 0, 0.98), jacket, root)
        box(f"{key}lap{s}", (0.11, 0.04, 0.42), (s * 0.15, -0.275, 1.16), (190, 48, 122), root, rot=(0, -s * 0.24, 0))
        box(f"{key}pk{s}", (0.18, 0.02, 0.05), (s * 0.29, -0.275, 0.78), GOLD, root)
    box(f"{key}hank", (0.13, 0.02, 0.1), (0.3, -0.275, 1.1), CREAM, root, rot=(0, 0.3, 0))
    for k in range(5):                                   # gold necklace
        ball(f"{key}nk{k}", 0.04, ((k - 2) * 0.065, -0.3, 1.24 - 0.03 * (2 - abs(k - 2)) * 1.2), GOLD, root)
    for k in range(3):                                   # yellow measuring tape around the neck
        box(f"{key}tp{k}", (0.07, 0.03, 0.22), (0.2, -0.3, 1.2 - k * 0.2), (255, 220, 70) if k % 2 == 0 else (250, 206, 50), root)
    for k, (x, z) in enumerate(((0, 0.8), (0.07, 0.86), (0, 0.92), (-0.05, 0.86))):       # curly tail
        box(f"{key}tail{k}", (0.08, 0.08, 0.08), (x, 0.3 + k * 0.035, z), dark, root)
    for s in (-1, 1):
        arm = box(f"{key}arm{s}", (0.24, 0.28, 0.52), (s * 0.55, 0, 1.36), jacket, root, pivot=(0, 0, 0.5))
        box(f"{key}cuff{s}", (0.25, 0.29, 0.07), (0, 0, -0.48), GOLD, arm)
        box(f"{key}hand{s}", (0.22, 0.26, 0.16), (0, 0, -0.6), skin, arm)
        P["arms"].append(arm)
    hp = P["head"] = empty(f"{key}neck", root, (0, 0, 1.42))
    box(f"{key}head", (0.86, 0.76, 0.74), (0, 0, 0.37), skin, hp)
    box(f"{key}snout", (0.36, 0.14, 0.24), (0, -0.43, 0.29), dark, hp)
    for s in (-1, 1):
        box(f"{key}nostril{s}", (0.07, 0.02, 0.1), (s * 0.08, -0.505, 0.29), (110, 40, 60), hp)
        eye = box(f"{key}eye{s}", (0.11, 0.03, 0.16), (s * 0.21, -0.385, 0.49), (30, 20, 26), hp)
        box(f"{key}shine{s}", (0.04, 0.01, 0.055), (0.025, -0.018, 0.035), (255, 255, 255), eye)
        P["eyes"].append(eye)
        box(f"{key}cheek{s}", (0.13, 0.02, 0.07), (s * 0.33, -0.382, 0.26), (242, 118, 140), hp)
        ear = box(f"{key}ear{s}", (0.26, 0.12, 0.26), (s * 0.42, 0.02, 0.68), dark, hp, rot=(0, s * 0.5, 0))
        box(f"{key}eari{s}", (0.14, 0.02, 0.14), (0, -0.065, 0), (252, 206, 206), ear)
    ball(f"{key}ring", 0.05, (0.5, -0.05, 0.54), GOLD, hp)                                 # an earring
    P["mouth"] = box(f"{key}mouth", (0.16, 0.03, 0.05), (0, -0.385, 0.1), (110, 30, 46), hp)
    beret = empty(f"{key}beret", hp, (0.06, 0.03, 0.78))
    beret.rotation_euler = (0, 0.16, 0)
    cyl(f"{key}br1", 0.4, 0.1, (0, 0, 0), (96, 44, 116), beret, segs=22)
    cyl(f"{key}br2", 0.5, 0.15, (0.05, 0, 0.1), PLUM, beret, segs=22, r2=0.36)
    box(f"{key}br3", (0.05, 0.05, 0.12), (0.05, 0, 0.22), PLUM, beret)
    return P


# ---------- the dressing table behind the stylist ----------
def beauty_corner():
    """Returns (flames, steam): none of either here."""
    cx, cy = SX, CY + 0.15
    box("dtop", (2.7, 0.7, 0.1), (cx, cy, 0.98), (255, 255, 255))
    colour = rnd.choice([(250, 206, 216), (214, 206, 240)])
    for dx in (-1, 1):
        box(f"ddr{dx}", (0.8, 0.64, 0.92), (cx + dx * 0.9, cy, 0.47), colour)
        for k in range(3):
            box(f"ddf{dx}{k}", (0.7, 0.03, 0.24), (cx + dx * 0.9, cy - 0.33, 0.2 + k * 0.28), (255, 250, 250))
            ball(f"ddk{dx}{k}", 0.03, (cx + dx * 0.9, cy - 0.36, 0.2 + k * 0.28), GOLD)
    big_mirror("dm", cx, cy + 0.32, 2.02, 1.5, 1.7)
    bottles("dba", cx - 0.95, cy - 0.05, 1.03, 3)
    bottles("dbb", cx + 0.92, cy - 0.05, 1.03, 3)
    cyl("cup", 0.09, 0.2, (cx + 0.45, cy, 1.13), PLUM, segs=12)
    for k in range(3):               # make-up brushes in a cup
        box(f"cupb{k}", (0.025, 0.025, 0.3), (cx + 0.4 + k * 0.05, cy, 1.3), GOLD, rot=(0, (k - 1) * 0.2, 0))
        box(f"cupt{k}", (0.07, 0.07, 0.09), (cx + 0.37 + k * 0.08, cy, 1.48), [ROSE, CREAM, (190, 140, 120)][k])
    return [], []


def beauty_treat(kind, parent):
    """What the guest gets at the end."""
    if kind == "lipstick":
        cyl("trl1", 0.11, 0.2, (0, 0, 0.1), (50, 44, 60), parent, segs=16)
        cyl("trl2", 0.095, 0.1, (0, 0, 0.25), GOLD, parent, segs=16)
        cyl("trl3", 0.08, 0.2, (0, 0, 0.4), (226, 44, 80), parent, segs=16, r2=0.045)
    elif kind == "cream":
        cyl("trc1", 0.2, 0.2, (0, 0, 0.1), (250, 176, 200), parent, segs=24)
        cyl("trc2", 0.21, 0.09, (0, 0, 0.25), (255, 255, 255), parent, segs=24)
        cyl("trc3", 0.203, 0.05, (0, 0, 0.1), GOLD, parent, segs=24)
    elif kind == "perfume":
        box("trp1", (0.3, 0.16, 0.3), (0, 0, 0.15), (250, 170, 200), parent)
        cyl("trp2", 0.05, 0.07, (0, 0, 0.33), GOLD, parent, segs=12)
        ball("trp3", 0.09, (0, 0, 0.43), GOLD, parent)
    elif kind == "mirror":
        cyl("trm1", 0.2, 0.04, (0, 0, 0.36), GOLD, parent, rot=(math.pi / 2, 0, 0), segs=26)
        cyl("trm2", 0.17, 0.05, (0, 0, 0.36), (200, 224, 240), parent, rot=(math.pi / 2, 0, 0), segs=26)
        box("trm3", (0.06, 0.04, 0.22), (0, 0, 0.07), GOLD, parent)
    else:                        # a shopping bag
        box("trb1", (0.42, 0.24, 0.42), (0, 0, 0.21), ROSE, parent)
        box("trb2", (0.43, 0.25, 0.08), (0, 0, 0.21), GOLD, parent)
        for s in (-1, 1):
            box(f"trb3{s}", (0.03, 0.03, 0.18), (s * 0.1, 0, 0.5), (255, 255, 255), parent)
        box("trb4", (0.23, 0.03, 0.03), (0, 0, 0.59), (255, 255, 255), parent)


# ---------- the actions ----------
# A line filmed with shot "move_<action>" shows both of them doing it, facing the viewers.
GEAR = {}          # per person: action -> things only there during that action
OUTFITS = {}       # per person: 3 sets of clothes for "change"
MIST = {}          # per person: the perfume cloud


def make_gear():
    for k in CAST:
        P, pig = PARTS[k], CAST[k].get("kind") == "pigstyle"
        hp, right = P["head"], P["arms"][1]
        g = GEAR[k] = {}

        def group(action, parent, loc=(0, 0, 0)):
            e = empty(f"{k}_{action}{len(g.get(action, []))}", parent, loc)
            g.setdefault(action, []).append(e)
            return e

        foam = group("wash", hp)
        for j, (x, z, r) in enumerate(((-0.3, 0.3, 0.09), (-0.22, 0.2, 0.07), (0.3, 0.3, 0.09), (0.23, 0.2, 0.07), (0.0, 0.62, 0.07),
                                       (-0.12, 0.64, 0.05), (0.13, 0.65, 0.05))):
            ball(f"{k}fo{j}", r, (x, -0.4, z), (252, 254, 255), foam)
        dots = group("cream", hp)
        for j, (x, z) in enumerate(((-0.29, 0.24), (0.29, 0.24), (0.0, 0.62))):
            box(f"{k}cd{j}", (0.12, 0.03, 0.1), (x, -0.395, z), (255, 255, 255), dots)
        b = group("spray", right, (0, -0.06, -0.7))
        b.rotation_euler = (-1.4, 0, 0)                    # upright while the arm points forward
        box(f"{k}sp1", (0.17, 0.14, 0.2), (0, 0, -0.06), (250, 170, 200), b)
        box(f"{k}sp2", (0.08, 0.08, 0.07), (0, 0, -0.19), GOLD, b)
        MIST[k] = [ball(f"{k}mi{j}", 0.05 + 0.012 * (j % 3), (0, 0, 0), (255, 224, 240), P["root"], emit=0.5) for j in range(9)]
        m = group("mirror", right, (0, -0.06, -0.66))
        m.rotation_euler = (-1.42, 0, 0)
        box(f"{k}mm1", (0.05, 0.05, 0.2), (0, 0, -0.08), GOLD, m)
        cyl(f"{k}mm2", 0.19, 0.04, (0, 0, -0.34), GOLD, m, rot=(math.pi / 2, 0, 0), segs=22)
        cyl(f"{k}mm3", 0.16, 0.06, (0, 0, -0.34), (200, 224, 240), m, rot=(math.pi / 2, 0, 0), segs=22)
        r = group("brush", right, (0, -0.04, -0.64))
        r.rotation_euler = (-2.1, 0, 0)                    # back along the hair
        box(f"{k}bb1", (0.05, 0.05, 0.2), (0, 0, -0.06), PLUM, r)
        box(f"{k}bb2", (0.09, 0.15, 0.24), (0, 0, -0.26), PLUM, r)
        box(f"{k}bb3", (0.07, 0.12, 0.2), (-0.07, 0, -0.26), CREAM, r)
        w = group("catwalk", right, (0, 0, -0.68))
        box(f"{k}wb1", (0.14, 0.4, 0.3), (0, 0, -0.26), GOLD if pig else ROSE, w)
        for d in (-0.1, 0.1):
            box(f"{k}wb2{d}", (0.03, 0.03, 0.14), (0, d, -0.05), CREAM, w)
        for action in ("shades", "catwalk"):
            e = group(action, hp, (0, -0.42, 0.45 if pig else 0.4))
            for s in (-1, 1):
                box(f"{k}{action}l{s}", (0.27, 0.05, 0.2), (s * (0.2 if pig else 0.18), 0, 0.02), (36, 28, 44), e)
                box(f"{k}{action}s{s}", (0.05, 0.01, 0.09), (s * (0.2 if pig else 0.18) - 0.06, -0.03, 0.05), (150, 150, 180), e, rot=(0, 0.4, 0))
                box(f"{k}{action}a{s}", (0.03, 0.4, 0.05), (s * (0.445 if pig else 0.405), 0.2, 0.05), GOLD, e)
            box(f"{k}{action}b", (0.14, 0.05, 0.05), (0, 0, 0.07), GOLD, e)
        body, arm = ((0.94, 0.62, 0.9), (0.3, 0.34, 0.44)) if pig else ((0.82, 0.5, 0.8), (0.27, 0.31, 0.46))
        OUTFITS[k] = []
        for j, (c1, c2) in enumerate((((240, 90, 110), CREAM), ((70, 130, 220), (255, 214, 90)), ((110, 190, 140), (250, 160, 190)))):
            if pig:
                c1, c2 = c2, c1
            e = empty(f"{k}of{j}", P["root"])
            box(f"{k}oft{j}", body, (0, 0, 1.0), c1, e)
            if j == 0:               # stripes
                for q in range(3):
                    box(f"{k}ofs{j}{q}", (body[0] + 0.01, body[1] + 0.01, 0.08), (0, 0, 0.78 + q * 0.22), c2, e)
            elif j == 1:             # a big star on the front
                for a in (0, math.pi / 4):
                    box(f"{k}ofs{j}{a}", (0.28, 0.02, 0.28), (0, -body[1] / 2 - 0.01 - 0.01 * a, 1.05), c2, e, rot=(0, a, 0))
            else:                    # dots
                for q in range(9):
                    box(f"{k}ofs{j}{q}", (0.1, 0.02, 0.1), (-0.26 + (q % 3) * 0.26, -body[1] / 2 - 0.01, 0.74 + (q // 3) * 0.24), c2, e)
            box(f"{k}ofk{j}", (body[0] + 0.12, body[1] + 0.12, 0.2), (0, 0, 0.56), c2, e)
            OUTFITS[k].append([e] + [box(f"{k}ofa{j}{q}", arm, (0, 0, 0), c1, a, pivot=(0, 0, 0.5)) for q, a in enumerate(P["arms"])])


def move_pose(k, t, P):
    """Changes the pose if an action is being filmed; returns the extra things to keyframe."""
    name = shot_at(t)[0]
    mv = name.split("_", 1)[1] if name.startswith("move_") else ""
    extra = []

    def show(obs, size):
        for o in obs:
            o.scale = (size, size, size)
            extra.append((o, ("scale",)))

    now = int(t / 0.95) % 3
    for action, obs in GEAR[k].items():
        show(obs, 1.0 if action == mv else 0.001)
    for j, obs in enumerate(OUTFITS[k]):
        show(obs, max(0.001, min(1.06, ease_back((t % 0.95) / 0.2))) if mv == "change" and j == now else 0.001)
    pig = CAST[k].get("kind") == "pigstyle"
    side = near(k)
    t = t if pig else t - 0.12                             # the guest follows the stylist
    for j, o in enumerate(MIST[k]):                        # perfume cloud, beside the neck
        q = (t * 1.1 + j * 0.11) % 1.0
        o.location = (0.42 + 0.16 * math.sin(j * 2.4) * q, -0.62 + 0.2 * math.cos(j * 1.7) * q, 1.5 + (0.1 + 0.05 * (j % 4)) * q * 3)
        s = max(0.001, math.sin(math.pi * q)) if mv == "spray" else 0.001
        o.scale = (s, s, s)
        extra.append((o, ("location", "scale")))
    if not mv:
        return extra
    x, y, z = 1.0 * side, HOME[k][1] - 0.1, 0.0
    tilt = turn = lean = 0.0
    legs, arms = [[0.0, 0.0], [0.0, 0.0]], [[0.0, 0.0, 0.0], [0.0, 0.0, 0.0]]
    nod = look = roll = 0.0
    hip = lambda s: [0.35, -s * 0.62, 0.0]                 # hand on the hip
    if mv == "wash":
        for s, a in zip((-1, 1), arms):
            a[:] = [-2.0 - 0.16 * math.sin(t * 9 + s), 0.0, -s * (0.56 + 0.08 * math.cos(t * 9))]
        nod = 0.08 + 0.05 * math.sin(t * 4.5)
        for eye in P["eyes"]:
            eye.scale = (1, 1, 0.12)
    elif mv == "cream":
        for s, a in zip((-1, 1), arms):
            a[:] = [-1.98 + 0.12 * math.sin(t * 6), 0.0, -s * (0.52 + 0.12 * math.cos(t * 6))]
        look = 0.14 * math.sin(t * 1.5)
    elif mv == "spray":
        arms[1] = [-1.75, 0.0, -0.12 + 0.06 * math.sin(t * 13)]
        arms[0] = hip(-1)
        roll = -0.16
        look = -0.12
    elif mv == "mirror":
        arms[1] = [-1.72 + 0.05 * math.sin(t * 2), 0.0, 0.1]
        arms[0] = [-1.9 + 0.15 * math.sin(t * 3), 0.0, 0.5] if math.sin(t * 1.1) > 0 else hip(-1)
        look = -0.3 + 0.28 * math.sin(t * 1.6)
        roll = 0.1 * math.sin(t * 1.6)
    elif mv == "brush":
        q = (t % 1.1) / 1.1
        arms[1] = [-2.35 + 0.6 * smooth(q / 0.75) - 0.6 * smooth((q - 0.75) / 0.25), 0.0, 0.08]
        arms[0] = hip(-1)
        roll = 0.12
    elif mv == "catwalk":                                  # to the front and back again
        q = (t / 4.4) % 1.0
        x = 0.92 * side
        out = smooth(q / 0.4) * (1 - smooth((q - 0.52) / 0.4))
        y = 0.35 - 1.0 * out
        turn = math.pi * (smooth((q - 0.44) / 0.09) + smooth((q - 0.91) / 0.09))
        ph = math.tau * t / 0.85
        moving = 1.0 if q < 0.42 or 0.52 < q < 0.92 else 0.0
        z = 0.04 * abs(math.sin(ph)) * moving
        for s, a, l in zip((-1, 1), arms, legs):
            l[0] = 0.55 * s * math.sin(ph) * moving
            a[0] = -0.45 * s * math.sin(ph) * moving
            a[1] = -s * 0.12
        if not moving:
            arms[0] = hip(-1)
        lean = 0.05 * math.sin(ph) * moving
    elif mv == "twirl":
        q = (t % 2.6) / 2.6
        turn = math.tau * smooth(q / 0.6)
        z = 0.06 * math.sin(math.pi * clamp(q / 0.6))
        up = smooth(q / 0.15) * (1 - smooth((q - 0.6) / 0.15))
        for s, a in zip((-1, 1), arms):
            a[1] = -s * (0.5 + 0.9 * up)
    else:                                                  # "pose", "change", "shades": strike a pose, then the next
        beat = 0.95 if mv == "change" else 1.3
        n, g = int(t / beat) % 3, smooth((t % beat) / 0.25)
        sets = ((hip(-1), hip(1), 0.1, 0.0), (hip(-1), [0.0, -2.5, 0.0], -0.12, 0.3), ([0.0, 2.2, 0.0], hip(1), 0.12, -0.3))
        old, new = sets[(n - 1) % 3], sets[n]
        for i in (0, 1):
            arms[i] = [u + (v - u) * g for u, v in zip(old[i], new[i])]
        roll = old[2] + (new[2] - old[2]) * g
        turn = old[3] + (new[3] - old[3]) * g
        legs[0][1], legs[1][1] = 0.1, -0.1
    P["root"].location = (x, y, z)
    P["root"].rotation_euler = (tilt, lean, turn)
    P["head"].rotation_euler = (nod + P["head"].rotation_euler[0], roll, look)
    for leg, l in zip(P["legs"], legs):
        leg.rotation_euler = (l[0], l[1], 0)
    for arm, a in zip(P["arms"], arms):
        arm.rotation_euler = a
    return extra


def move_view(name, p):
    """Both of them, in this clip's camera style; closer for things done to the face or hair."""
    e = smooth(p)
    if name.split("_", 1)[1] in ("wash", "cream", "spray", "mirror", "brush"):
        if CAM == "orbit":
            return around(0, 0.1, 5.7, FLIP * (24 - 44 * e), 1.8), (0, 0.1, 1.45), 32, 4.0
        if CAM == "hero":
            return (FLIP * (0.8 - 0.7 * p), -5.5 + 0.3 * p, 0.95), (0, 0.1, 1.55), 31, 4.0
        if CAM == "diorama":
            return (FLIP * (1.7 - 0.5 * p), -5.9 + 0.3 * p, 3.9), (0, 0.15, 1.25), 38, 2.4
        return (FLIP * (0.4 - 0.6 * p), -5.7 + 0.3 * p, 1.8), (0, 0.1, 1.45), 32, 4.0
    if CAM == "orbit":
        return around(0, 0.0, 6.2, FLIP * (24 - 44 * e), 1.7), (0, 0.0, 1.32), 32, 5.6
    if CAM == "hero":
        return (FLIP * (0.9 - 0.8 * p), -5.9 + 0.3 * p, 0.6), (0, 0.0, 1.42), 30, 5.6
    if CAM == "diorama":
        return (FLIP * (2.8 - 0.6 * p), -6.8 + 0.4 * p, 4.6), (0, 0.0, 1.05), 45, 2.4
    return (FLIP * (0.4 - 0.6 * p), -6.4 + 0.5 * p, 1.7), (0, 0.0, 1.3), 32, 5.6

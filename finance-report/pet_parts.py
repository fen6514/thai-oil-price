# Extra parts for the PETS channel. food_scene.py loads this file into itself (exec) when the
# timeline's look says channel = "pets", so everything here can use its box(), cyl(), rnd, LOOK ...
# Contains: 3 more places, หมอหมู (pig vet), the pets, the exam table, treats, pet acting.

TEAL, TEAL2, MINT = (60, 170, 170), (40, 130, 136), (190, 232, 222)
FUR = {   # main colour, second colour - a clip picks one with LOOK["pet"]["coat"]
    "dog": [((214, 150, 84), (250, 232, 206)), ((250, 244, 232), (150, 100, 66)), ((92, 70, 60), (226, 180, 130)),
            ((240, 200, 130), (255, 246, 226))],
    "cat": [((240, 156, 80), (255, 236, 212)), ((120, 124, 140), (236, 236, 240)), ((250, 246, 238), (240, 170, 100)),
            ((58, 54, 66), (244, 244, 244))],
    "rabbit": [((248, 244, 240), (250, 190, 200)), ((184, 146, 112), (250, 226, 206)), ((150, 150, 162), (246, 200, 206))],
    "hamster": [((236, 176, 104), (255, 244, 226)), ((206, 196, 188), (255, 250, 244))],
    "parrot": [((70, 190, 90), (250, 210, 60)), ((60, 140, 230), (250, 200, 60)), ((230, 70, 70), (60, 120, 220))],
    "turtle": [((110, 170, 90), (150, 110, 66)), ((130, 180, 110), (90, 130, 80))],
    "fish": [((255, 140, 50), (255, 240, 220)), ((240, 80, 70), (255, 230, 210))],
}
PET = LOOK.get("pet", {"kind": "dog", "coat": 0})


# ---------- places ----------
def room(wall, floor_a, floor_b, trim=(250, 248, 242), windows=(-3.4, 3.6), curtain=(250, 180, 90)):
    """A big bright room without a ceiling."""
    tiles = {0: [], 1: []}
    for a in range(-7, 7):
        for b in range(-14, 6):
            tiles[(a + b) % 2].append(((a + 0.5, b + 0.5, 0.0), (1, 1, 0.1)))
    cubes("tileA", tiles[0], floor_a, loc=(0, 0, -0.05))
    cubes("tileB", tiles[1], floor_b, loc=(0, 0, -0.05))
    box("under", (300, 300, 0.1), (0, 0, -0.3), (190, 200, 180))
    dark = tuple(int(c * 0.88) for c in wall)
    box("wb", (14.2, 0.2, 5), (0, 5.9, 2.5), wall)
    box("wf", (14.2, 0.2, 5), (0, -14.0, 2.5), wall)
    box("wbt", (14.2, 0.24, 0.5), (0, 5.88, 0.25), trim)
    for s in (-1, 1):
        box(f"ws{s}", (0.2, 20, 5), (s * 7.0, -4, 2.5), dark)
        box(f"wst{s}", (0.24, 20, 0.5), (s * 6.98, -4, 0.25), trim)
    for x in windows:
        box(f"wfr{x}", (2.6, 0.12, 2.0), (x, 5.76, 2.9), trim)
        box(f"wgl{x}", (2.3, 0.14, 1.7), (x, 5.74, 2.9), (150, 214, 250), emit=1.2)
        box(f"wgr{x}", (2.3, 0.15, 0.5), (x, 5.73, 2.3), (110, 190, 100), emit=0.7)
        box(f"wmi{x}", (0.1, 0.17, 1.8), (x, 5.72, 2.9), trim)
        for s in (-1, 1):
            box(f"wcu{x}{s}", (0.5, 0.16, 2.3), (x + s * 1.35, 5.66, 2.85), curtain)


def paw(name, x, y, z, s, colour, emit=0.0):
    """A paw print standing up, facing the camera (-y)."""
    box(f"{name}pad", (0.34 * s, 0.05, 0.28 * s), (x, y, z - 0.08 * s), colour, emit=emit)
    for k, (dx, dz) in enumerate(((-0.24, 0.1), (-0.09, 0.22), (0.09, 0.22), (0.24, 0.1))):
        box(f"{name}toe{k}", (0.12 * s, 0.05, 0.14 * s), (x + dx * s, y, z + dz * s), colour, emit=emit)


def still_pet(name, kind, loc, turn=0.0, coat=0, size=1.0):
    """A pet that only sits in the background."""
    P = pet(name, kind, coat)
    P["root"].location, P["root"].rotation_euler, P["root"].scale = loc, (0, 0, turn), (size,) * 3


def pot_plant(x, y, s=1.0):
    cyl(f"pp{x}{y}", 0.26 * s, 0.5 * s, (x, y, 0.25 * s), (240, 236, 226), r2=0.32 * s, segs=14)
    for k in range(7):
        box(f"ppl{x}{y}{k}", (0.16 * s, 0.42 * s, 1.0 * s), (x + 0.2 * s * math.cos(k), y + 0.2 * s * math.sin(k), 0.95 * s),
            (70, 150, 84) if k % 2 else (100, 176, 100), rot=(0.4 * math.sin(k), 0.4 * math.cos(k), k))


def clinic():
    """หมอหมู's animal clinic: mint walls, cages with little patients, shelves, a waiting bench."""
    room(rnd.choice([MINT, (206, 224, 246), (250, 224, 206)]), (244, 246, 244), (176, 218, 212), curtain=TEAL)
    for col in range(4):              # cages along the back wall
        for row in range(2):
            x, z = -1.2 + col * 0.9, 0.55 + row * 1.0
            box(f"cg{col}{row}", (0.86, 0.7, 0.95), (x, 5.4, z), (226, 230, 236))
            box(f"cgi{col}{row}", (0.74, 0.1, 0.8), (x, 5.03, z), (96, 110, 124))
            for b in range(4):
                box(f"cgb{col}{row}{b}", (0.03, 0.03, 0.8), (x - 0.27 + b * 0.18, 4.9, z), (236, 238, 242))
    for k, kind in enumerate(("cat", "rabbit", "hamster")):
        still_pet(f"cp{k}", kind, (-0.75 + k * 0.9, 5.3, 2.02), rnd.uniform(-0.4, 0.4), k + 1, 0.9)
    paw("wallpaw", -5.6, 5.74, 3.3, 2.2, TEAL)
    for s in (-1, 1):
        for z in (2.0, 2.9):
            box(f"sh{z}{s}", (0.5, 4.0, 0.1), (s * 6.65, -2.4, z), (250, 250, 250))
            for k in range(6):
                cyl(f"med{z}{s}{k}", 0.15, 0.36, (s * 6.6, -4.1 + k * 0.7, z + 0.23),
                    rnd.choice([(250, 250, 250), (90, 180, 220), (240, 120, 110), (250, 200, 90), (130, 200, 130)]), segs=12)
    for k in range(3):                # waiting chairs
        for s in (-1, 1):
            y = -7.5 + k * 1.1
            box(f"ch{s}{k}", (0.8, 0.9, 0.14), (s * 5.9, y, 0.55), [(250, 190, 80), TEAL, (240, 130, 130)][k])
            box(f"chb{s}{k}", (0.14, 0.9, 0.8), (s * 6.3, y, 0.95), [(250, 190, 80), TEAL, (240, 130, 130)][k])
            box(f"chl{s}{k}", (0.5, 0.5, 0.5), (s * 5.95, y, 0.25), (190, 196, 204))
    still_pet("wait", "dog", (-4.7, -6.2, 0), 0.9, 2)
    pot_plant(-6.0, 3.6, 1.3)
    pot_plant(5.9, 3.9, 1.3)
    box("poster", (1.2, 0.06, 1.5), (5.9, 5.76, 3.0), (255, 252, 244))
    for dx, dz, w in ((-0.18, 0.1, 0.34), (0.18, 0.1, 0.34), (0, -0.08, 0.5), (0, -0.28, 0.24)):   # a heart
        box(f"hrt{dx}{dz}", (w, 0.05, 0.24), (5.9 + dx, 5.71, 3.1 + dz), (240, 90, 100))


def living():
    """A cosy living room: sofa, rug, cat tree, plants."""
    room(rnd.choice([(250, 220, 170), (214, 206, 240), (244, 200, 186), (190, 216, 232)]), (196, 146, 100), (184, 134, 90),
         curtain=rnd.choice([(240, 130, 110), (90, 150, 190)]))
    rug = rnd.choice([(240, 130, 130), (110, 180, 200), (250, 200, 110)])
    cyl("rug", 2.9, 0.03, (0, -0.8, 0.02), rug, segs=32)
    cyl("rug2", 2.2, 0.03, (0, -0.8, 0.035), (252, 244, 230), segs=32)
    sofa = rnd.choice([(90, 150, 170), (236, 150, 90), (150, 120, 190)])
    box("sofa", (3.6, 1.1, 0.5), (-3.6, 4.6, 0.45), sofa)
    box("sofab", (3.6, 0.4, 1.2), (-3.6, 5.2, 0.9), sofa)
    for s in (-1, 1):
        box(f"sofaa{s}", (0.4, 1.2, 0.85), (-3.6 + s * 1.8, 4.6, 0.6), tuple(int(c * 0.88) for c in sofa))
        box(f"cush{s}", (0.6, 0.24, 0.55), (-3.6 + s * 1.1, 4.75, 0.98), (255, 226, 130), rot=(-0.25, 0, s * 0.2))
    still_pet("sofacat", "cat", (-3.5, 4.4, 0.7), 0.2, 1)
    for k, (z, w) in enumerate(((0.06, 1.2), (1.1, 0.9), (2.1, 0.8))):       # cat tree
        box(f"ctp{k}", (w, w, 0.12), (4.7, 4.3, z), (230, 210, 184))
    cyl("ctpole", 0.13, 2.1, (4.7, 4.3, 1.05), (206, 170, 120), segs=12)
    still_pet("treecat", "cat", (4.7, 4.2, 2.16), -0.3, 2, 0.9)
    box("cthouse", (0.7, 0.7, 0.7), (4.7, 4.35, 0.48), (214, 180, 140))
    for k in range(3):
        box(f"frm{k}", (0.7, 0.06, 0.9), (-0.7 + k * 0.9, 5.76, 3.1 + 0.2 * (k % 2)), (120, 80, 56))
        box(f"frp{k}", (0.54, 0.07, 0.74), (-0.7 + k * 0.9, 5.74, 3.1 + 0.2 * (k % 2)), [(255, 220, 150), MINT, (250, 190, 190)][k])
        paw(f"frw{k}", -0.7 + k * 0.9, 5.68, 3.08 + 0.2 * (k % 2), 0.7, (110, 80, 70))
    for s in (-1, 1):
        box(f"shelf{s}", (0.6, 2.6, 2.2), (s * 6.6, -4.5, 1.1), (160, 112, 74))
        for r in range(3):
            for k in range(7):
                box(f"bk{s}{r}{k}", (0.2, 0.22, 0.5), (s * 6.28, -5.5 + k * 0.32, 0.4 + r * 0.7), rnd.choice(AWNING))
        cyl(f"lampp{s}", 0.04, 1.9, (s * 5.9, -9.5, 0.95), (90, 80, 80), segs=8)
        cyl(f"lamps{s}", 0.42, 0.5, (s * 5.9, -9.5, 2.0), (255, 226, 160), r2=0.26, segs=16, emit=1.5)
    pot_plant(-6.1, 2.4, 1.4)
    pot_plant(6.0, 1.6, 1.2)
    ball("toy1", 0.16, (-2.9, -2.4, 0.16), (240, 90, 90))
    ball("toy2", 0.13, (3.1, -3.4, 0.13), (90, 170, 240))


def park():
    """A sunny dog park: trees, a pond with ducks, jumps, a kennel."""
    global FOLK_LANES
    FOLK_LANES = [5.2, 6.4]
    box("grass", (400, 400, 0.2), (0, 0, -0.1), (120, 186, 92))
    box("path", (7.6, 60, 0.03), (0, -8, 0.015), (232, 208, 164))
    box("path2", (90, 2.6, 0.03), (0, 5.8, 0.02), (232, 208, 164))
    pond = cyl("pond", 4.0, 0.05, (-9.5, -7.5, 0.03), (90, 170, 210), segs=30)
    pond.data.materials[0] = mat((90, 170, 210), rough=0.12)
    for k in range(3):                # ducks
        x, y = -8.4 - k * 0.9, -6.8 - (k % 2) * 1.2
        box(f"duck{k}", (0.32, 0.5, 0.24), (x, y, 0.2), (255, 250, 236))
        box(f"duckh{k}", (0.2, 0.2, 0.22), (x, y - 0.2, 0.44), (255, 250, 236))
        box(f"duckb{k}", (0.12, 0.12, 0.06), (x, y - 0.36, 0.42), (250, 160, 50))
    for k, (x, y, s) in enumerate(((-6.6, 1.6, 1.3), (7.0, -2.2, 1.4), (-7.0, 9.5, 1.5), (3.4, 11.5, 1.6), (9.5, 8.5, 1.4),
                                   (-13, 3, 1.6), (13, 2, 1.5), (7.5, -11, 1.5), (-7.5, -14, 1.4), (13, -9, 1.6), (-2.5, 14, 1.7),
                                   (4, -26, 1.7), (-3, -27, 1.6))):
        tree(x, y, s, rnd.choice([(90, 176, 84), (70, 156, 84), (150, 190, 80), (250, 170, 190)]))
    for k, (y, colour) in enumerate(((-3.6, (240, 90, 80)), (-6.2, (70, 140, 230)), (-8.8, (250, 190, 60)))):   # agility jumps
        for dx in (-0.8, 0.8):
            box(f"jp{k}{dx}", (0.14, 0.14, 1.0), (5.6 + dx, y, 0.5), (250, 250, 250))
        box(f"jb{k}", (1.6, 0.1, 0.12), (5.6, y, 0.55), colour)
    box("ken", (1.5, 1.4, 1.1), (-5.6, -2.2, 0.55), (226, 120, 90))
    box("kend", (0.06, 0.7, 0.8), (-4.83, -2.2, 0.42), (70, 44, 40))
    for k in range(4):
        box(f"kenr{k}", (1.8 - k * 0.42, 1.7, 0.24), (-5.6, -2.2, 1.2 + k * 0.22), (90, 130, 170))
    still_pet("kendog", "dog", (-4.5, -3.4, 0), 0.7, 1)
    for s in (-1, 1):                 # benches and flowers
        box(f"bn{s}", (0.6, 2.0, 0.12), (s * 4.6, -11.5, 0.5), WOOD)
        box(f"bnb{s}", (0.1, 2.0, 0.6), (s * 4.95, -11.5, 0.9), WOOD)
        box(f"bnl{s}", (0.4, 1.6, 0.45), (s * 4.6, -11.5, 0.23), (110, 110, 120))
        cubes(f"flw{s}", [((s * rnd.uniform(4.0, 4.6), rnd.uniform(-10, 3), 0.13), (0.1, 0.1, 0.22)) for _ in range(46)],
              (250, 120, 160) if s < 0 else (255, 230, 110))
    for k, (x, y, w, h) in enumerate(((-22, 40, 7, 9), (-13, 44, 8, 13), (-3, 42, 7, 10), (7, 45, 8, 14), (17, 41, 7, 9),
                                      (-14, -48, 8, 11), (0, -50, 8, 13), (13, -47, 7, 9))):       # the city far away
        box(f"far{k}", (w, 5, h), (x, y, h / 2), [(176, 200, 220), (196, 206, 226), (220, 206, 200)][k % 3])
    for x, y, z in ((-22, 80, 30), (12, 90, 36), (36, 70, 26), (-20, -80, 30), (18, -84, 34)):
        cloud(x, y, z, 2.3)


# ---------- the pets (blocky; face -y) ----------
def pet(key, kind, coat=0, stand=False):
    main, second = FUR[kind][coat % len(FUR[kind])]
    dark, pink = (30, 22, 28), (244, 160, 170)
    root = empty(key)
    P = {"root": root, "legs": [], "eyes": [], "tail": None, "head": None, "wings": [], "kind": kind}

    def legs(places, size, colour):
        for k, (x, y) in enumerate(places):
            P["legs"].append(box(f"{key}leg{k}", size, (x, y, size[2]), colour, root, pivot=(0, 0, 0.5)))

    def face(hp, w, y, z, eye=(0.07, 0.02, 0.1)):
        for s in (-1, 1):
            e = box(f"{key}eye{s}", eye, (s * w, y, z), dark, hp)
            box(f"{key}shn{s}", (eye[0] * 0.4, 0.01, eye[2] * 0.35), (0.012, -0.012, 0.02), (255, 255, 255), e)
            P["eyes"].append(e)

    if kind == "dog":
        legs(((-0.13, -0.22), (0.13, -0.22), (-0.13, 0.24), (0.13, 0.24)), (0.13, 0.14, 0.28), second)
        box(f"{key}body", (0.4, 0.66, 0.34), (0, 0.02, 0.44), main, root)
        box(f"{key}belly", (0.34, 0.5, 0.06), (0, -0.02, 0.27), second, root)
        box(f"{key}collar", (0.32, 0.12, 0.3), (0, -0.33, 0.56), (230, 60, 70), root)
        hp = P["head"] = empty(f"{key}neck", root, (0, -0.36, 0.62))
        box(f"{key}head", (0.46, 0.38, 0.4), (0, -0.04, 0.16), main, hp)
        box(f"{key}snout", (0.24, 0.18, 0.18), (0, -0.3, 0.07), second, hp)
        box(f"{key}nose", (0.1, 0.05, 0.07), (0, -0.4, 0.14), dark, hp)
        box(f"{key}tongue", (0.09, 0.05, 0.12), (0.02, -0.38, -0.04), (250, 110, 130), hp)
        for s in (-1, 1):
            box(f"{key}ear{s}", (0.09, 0.2, 0.32), (s * 0.27, 0.0, 0.16), tuple(int(c * 0.72) for c in main), hp, rot=(0, -s * 0.14, 0))
        face(hp, 0.12, -0.24, 0.24)
        P["tail"] = box(f"{key}tail", (0.09, 0.09, 0.36), (0, 0.33, 0.56), main, root, pivot=(0, 0, -0.5))
    elif kind == "cat":
        legs(((-0.1, -0.18), (0.1, -0.18), (-0.1, 0.2), (0.1, 0.2)), (0.1, 0.11, 0.24), second)
        box(f"{key}body", (0.32, 0.56, 0.28), (0, 0.02, 0.37), main, root)
        for k in range(3):
            box(f"{key}str{k}", (0.33, 0.06, 0.12), (0, -0.08 + k * 0.14, 0.46), tuple(int(c * 0.78) for c in main), root)
        box(f"{key}bell", (0.08, 0.06, 0.08), (0, -0.34, 0.42), (255, 210, 60), root)
        hp = P["head"] = empty(f"{key}neck", root, (0, -0.3, 0.5))
        box(f"{key}head", (0.44, 0.34, 0.34), (0, -0.02, 0.14), main, hp)
        box(f"{key}muz", (0.22, 0.05, 0.12), (0, -0.2, 0.05), second, hp)
        box(f"{key}nose", (0.06, 0.03, 0.04), (0, -0.23, 0.1), pink, hp)
        for s in (-1, 1):
            box(f"{key}ear{s}", (0.17, 0.08, 0.17), (s * 0.14, 0.02, 0.31), main, hp, rot=(0, math.radians(45), 0))
            box(f"{key}eari{s}", (0.1, 0.02, 0.1), (s * 0.14, -0.025, 0.31), pink, hp, rot=(0, math.radians(45), 0))
            for w in (0.03, 0.09):
                box(f"{key}wh{s}{w}", (0.18, 0.012, 0.012), (s * 0.22, -0.2, w), (250, 250, 250), hp, rot=(0, s * (0.06 - w) * 3, 0))
        face(hp, 0.11, -0.195, 0.18, (0.08, 0.02, 0.1))
        P["tail"] = box(f"{key}tail", (0.07, 0.07, 0.5), (0, 0.28, 0.44), main, root, pivot=(0, 0, -0.5))
    elif kind in ("rabbit", "hamster"):
        small = kind == "hamster"
        legs(((-0.1, -0.12), (0.1, -0.12), (-0.12, 0.12), (0.12, 0.12)), (0.11, 0.16, 0.1), second)
        box(f"{key}body", (0.36, 0.44, 0.34), (0, 0.04, 0.27), main, root)
        box(f"{key}belly", (0.26, 0.04, 0.24), (0, -0.19, 0.24), second, root)
        hp = P["head"] = empty(f"{key}neck", root, (0, -0.16, 0.4))
        box(f"{key}head", (0.36, 0.3, 0.28), (0, -0.04, 0.1), main, hp)
        box(f"{key}muz", (0.16, 0.05, 0.1), (0, -0.2, 0.05), second if small else (255, 255, 255), hp)
        box(f"{key}nose", (0.05, 0.03, 0.04), (0, -0.23, 0.09), pink, hp)
        box(f"{key}teeth", (0.06, 0.02, 0.06), (0, -0.22, -0.02), (255, 255, 255), hp)
        for s in (-1, 1):
            if small:
                box(f"{key}ear{s}", (0.11, 0.05, 0.11), (s * 0.14, 0.02, 0.27), pink, hp)
                box(f"{key}chk{s}", (0.13, 0.2, 0.17), (s * 0.19, -0.08, 0.04), second, hp)     # full cheeks
            else:
                box(f"{key}ear{s}", (0.1, 0.06, 0.4), (s * 0.09, 0.04, 0.42), main, hp, rot=(0, s * 0.14, 0))
                box(f"{key}eari{s}", (0.05, 0.02, 0.3), (s * 0.09, 0.0, 0.42), second, hp, rot=(0, s * 0.14, 0))
        face(hp, 0.11, -0.195, 0.16)
        P["tail"] = box(f"{key}tail", (0.12, 0.12, 0.12), (0, 0.3, 0.26), second, root)
    elif kind == "parrot":
        legs(((-0.07, 0), (0.07, 0)), (0.05, 0.1, 0.1), (240, 160, 70))
        box(f"{key}body", (0.3, 0.28, 0.4), (0, 0.02, 0.3), main, root, rot=(-0.15, 0, 0))
        box(f"{key}chest", (0.22, 0.04, 0.28), (0, -0.14, 0.3), second, root, rot=(-0.15, 0, 0))
        hp = P["head"] = empty(f"{key}neck", root, (0, -0.02, 0.5))
        box(f"{key}head", (0.32, 0.3, 0.28), (0, -0.02, 0.12), main, hp)
        box(f"{key}beak", (0.12, 0.14, 0.12), (0, -0.23, 0.08), (250, 170, 60), hp)
        box(f"{key}beakt", (0.1, 0.08, 0.08), (0, -0.28, 0.01), (220, 130, 40), hp)
        for k in range(3):
            box(f"{key}crest{k}", (0.06, 0.12, 0.16), (0, -0.04 + k * 0.08, 0.32 - k * 0.02), second, hp, rot=(0.4, 0, 0))
        face(hp, 0.17, -0.1, 0.16, (0.02, 0.09, 0.1))
        for s in (-1, 1):
            P["wings"].append(box(f"{key}wing{s}", (0.07, 0.24, 0.36), (s * 0.17, 0.05, 0.46), second, root, pivot=(0, 0, 0.5)))
        P["tail"] = box(f"{key}tail", (0.14, 0.07, 0.36), (0, 0.18, 0.2), second, root, pivot=(0, 0, 0.5), rot=(0.7, 0, 0))
    elif kind == "turtle":
        legs(((-0.24, -0.2), (0.24, -0.2), (-0.24, 0.22), (0.24, 0.22)), (0.15, 0.17, 0.14), main)
        for k in range(4):
            box(f"{key}sh{k}", (0.62 - k * 0.13, 0.7 - k * 0.14, 0.12), (0, 0.02, 0.18 + k * 0.1),
                second if k % 2 == 0 else tuple(min(255, int(c * 1.2)) for c in second), root)
        hp = P["head"] = empty(f"{key}neck", root, (0, -0.36, 0.24))
        box(f"{key}head", (0.28, 0.28, 0.26), (0, -0.08, 0.08), main, hp)
        box(f"{key}smile", (0.14, 0.02, 0.025), (0, -0.225, 0.02), dark, hp)
        face(hp, 0.09, -0.225, 0.13, (0.06, 0.02, 0.09))
        P["tail"] = box(f"{key}tail", (0.08, 0.16, 0.08), (0, 0.42, 0.14), main, root)
    else:                                    # goldfish in a little open tank (on a stool when on the floor)
        z = 0.42 if stand else 0.0
        if stand:
            box(f"{key}seat", (0.78, 0.5, 0.07), (0, 0, 0.385), WOOD, root)
            for x in (-0.32, 0.32):
                for y in (-0.18, 0.18):
                    box(f"{key}sl{x}{y}", (0.07, 0.07, 0.36), (x, y, 0.18), WOOD2, root)
        box(f"{key}base", (0.72, 0.44, 0.06), (0, 0, z + 0.03), (236, 206, 140), root)
        box(f"{key}back", (0.72, 0.03, 0.52), (0, 0.2, z + 0.3), (120, 200, 236), root, emit=0.5)
        for s in (-1, 1):
            box(f"{key}side{s}", (0.03, 0.42, 0.52), (s * 0.35, 0, z + 0.3), (150, 214, 240), root)
            box(f"{key}weed{s}", (0.05, 0.05, 0.3), (s * 0.25, 0.1, z + 0.2), (80, 180, 90), root, rot=(0, s * 0.2, 0))
        box(f"{key}rim", (0.76, 0.05, 0.05), (0, -0.2, z + 0.57), (90, 110, 130), root)
        for k in range(3):
            ball(f"{key}bub{k}", 0.025, (0.2 - k * 0.05, -0.02, z + 0.3 + k * 0.09), (250, 255, 255), root)
        hp = P["head"] = empty(f"{key}neck", root, (0, -0.04, z + 0.3))
        box(f"{key}fish", (0.2, 0.26, 0.2), (0, -0.02, 0), main, hp)
        box(f"{key}fin", (0.04, 0.16, 0.12), (0, 0.02, 0.14), second, hp)
        for s in (-1, 1):
            box(f"{key}pf{s}", (0.12, 0.1, 0.03), (s * 0.14, 0.02, -0.03), second, hp, rot=(0, s * 0.4, 0))
        face(hp, 0.105, -0.08, 0.04, (0.02, 0.07, 0.08))
        P["tail"] = box(f"{key}tail", (0.05, 0.18, 0.2), (0, 0.18, 0.02), second, hp)
    return P


# ---------- หมอหมู, the pig vet ----------
def pig_vet(key):
    skin, dark, coatc = (250, 192, 192), (236, 148, 154), (250, 252, 252)
    root = empty(key)
    P = {"root": root, "legs": [], "arms": [], "eyes": []}
    for s in (-1, 1):
        leg = box(f"{key}leg{s}", (0.32, 0.34, 0.58), (s * 0.2, 0, 0.58), TEAL2, root, pivot=(0, 0, 0.5))
        box(f"{key}shoe{s}", (0.34, 0.42, 0.12), (0, -0.04, -0.53), (250, 250, 250), leg)
        P["legs"].append(leg)
    box(f"{key}shirt", (0.3, 0.5, 0.8), (0, -0.01, 0.99), TEAL, root)
    for s in (-1, 1):                                    # open white coat
        box(f"{key}coat{s}", (0.3, 0.52, 0.92), (s * 0.28, 0, 0.94), coatc, root)
        box(f"{key}lap{s}", (0.1, 0.04, 0.34), (s * 0.14, -0.27, 1.2), (222, 232, 236), root, rot=(0, -s * 0.25, 0))
        box(f"{key}stet{s}", (0.05, 0.05, 0.4), (s * 0.15, -0.3, 1.18), (50, 56, 70), root, rot=(0, -s * 0.2, 0))
    cyl(f"{key}stetd", 0.08, 0.05, (0.06, -0.32, 0.95), (210, 216, 226), root, rot=(math.pi / 2, 0, 0), segs=14)
    box(f"{key}pocket", (0.18, 0.02, 0.14), (0.27, -0.27, 0.78), (226, 234, 238), root)
    box(f"{key}badge", (0.12, 0.02, 0.09), (-0.27, -0.27, 1.12), (255, 140, 150), root)
    for k, (x, z) in enumerate(((0, 0.8), (0.07, 0.86), (0, 0.92), (-0.05, 0.86))):       # curly tail
        box(f"{key}tail{k}", (0.08, 0.08, 0.08), (x, 0.3 + k * 0.035, z), dark, root)
    for s in (-1, 1):
        arm = box(f"{key}arm{s}", (0.24, 0.28, 0.52), (s * 0.55, 0, 1.36), coatc, root, pivot=(0, 0, 0.5))
        box(f"{key}hand{s}", (0.22, 0.26, 0.16), (0, 0, -0.6), skin, arm)
        P["arms"].append(arm)
    hp = P["head"] = empty(f"{key}neck", root, (0, 0, 1.42))
    box(f"{key}head", (0.86, 0.76, 0.72), (0, 0, 0.36), skin, hp)
    box(f"{key}snout", (0.36, 0.14, 0.24), (0, -0.43, 0.3), dark, hp)
    for s in (-1, 1):
        box(f"{key}nostril{s}", (0.07, 0.02, 0.1), (s * 0.08, -0.505, 0.3), (110, 40, 60), hp)
        eye = box(f"{key}eye{s}", (0.11, 0.03, 0.16), (s * 0.21, -0.385, 0.5), (30, 20, 26), hp)
        box(f"{key}shine{s}", (0.04, 0.01, 0.055), (0.025, -0.018, 0.035), (255, 255, 255), eye)
        P["eyes"].append(eye)
        box(f"{key}cheek{s}", (0.13, 0.02, 0.07), (s * 0.33, -0.382, 0.27), (242, 118, 140), hp)
        ear = box(f"{key}ear{s}", (0.26, 0.12, 0.26), (s * 0.42, 0.02, 0.68), dark, hp, rot=(0, s * 0.5, 0))
        box(f"{key}eari{s}", (0.14, 0.02, 0.14), (0, -0.065, 0), (252, 206, 206), ear)
    P["mouth"] = box(f"{key}mouth", (0.16, 0.03, 0.05), (0, -0.385, 0.1), (110, 30, 46), hp)
    box(f"{key}cap", (0.62, 0.6, 0.18), (0, 0.04, 0.8), TEAL, hp)                      # little doctor's cap
    box(f"{key}capm", (0.18, 0.02, 0.06), (0, -0.27, 0.81), (255, 255, 255), hp)
    box(f"{key}capn", (0.06, 0.02, 0.16), (0, -0.272, 0.81), (255, 255, 255), hp)
    return P


# ---------- the exam table and what happens on it ----------
TABLE = (WOK[0] + 0.26 * SIDE, 1.12, 1.09)


def pet_counter():
    """Returns (flames, steam): no flames here; bubbles or little hearts go up instead of steam."""
    indoor = PLACE in ("clinic", "living")
    cx, cy = 0.9 * SIDE, STALL_Y + 0.1
    if indoor:
        box("ptable", (2.7, 0.8, 1.0), (cx, cy, 0.5), (250, 250, 248))
        for k in range(4):
            box(f"pdr{k}", (0.58, 0.03, 0.7), (cx - 0.98 + k * 0.65, cy - 0.41, 0.5), TEAL if k % 2 else MINT)
        box("ptop", (2.9, 0.95, 0.09), (cx, cy, 1.04), (206, 222, 226))
    else:
        stall("chef", cx, cy, -1, rnd.choice([TEAL, (250, 170, 80), (240, 120, 140)]), w=2.6, sign=False, goods=False)
        lit = 2.5 if NIGHT else 0.4
        box("psign", (1.9, 0.1, 0.6), (cx, cy - 0.85, 3.05), (255, 250, 236), emit=lit)
        if LOOK.get("event"):
            words("pspt", "PET MARKET", 0.3, (cx, cy - 0.93, 3.05), RED)
        for k in range(0 if LOOK.get("event") else 3):
            paw(f"psp{k}", cx + (k - 1) * 0.55, cy - 0.92, 3.03, 0.8, [TEAL, (240, 110, 120), (250, 170, 60)][k], emit=lit * 0.2)
    x, y, z = TABLE
    colour, src, n = (255, 150, 180), (x, y, z + 0.55), 3
    if STATION == "bath":
        cyl("tub", 0.36, 0.26, (x, y, z + 0.13), (120, 190, 240), r2=0.46, segs=26)
        for k in range(14):
            a = k * 0.45
            ball(f"foam{k}", rnd.uniform(0.06, 0.11), (x + 0.34 * math.cos(a), y + 0.34 * math.sin(a), z + 0.28), (252, 254, 255))
        colour, src, n = (235, 248, 255), (x, y, z + 0.4), 7
    else:
        box("mat", (1.0, 0.66, 0.03), (x, y, z + 0.015), {"check": (250, 210, 120), "brush": (250, 170, 180)}.get(STATION, MINT))
    if STATION == "feed":
        cyl("fbowl", 0.17, 0.1, (x - 0.42 * SIDE, y + 0.2, z + 0.06), (240, 90, 90), r2=0.2, segs=18)
        cyl("fbowlf", 0.16, 0.05, (x - 0.42 * SIDE, y + 0.2, z + 0.1), (170, 110, 60), segs=18)
    elif STATION == "brush":
        box("brh", (0.34, 0.1, 0.06), (x - 0.5 * SIDE, y + 0.15, z + 0.12), (90, 150, 220), rot=(0, 0, 0.4))
        box("brb", (0.22, 0.09, 0.07), (x - 0.5 * SIDE, y + 0.15, z + 0.06), (250, 250, 250), rot=(0, 0, 0.4))
    elif STATION == "check":
        cyl("scaled", 0.15, 0.03, (x - 0.55 * SIDE, y + 0.1, z + 0.32), (255, 255, 255), rot=(math.pi / 2, 0, 0), segs=20)
        box("scales", (0.2, 0.12, 0.2), (x - 0.55 * SIDE, y + 0.03, z + 0.1), (240, 110, 110))
        box("scaleh", (0.02, 0.02, 0.12), (x - 0.55 * SIDE, y + 0.13, z + 0.35), (230, 60, 60), rot=(0, 0.5, 0))
    for k, (dx, c) in enumerate(((1.0, (240, 120, 110)), (0.86, (250, 250, 250)), (-0.95, (90, 170, 220)))):    # bottles
        cyl(f"bot{k}", 0.09, 0.26, (cx + dx * SIDE, cy + 0.12, z + 0.13), c, segs=14)
        cyl(f"botc{k}", 0.05, 0.07, (cx + dx * SIDE, cy + 0.12, z + 0.29), (60, 70, 86), segs=10)
    steam = [(box(f"puff{k}", (0.09, 0.09, 0.09), src, colour, emit=0.6), src, rnd.uniform(0, 2.0)) for k in range(n)]
    return [], steam


def treat(kind, parent):
    """What the guest gets at the end (for the pet)."""
    if kind == "bone":
        box("trb", (0.36, 0.1, 0.1), (0, 0, 0.16), (255, 246, 226), parent)
        for s in (-1, 1):
            for d in (-1, 1):
                box(f"trk{s}{d}", (0.13, 0.11, 0.13), (s * 0.19, 0, 0.16 + d * 0.06), (255, 246, 226), parent)
    elif kind == "carrot":
        for k in range(4):
            box(f"trc{k}", (0.15 - k * 0.03, 0.15 - k * 0.03, 0.12), (0, 0, 0.32 - k * 0.11), (255, 140, 50), parent)
        for k in range(3):
            box(f"trl{k}", (0.05, 0.05, 0.22), (0.05 * (k - 1), 0, 0.46), (90, 180, 80), parent, rot=(0, 0.35 * (k - 1), 0))
    elif kind == "bag":        # a shopping bag with a paw on it
        box("trbag", (0.42, 0.24, 0.44), (0, 0, 0.22), RED, parent)
        for s in (-1, 1):
            box(f"trbh{s}", (0.03, 0.03, 0.18), (s * 0.1, 0, 0.52), (255, 255, 255), parent)
        box("trbt", (0.23, 0.03, 0.03), (0, 0, 0.61), (255, 255, 255), parent)
        for s in (-1, 1):
            box(f"trbp{s}", (0.16, 0.02, 0.13), (0, s * 0.125, 0.18), (255, 255, 255), parent)
            for k in (-1, 0, 1):
                box(f"trbq{s}{k}", (0.06, 0.02, 0.07), (k * 0.085, s * 0.125, 0.3), (255, 255, 255), parent)
    elif kind == "ball":
        ball("trball", 0.2, (0, 0, 0.18), (240, 90, 100), parent)
        box("trbs", (0.41, 0.41, 0.07), (0, 0, 0.18), (255, 230, 110), parent)
    else:                      # a full food bowl
        cyl("trbowl", 0.24, 0.14, (0, 0, 0.07), (90, 170, 220), parent, r2=0.2, segs=24)
        cyl("trfood", 0.18, 0.05, (0, 0, 0.14), (170, 110, 60), parent, segs=20)
        for k in range(8):
            box(f"trk{k}", (0.07, 0.07, 0.06), (0.11 * math.cos(k * 0.8), 0.11 * math.sin(k * 0.8), 0.18),
                [(200, 130, 70), (230, 90, 80), (150, 190, 90)][k % 3], parent)


# ---------- pet acting ----------
def make_pets():
    """The same pet twice: one walks with the guest, one is on the table in the care shots."""
    a = pet("pet", PET["kind"], PET.get("coat", 0), stand=True)
    b = pet("petT", PET["kind"], PET.get("coat", 0))
    return a, b


SIZE = {"dog": 1.0, "cat": 1.1, "rabbit": 1.15, "hamster": 1.05, "parrot": 1.1, "turtle": 1.05, "fish": 1.0}


def pose_pets(t, f):
    kind = PET["kind"]
    shot = shot_at(t)[0]
    care = shot == "cook"
    face_shot = shot.startswith("close")     # no blurry pet in front of a face close-up
    guest = next(k for k in CAST if CAST[k].get("kind") != "pigvet")
    x, y, walking = char_pos(guest, t)
    dist = WALK_D - math.dist((x, y), HOME.get(guest, (x, y)))
    for k, ob in enumerate(SNOW):
        ob.location = (0.3 * math.sin(t * 0.8 + k * 2), 0, -((t * (0.8 + 0.3 * k)) % 9))
        ob.keyframe_insert("location", frame=f)
    talk = max((ln for ln in LINES if ln["start"] - 0.1 <= t), key=lambda ln: ln["start"], default=None)
    look = 0.0
    if talk is not None:                     # looks at whoever is speaking
        look = (0.55 if sx(talk["who"]) > 0 else -0.55) * smooth((t - talk["start"] + 0.1) / 0.5)
    hop = 0.0
    for _, t0 in JUMPS:
        if 0 <= t - t0 < 1.35:
            hop = 0.26 * abs(math.sin(math.pi * (t - t0) / 0.45))
    if t > END_T:
        hop = 0.2 * abs(math.sin(math.pi * (t - END_T) / 0.5))
    if kind in ("fish", "turtle"):
        hop *= 0.0 if kind == "fish" else 0.3
    for P, on_table in zip(PETS_ON_SET, (False, True)):
        s = SIZE[kind]
        if on_table:
            P["root"].location = (TABLE[0], TABLE[1], TABLE[2] + (0.1 if STATION == "bath" else 0.03))
            P["root"].rotation_euler = (0, 0, math.pi + 0.25 * SIDE + 0.12 * math.sin(t * 1.3))   # towards the camera behind the table
            s *= 0.58 if kind == "dog" else 0.74
        else:
            step = 0.07 * abs(math.sin(dist * 6)) if walking and kind != "fish" else 0.0
            P["root"].location = (x - HOME[guest][0], y - 0.55, hop + step)
            P["root"].rotation_euler = (0, 0, heading(guest, t) if walking else look * 0.6)
        s = s if on_table == care and not (face_shot and not on_table) else 0.001
        P["root"].scale = (s, s, s)
        swing = math.sin(dist * 9) * 0.6 if walking and not on_table else 0.0
        for k, leg in enumerate(P["legs"]):
            leg.rotation_euler = ((swing if k in (0, 3) else -swing) + (0.4 if hop > 0.05 and not on_table else 0.0), 0, 0)
        nod = 0.14 * math.sin(t * 2.3) + (0.1 * math.sin(t * 9) if care else 0.0)
        P["head"].rotation_euler = (nod * 0.6, 0.16 * math.sin(t * 0.9), 0.0 if on_table else look * 0.7)
        if kind == "fish":
            P["head"].location.x = 0.17 * math.sin(t * 1.4)
            P["head"].rotation_euler = (0, 0, 0.9 * math.cos(t * 1.4))
        fast = 13 if hop > 0 or care else 8
        base = {"dog": (-0.7, 0, 0), "cat": (-0.25, 0, 0), "parrot": (0.7, 0, 0)}.get(kind, (0, 0, 0))
        wag = math.sin(t * (fast if kind == "dog" else 2.4 if kind == "cat" else 6)) * (0.6 if kind == "dog" else 0.3)
        P["tail"].rotation_euler = (base[0], wag, 0) if kind in ("dog", "cat") else (base[0], 0, wag * 0.5)
        for sgn, w in zip((-1, 1), P["wings"]):
            flap = (0.9 + 0.7 * math.sin(t * 22)) if hop > 0.02 or walking else 0.08
            w.rotation_euler = (0, -sgn * flap, 0)
        blink = ((t + 0.7) % 2.9) < 0.12
        for e in P["eyes"]:
            e.scale = (1, 1, 0.12 if blink and kind != "fish" else 1.0)       # fish have no eyelids
        for ob, props in [(P["root"], ("location", "rotation_euler", "scale")), (P["head"], ("location", "rotation_euler")),
                          (P["tail"], ("rotation_euler",))] + [(o, ("rotation_euler",)) for o in P["legs"] + P["wings"]] + \
                [(e, ("scale",)) for e in P["eyes"]]:
            for p in props:
                ob.keyframe_insert(p, frame=f)


def pet_view(p):
    """Close-up of the pet on the floor, in this clip's camera style."""
    e, z = smooth(p), 0.72 if PET["kind"] == "fish" else 0.42
    if CAM == "orbit":
        return around(0, -0.55, 2.7, FLIP * (42 - 66 * e), 0.95), (0, -0.55, z), 38, 2.8
    if CAM == "hero":
        return (FLIP * (0.5 - 0.3 * p), -3.2 + 0.35 * p, 0.28), (0, -0.55, z + 0.12), 36, 2.8
    if CAM == "diorama":
        return (FLIP * 1.1, -2.9 + 0.3 * e, 2.2), (0, -0.5, z - 0.05), 40, 2.0
    return (FLIP * (0.8 - 0.3 * p), -3.2 + 0.3 * p, 1.1), (0, -0.55, z), 38, 2.8

# ---------- one-off event: a Christmas pet market (LOOK["event"] = "xmas") ----------
RED, GREEN, SNOWC = (214, 40, 48), (34, 128, 74), (214, 224, 240)
SNOW = []


def words(name, text, size, loc, colour, emit=0.0):
    """Latin letters standing up, facing the camera (-y)."""
    cu = bpy.data.curves.new(name, "FONT")
    cu.body, cu.size, cu.extrude = text, size, 0.02
    cu.align_x, cu.align_y = "CENTER", "CENTER"
    cu.materials.append(mat(colour, emit))
    ob = bpy.data.objects.new(name, cu)
    ob.location, ob.rotation_euler = loc, (math.pi / 2, 0, 0)
    scene.collection.objects.link(ob)


def xtree(name, x, y, s):
    """A Christmas tree with glowing balls and a star."""
    box(f"{name}t", (0.4 * s, 0.4 * s, 0.8 * s), (x, y, 0.4 * s), WOOD2)
    for k in range(5):
        w, z = (2.6 - k * 0.5) * s, (1.0 + k * 0.62) * s
        box(f"{name}g{k}", (w, w, 0.62 * s), (x, y, z), (30 + k * 6, 104 + k * 8, 62 + k * 5))
        box(f"{name}s{k}", (w * 1.02, w * 1.02, 0.07 * s), (x, y, z + 0.3 * s), SNOWC)
        n = 5 - k
        for j in range(n):
            u = ((j + 0.5) / n - 0.5) * w * 0.9
            c = [(255, 90, 80), (255, 214, 100), (110, 200, 255), (255, 150, 200)][(j + k) % 4]
            for q, (dx, dy) in enumerate(((u, -w / 2), (u, w / 2), (-w / 2, u), (w / 2, u))):
                ball(f"{name}b{k}{j}{q}", 0.09 * s, (x + dx, y + dy, z - 0.1 * s), c, emit=3)
    for a in (0, math.pi / 4):
        box(f"{name}star{a}", (0.42 * s, 0.1 * s, 0.42 * s), (x, y, 4.05 * s), (255, 220, 90), rot=(0, a, 0), emit=5)


def present(name, x, y, s, colour, ribbon):
    box(f"{name}p", (s, s, s * 0.8), (x, y, s * 0.4), colour)
    box(f"{name}r1", (s * 0.18, s * 1.03, s * 0.83), (x, y, s * 0.4), ribbon)
    box(f"{name}r2", (s * 1.03, s * 0.18, s * 0.83), (x, y, s * 0.4), ribbon)
    for q in (-1, 1):
        box(f"{name}bow{q}", (s * 0.34, s * 0.12, s * 0.2), (x + q * s * 0.17, y, s * 0.92), ribbon, rot=(0, q * 0.4, 0))


def pet_stall(name, x, y, face, k):
    """A stall with things for pets: bowls, balls, bones, bags."""
    w = 2.5
    stall(name, x, y, face, RED if k % 2 else GREEN, w=w, goods=False)
    for j in range(4):
        u = (j - 1.5) * 0.58
        gx, gy = (x + u, y) if face in (1, -1) else (x, y + u)
        c = rnd.choice([(240, 90, 90), (90, 170, 230), (250, 200, 80), (130, 200, 130), (240, 150, 190)])
        kind = (j + k) % 4
        if kind == 0:
            cyl(f"{name}bw{j}", 0.17, 0.14, (gx, gy, 1.15), c, r2=0.21, segs=16)
        elif kind == 1:
            ball(f"{name}bl{j}", 0.16, (gx, gy, 1.24), c)
        elif kind == 2:
            for q in (-1, 1):
                box(f"{name}bk{j}{q}", (0.13, 0.13, 0.2), (gx + q * 0.15, gy, 1.2), (255, 246, 226))
            box(f"{name}bo{j}", (0.3, 0.1, 0.1), (gx, gy, 1.2), (255, 246, 226))
        else:
            box(f"{name}bg{j}", (0.3, 0.22, 0.4), (gx, gy, 1.28), c)


def xmas():
    global FOLK_LANES
    FOLK_LANES = [4.4, 5.3]
    box("ground", (300, 300, 0.2), (0, 0, -0.1), (150, 162, 186))
    box("street", (8.4, 60, 0.03), (0, -6, 0.015), (112, 78, 72))
    for y in range(-34, 16, 2):
        box(f"pave{y}", (8.4, 0.06, 0.01), (0, y, 0.035), (134, 98, 90))
    tx = -2.9 * SIDE
    xtree("big", tx, 9.6, 1.7)
    for k, x in enumerate((-8.4, -5.2, -2.0, 1.4, 4.6, 7.8)):
        if abs(x - tx) > 3.0:
            pet_stall(f"bk{k}", x, 7.8, -1, k)
    for s in (-1, 1):
        for k in range(6):
            pet_stall(f"sd{s}{k}", s * 5.9, -18.0 + k * 3.4, "x+" if s < 0 else "x-", k + (s > 0))
        for k, y in enumerate((-9.6, -15.0)):
            xtree(f"st{s}{k}", s * 3.9, y, 0.6)
    for k, x in enumerate((-6.4, -3.2, 0.0, 3.2, 6.4)):
        pet_stall(f"fr{k}", x, -24.0, 1, k)

    def house(x, y, sx, sy, nx, ny):
        h = rnd.uniform(6, 10)
        building(x, y, sx, sy, h, nx, ny)
        box(f"roof{x}{y}", (sx + 0.4, sy + 0.4, 0.4), (x, y, h + 0.1), SNOWC)

    for k in range(6):
        house(-14 + k * 5.6, 16.0, 5.2, 5, 0, -1)
        house(-14 + k * 5.6, -31.0, 5.2, 5, 0, 1)
    for s in (-1, 1):
        for k in range(8):
            house(s * 11.5, -31 + k * 5.8, 5, 5.4, -s, 0)
    for yy in (-12.0, -5.5, 4.0):
        lights(yy, lanterns=False)
    for s in (-1, 1):                    # the big sign over the street
        cyl(f"arch{s}", 0.12, 5.6, (s * 3.3, 6.5, 2.8), (240, 240, 240), segs=12)
        for k in range(6):
            cyl(f"archr{s}{k}", 0.125, 0.4, (s * 3.3, 6.5, 0.5 + k * 0.9), RED, segs=12)
    box("archb", (6.9, 0.2, 1.7), (0, 6.5, 5.3), RED)
    box("archg", (7.1, 0.16, 1.9), (0, 6.54, 5.3), (255, 220, 120), emit=1.0)
    words("archt1", "CHRISTMAS", 0.78, (0, 6.37, 5.66), (255, 255, 255), 1.6)
    words("archt2", "PET MARKET", 0.72, (0, 6.37, 4.92), (255, 226, 130), 1.6)
    for k, (x, y, s, c, r) in enumerate(((-2.7, 2.7, 0.6, RED, (255, 226, 130)), (-3.4, 3.0, 0.8, GREEN, (255, 255, 255)),
                                         (-3.0, 2.1, 0.42, (90, 160, 230), (255, 255, 255)), (3.3, 2.9, 0.7, (250, 200, 90), RED),
                                         (3.9, 2.3, 0.5, RED, (255, 255, 255)))):
        present(f"gift{k}", x * SIDE, y, s, c, r)
    still_pet("mk1", "dog", (3.5, -1.8, 0), -0.9, 1)
    still_pet("mk2", "cat", (-3.7, -2.6, 0), 0.9, 0)
    still_pet("mk3", "dog", (3.4, -7.4, 0), 2.4, 2)
    for k in range(2):                   # falling snow (not in front of the faces)
        flakes = []
        for _ in range(110):
            y = rnd.uniform(2.8, 13) if rnd.random() < 0.6 else rnd.uniform(-20, -11)
            x, z, s = rnd.uniform(-9, 9), rnd.uniform(0, 9), rnd.uniform(0.04, 0.08)
            flakes += [((x, y, z), (s, s, s)), ((x, y, z + 9), (s, s, s))]
        SNOW.append(cubes(f"snow{k}", flakes, (250, 252, 255), emit=1.2))


def santa_hat(name, head, z, w):
    """A red hat with a white edge and a pompom; w = how wide the head is."""
    box(f"{name}hb", (w * 1.1, w * 1.06, w * 0.2), (0, 0.02, z), (252, 252, 252), head)
    box(f"{name}h1", (w * 0.96, w * 0.92, w * 0.26), (0, 0.02, z + w * 0.2), RED, head)
    box(f"{name}h2", (w * 0.66, w * 0.64, w * 0.24), (w * 0.1, 0.02, z + w * 0.4), RED, head, rot=(0, 0.25, 0))
    box(f"{name}h3", (w * 0.4, w * 0.36, w * 0.2), (w * 0.32, 0.02, z + w * 0.5), RED, head, rot=(0, 0.7, 0))
    ball(f"{name}hp", w * 0.15, (w * 0.54, 0.02, z + w * 0.42), (255, 255, 255), head)


def dress_up():
    """Santa hats for everybody."""
    for key, c in CAST.items():
        vet = c.get("kind") == "pigvet"
        santa_hat(key, PARTS[key]["head"], 0.8 if vet else 0.84, 0.8)
    for k, P in enumerate(PETS_ON_SET):
        if PET["kind"] in ("dog", "cat"):
            santa_hat(f"pet{k}", P["head"], 0.4 if PET["kind"] == "dog" else 0.34, 0.34)

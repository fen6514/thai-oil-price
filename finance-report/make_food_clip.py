"""
"Thai food fact" TikTok clip for the food channel: หมูเชฟ (a cartoon chef piggy)
tells one fun fact about Thai food.

Scripts come from the checked list in data/food_facts.json (free). Facts already used are
remembered in data/food_history.json so they don't repeat until the whole list is used.
The animation and voice reuse the money-fact clip (make_fact_clip.py / make_clip.py),
with a chef piggy, warm food colours and food floating in the background.

  python finance-report/make_food_clip.py      # makes the clip in finance-report/food-out/
"""

import json
import sys
from datetime import datetime
from functools import lru_cache
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import make_fact_clip as fc  # noqa: E402  (animation)
mc = fc.mc                   # make_clip (voice, video, fonts)

mc.OUT = HERE / "food-out"
mc.WORK = mc.OUT / "work"
mc.CLIP_BRANCH = "food-clips"
mc.HEADER = "หมูเชฟเล่าเรื่องอาหาร"
fc.FACTS = HERE / "data" / "food_facts.json"
fc.HISTORY = HERE / "data" / "food_history.json"
fc.SMALL_PRINT = "เรื่องเล่าอาหารเพื่อความรู้และความสนุก"
fc.SCENE_COLOURS = [((92, 30, 14), (196, 84, 36)),     # chilli red-orange
                    ((88, 52, 8), (196, 130, 30)),     # curry gold
                    ((18, 64, 30), (52, 140, 70)),     # pandan green
                    ((70, 20, 50), (170, 56, 104)),    # dragon-fruit pink
                    ((20, 50, 86), (40, 110, 170))]    # butterfly-pea blue

# ---------- the mascot: หมูเชฟ, a chef piggy (same size and API as หมูออม) ----------
# Different from หมูออม: no coin slot, white chef's hat, red neck scarf, peachier pink.
SKIN, SKIN_DARK = (250, 196, 190), (238, 150, 150)
LINE = (140, 60, 70)
HAT, HAT_SHADE = (255, 255, 255), (226, 230, 238)
SCARF, SCARF_DARK = (222, 54, 54), (170, 30, 40)
EYE, DEEP, TONGUE = (45, 18, 30), (114, 36, 62), (230, 90, 110)
CHEEK = (242, 118, 140)
_chefs = {}


def chef_pig(mouth, blink):
    """Chef-pig picture (RGBA, 360x340). mouth 0 = closed smile .. 3 = wide open."""
    key = (mouth, blink)
    if key in _chefs:
        return _chefs[key]
    from PIL import Image, ImageDraw
    s = 2
    im = Image.new("RGBA", (360 * s, 340 * s), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)

    def S(box):
        return [v * s for v in box]

    def P(pts):
        return [(x * s, y * s) for x, y in pts]

    w = 5 * s
    for x0 in (95, 225):                                                                       # legs
        d.rounded_rectangle(S([x0, 270, x0 + 40, 320]), 12 * s, fill=SKIN_DARK, outline=LINE, width=w)
    d.polygon(P([(78, 140), (84, 76), (138, 112)]), fill=SKIN_DARK, outline=LINE, width=w)    # ears
    d.polygon(P([(222, 112), (276, 76), (282, 140)]), fill=SKIN_DARK, outline=LINE, width=w)
    d.ellipse(S([30, 96, 330, 308]), fill=SKIN, outline=LINE, width=w)                        # body
    for box in ([104, 4, 166, 64], [146, 0, 214, 60], [194, 4, 256, 64]):                      # chef's hat puffs
        d.ellipse(S(box), fill=HAT, outline=LINE, width=w)
    d.rounded_rectangle(S([116, 40, 244, 104]), 10 * s, fill=HAT, outline=LINE, width=w)      # hat band
    d.line(S([150, 58, 150, 96]), fill=HAT_SHADE, width=4 * s)                                 # hat pleats
    d.line(S([210, 58, 210, 96]), fill=HAT_SHADE, width=4 * s)
    d.ellipse(S([82, 200, 114, 222]), fill=CHEEK)                                              # cheeks
    d.ellipse(S([246, 200, 278, 222]), fill=CHEEK)
    for cx in (128, 232):                                                                      # eyes
        if blink:
            d.line(S([cx - 13, 166, cx + 13, 166]), fill=DEEP, width=6 * s)
        else:
            d.ellipse(S([cx - 13, 150, cx + 13, 182]), fill=EYE)
            d.ellipse(S([cx - 6, 155, cx + 2, 163]), fill=(255, 255, 255))
    d.ellipse(S([140, 176, 220, 222]), fill=SKIN_DARK, outline=LINE, width=4 * s)             # snout
    d.ellipse(S([158, 191, 172, 207]), fill=DEEP)
    d.ellipse(S([188, 191, 202, 207]), fill=DEEP)
    if mouth == 0:                                                                             # mouth
        d.arc(S([158, 216, 202, 246]), 20, 160, fill=DEEP, width=6 * s)
    else:
        h = [0, 10, 18, 26][mouth]
        d.ellipse(S([162, 230, 198, 230 + h]), fill=DEEP)
        d.ellipse(S([171, 230 + h * 0.45, 189, 230 + h * 0.95]), fill=TONGUE)
    d.polygon(P([(120, 262), (240, 262), (180, 300)]), fill=SCARF, outline=SCARF_DARK, width=3 * s)  # scarf
    d.ellipse(S([168, 256, 192, 276]), fill=SCARF_DARK)                                        # scarf knot
    im = im.resize((360, 340), Image.LANCZOS)
    _chefs[key] = im
    return im


mc.pig = chef_pig

# Food instead of coins floating in the background; a star "ding" lands on หมูเชฟ each scene.
FOOD_BITS = {36: "🌶️", 48: "🍋", 60: "🥥", 64: "⭐"}


@lru_cache(None)
def food_bit(size, alpha=1.0):
    from PIL import Image
    canvas = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    em = mc.emoji_picture(FOOD_BITS.get(size, "🍚"), size)
    if em is not None:
        canvas.paste(em, ((size - em.width) // 2, (size - em.height) // 2), em)
    return fc.faded(canvas, alpha)


fc.coin = food_bit


def to_scenes(data):
    scenes = [{"title": data["title"], "emoji": s["emoji"].strip()[:8],
               "big": (s["headline"].strip(), None),
               "lines": [(s["bubble"].strip(), s["speech"].strip())]}
              for s in data["scenes"]]
    scenes.append({"title": data["title"], "emoji": "🍳",
                   "big": ("เรื่องอาหารไทยสนุก ๆ", "กดติดตามไว้ ไม่พลาดเรื่องใหม่"),
                   "lines": [("กดติดตามหมูเชฟนะ",
                              "ถ้าชอบเรื่องอาหารแบบนี้ กดติดตามหมูเชฟไว้นะคะ แล้วมาฟังเรื่องใหม่กันค่ะ")]})
    return scenes


def main():
    mc.FRAME_HOOK = fc.animated_frame
    mc.WORK.mkdir(parents=True, exist_ok=True)
    data = fc.next_fact()
    print(f"topic: {data['title']}")
    for s in data["scenes"]:
        print(f"  {s['emoji']} {s['headline']} | {s['bubble']} | {s['speech']}")
    mc.build_clip(to_scenes(data))

    tags = [t if t.startswith("#") else "#" + t for t in data["hashtags"]]
    for t in ("#หมูเชฟ", "#เรื่องอาหาร"):
        if t not in tags:
            tags.append(t)
    caption = f"{data['caption'].strip()}\n{' '.join(t.replace(' ', '') for t in tags)}"
    stamp = datetime.now(mc.sf.BKK).strftime("%Y-%m-%d-%H%M")
    meta = {"video": f"food-{stamp}.mp4", "cover": f"food-cover-{stamp}.jpg", "caption": caption,
            "title": data["title"], "date": stamp[:10]}
    (mc.OUT / "meta.json").write_text(json.dumps(meta, ensure_ascii=False, indent=1), encoding="utf-8")
    (mc.OUT / "caption.txt").write_text(caption, encoding="utf-8")
    (mc.OUT / "script.json").write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")

    history = fc.past_topics() + [{"date": stamp[:10], "title": data["title"]}]
    fc.HISTORY.write_text(json.dumps(history[-200:], ensure_ascii=False, indent=1), encoding="utf-8")
    print("caption:\n" + caption)


if __name__ == "__main__":
    main()

"""
"Thai food fact" TikTok clip for the food channel: น้องข้าวหอม (a cartoon rice bowl)
tells one fun fact about Thai food.

Scripts come from the checked list in data/food_facts.json (free). Facts already used are
remembered in data/food_history.json so they don't repeat until the whole list is used.
The animation and voice reuse the money-fact clip (make_fact_clip.py / make_clip.py),
with a new mascot, warm food colours and food floating in the background.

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
mc.HEADER = "น้องข้าวหอมเล่าเรื่องอาหาร"
fc.FACTS = HERE / "data" / "food_facts.json"
fc.HISTORY = HERE / "data" / "food_history.json"
fc.SMALL_PRINT = "เรื่องเล่าอาหารเพื่อความรู้และความสนุก"
fc.SCENE_COLOURS = [((92, 30, 14), (196, 84, 36)),     # chilli red-orange
                    ((88, 52, 8), (196, 130, 30)),     # curry gold
                    ((18, 64, 30), (52, 140, 70)),     # pandan green
                    ((70, 20, 50), (170, 56, 104)),    # dragon-fruit pink
                    ((20, 50, 86), (40, 110, 170))]    # butterfly-pea blue

# ---------- the mascot: น้องข้าวหอม, a rice bowl (same size and API as the piggy) ----------
RICE, RICE_SHADE = (255, 253, 246), (226, 220, 204)
BOWL, BOWL_SHADE = (247, 241, 228), (222, 210, 190)
BLUE = (46, 104, 186)
LINE = (96, 64, 40)
EYE, MOUTH_IN, TONGUE = (45, 30, 24), (120, 40, 40), (232, 96, 106)
CHEEK = (246, 150, 160)
_bowls = {}


def bowl(mouth, blink):
    """Rice-bowl picture (RGBA, 360x340). mouth 0 = closed smile .. 3 = wide open."""
    key = (mouth, blink)
    if key in _bowls:
        return _bowls[key]
    from PIL import Image, ImageDraw
    s = 2
    im = Image.new("RGBA", (360 * s, 340 * s), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)

    def S(box):
        return [v * s for v in box]

    w = 5 * s
    d.rounded_rectangle(S([122, 276, 238, 316]), 12 * s, fill=BOWL_SHADE, outline=LINE, width=w)   # foot
    d.ellipse(S([44, 22, 316, 170]), fill=RICE, outline=LINE, width=w)                             # rice heap
    for x, y, a in ((112, 62, 20), (168, 44, -10), (226, 64, 30), (140, 96, -25),
                    (200, 90, 15), (250, 106, -20), (96, 110, 10)):                                # grains
        g = Image.new("RGBA", (26 * s, 14 * s), (0, 0, 0, 0))
        ImageDraw.Draw(g).ellipse([0, 0, 26 * s - 1, 14 * s - 1], fill=RICE_SHADE)
        g = g.rotate(a, expand=True, resample=Image.BICUBIC)
        im.alpha_composite(g, (x * s - g.width // 2, y * s - g.height // 2))
    d.chord(S([18, -44, 342, 292]), 0, 180, fill=BOWL, outline=LINE, width=w)                       # bowl
    d.rounded_rectangle(S([12, 114, 348, 138]), 12 * s, fill=BOWL, outline=LINE, width=w)          # rim
    d.arc(S([52, -6, 308, 262]), 28, 152, fill=BLUE, width=9 * s)                                   # blue band
    for k in range(5):                                                                              # dots on band
        x = 108 + k * 36
        d.ellipse(S([x - 6, 248 - abs(k - 2) * 9, x + 6, 260 - abs(k - 2) * 9]), fill=BLUE)
    d.ellipse(S([84, 196, 116, 216]), fill=CHEEK)                                                   # cheeks
    d.ellipse(S([244, 196, 276, 216]), fill=CHEEK)
    for cx in (132, 228):                                                                           # eyes
        if blink:
            d.line(S([cx - 13, 176, cx + 13, 176]), fill=EYE, width=6 * s)
        else:
            d.ellipse(S([cx - 13, 159, cx + 13, 191]), fill=EYE)
            d.ellipse(S([cx - 6, 164, cx + 2, 172]), fill=(255, 255, 255))
    if mouth == 0:                                                                                  # mouth
        d.arc(S([156, 188, 204, 222]), 20, 160, fill=MOUTH_IN, width=6 * s)
    else:
        h = [0, 12, 22, 32][mouth]
        d.ellipse(S([160, 202, 200, 202 + h]), fill=MOUTH_IN)
        d.ellipse(S([170, 202 + h * 0.45, 190, 202 + h * 0.95]), fill=TONGUE)
    for x in (150, 186, 222):                                                                       # steam
        d.arc(S([x - 10, -2, x + 10, 22]), 100, 260, fill=(255, 255, 255, 200), width=4 * s)
    im = im.resize((360, 340), Image.LANCZOS)
    _bowls[key] = im
    return im


mc.pig = bowl

# Food instead of coins: floating in the background, and an egg dropping into the bowl.
FOOD_BITS = {36: "🌶️", 48: "🍋", 60: "🥥", 64: "🍳"}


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
    scenes.append({"title": data["title"], "emoji": "🍚",
                   "big": ("เรื่องอาหารไทยสนุก ๆ", "กดติดตามไว้ ไม่พลาดเรื่องใหม่"),
                   "lines": [("กดติดตามน้องข้าวหอมนะ",
                              "ถ้าชอบเรื่องอาหารแบบนี้ กดติดตามน้องข้าวหอมไว้นะคะ แล้วมาฟังเรื่องใหม่กันค่ะ")]})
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
    for t in ("#น้องข้าวหอม", "#เรื่องอาหาร"):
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

"""
Food channel cartoon (3D): a guest visits หมูเชฟ, who tells today's Thai food fact
(from data/food_facts.json) while cooking, and serves a dish. Our own characters;
rendered free with Blender on GitHub.

Every clip gets its own LOOK (see make_look): the place, camera style, story style, guest,
cooking station, dish, card design, music and which side people stand on all take turns.
Place + story style only meet again after 30 clips, and the full mix after 60 or more.

Steps (run by .github/workflows/food-clip.yml):
  python finance-report/food_story.py voice      # pick the fact, voices + music -> food-out/voice.wav, timeline.json
  blender -b -P finance-report/food_scene.py -- finance-report/food-out --part 0 --parts 20
  python finance-report/food_story.py video      # subtitles, fact cards -> clip.mp4, cover.jpg, frames.jpg, meta.json
  python finance-report/food_story.py advance    # remember the fact and the look
  python finance-report/food_story.py --send     # send the video to LINE_USER_ID (Fen only)
Environment FOOD_LOOK=<number> tries a certain look (used by the looks test).
"""

import json
import os
import random
import sys
import zlib
from datetime import datetime
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import make_food_clip as mf  # noqa: E402  (fact list + history)
import story_clip as sc      # noqa: E402  (3D story voice + video engine)

fc, mc = mf.fc, sc.mc
mc.OUT = HERE / "food-out"
mc.WORK = mc.OUT / "work"
mc.CLIP_BRANCH = "food-clips"
sc.NAME = "food"

CHEF = {"name": "หมูเชฟ", "label": [255, 150, 190], "voice": "th-TH-PremwadeeNeural", "pitch": 1.0, "kind": "pig"}
_guest = {"voice": "th-TH-NiwatNeural"}
GUESTS = [
    {**_guest, "name": "น้องต้น", "label": [120, 210, 255], "pitch": 1.2, "skin": [238, 194, 156],
     "hair": [52, 36, 30], "hat": "cap", "cap": [250, 170, 40], "top": [70, 150, 235], "pants": [44, 52, 86],
     "bag": [240, 110, 60]},
    {**_guest, "name": "ลุงมั่น", "label": [170, 235, 140], "pitch": 0.86, "edge_pitch": 0.9, "skin": [214, 164, 122],
     "hair": [190, 190, 196], "hat": "straw", "cap": [226, 190, 110], "top": [70, 140, 90], "pants": [90, 70, 56],
     "moustache": True, "scale": 1.06},
    {**_guest, "name": "บี๊บ", "label": [130, 245, 235], "pitch": 1.35, "edge_pitch": 1.22, "kind": "robot",
     "top": [110, 200, 210], "cap": [255, 190, 60], "scale": 0.95},
    {**_guest, "name": "พี่บอส", "label": [255, 205, 110], "pitch": 1.0, "skin": [246, 208, 176],
     "hair": [30, 26, 34], "hat": "none", "cap": [40, 40, 50], "top": [230, 80, 90], "pants": [40, 44, 56],
     "glasses": True},
]
PLACES = ["market", "river", "beach", "kitchen", "field", "mountain"]
FORMATS = ["visit", "quiz", "list", "friend", "cooking"]
CAMERAS = ["classic", "orbit", "hero", "diorama"]
STATIONS = ["wok", "pot", "mortar", "grill"]
MUSIC = [   # chords, seconds per chord, plucked notes on top
    ([(261.6, 329.6, 392.0), (196.0, 246.9, 293.7), (220.0, 261.6, 329.6), (174.6, 220.0, 261.6)], 2.0, 0),
    ([(174.6, 220.0, 261.6), (196.0, 246.9, 293.7), (164.8, 196.0, 246.9), (220.0, 261.6, 329.6)], 2.4, 4),
    ([(293.7, 370.0, 440.0), (220.0, 277.2, 329.6), (246.9, 293.7, 370.0), (196.0, 246.9, 293.7)], 1.8, 3),
    ([(220.0, 261.6, 329.6), (174.6, 220.0, 261.6), (261.6, 329.6, 392.0), (196.0, 246.9, 293.7)], 2.8, 6),
    ([(196.0, 246.9, 293.7), (261.6, 329.6, 392.0), (196.0, 246.9, 293.7), (293.7, 370.0, 440.0)], 1.6, 2),
]
TITLE_FILLS = [(255, 214, 64), (255, 255, 255), (150, 255, 190), (255, 170, 200), (140, 225, 255)]

OPENERS = ["หมูเชฟครับ! วันนี้มีเรื่องอาหารอะไรเล่าให้ฟังบ้าง",
           "หิวแล้วครับหมูเชฟ! วันนี้มีเรื่องอะไรสนุก ๆ ไหม",
           "หมูเชฟ! ผมสงสัยเรื่องอาหารอีกแล้วครับ",
           "สวัสดีครับหมูเชฟ! วันนี้สอนอะไรผมดี",
           "มาแล้วครับหมูเชฟ! วันนี้ขอความรู้เรื่องของกินหน่อย"]
WOW = ["โห! ", "อ๋อ~ ", "ว้าว! ", "จริงดิ! ", "เพิ่งรู้เลย! ", "อย่างนี้นี่เอง! "]
OUTROS = ["ถ้าชอบเรื่องอาหารแบบนี้ กดติดตามหมูเชฟไว้นะคะ แล้วมาฟังเรื่องใหม่กันค่ะ",
          "เรื่องนี้รู้มาก่อนไหมคะ คอมเมนต์บอกหมูเชฟหน่อย แล้วอย่าลืมกดติดตามนะคะ",
          "อยากรู้เรื่องอาหารอะไรอีก พิมพ์บอกหมูเชฟได้เลยค่ะ กดติดตามไว้ด้วยนะคะ",
          "แชร์ให้เพื่อนสายกินรู้ด้วยนะคะ แล้วเจอกันใหม่กับหมูเชฟค่ะ"]


# ---------- the look of this clip ----------
def next_number():
    """How many food clips came before this one (kept in the history, so every clip gets the next look)."""
    if os.environ.get("FOOD_LOOK", "").strip():
        return int(os.environ["FOOD_LOOK"])
    past = fc.past_topics()
    return past[-1].get("n", len(past) - 1) + 1 if past else 0


def dish_for(data):
    """The dish หมูเชฟ serves goes with the topic."""
    em = "".join(s["emoji"] for s in data["scenes"])
    title = data["title"]
    for marks, kind, food, bits in (
            ("🧋🍯", "glass", [236, 128, 50], [250, 236, 214]),
            ("🥭🍌👑🟣🍍🍉🍅🥕", "fruit", [250, 190, 50], [240, 90, 70]),
            ("🥗🍧🍦", "bowl", [150, 205, 110], [235, 70, 50]),
            ("🍜🍲🥣🍛", "bowl", [235, 140, 55], [90, 180, 80]),
            ("🍚🍙🍳🥚🍗", "plate", [250, 236, 200], [250, 180, 50])):
        if any(m in em for m in marks) or ("ชา" in title and kind == "glass"):
            return {"kind": kind, "food": food, "bits": bits}
    return {"kind": "plate", "food": [240, 160, 70], "bits": [90, 180, 80]}


def make_look(n, data):
    return {"n": n, "place": PLACES[n % 6], "format": FORMATS[n % 5], "camera": CAMERAS[n % 4],
            "station": STATIONS[(n + n // 4) % 4], "guest": (n + n // 6) % 4, "card": (n + n // 5) % 4,
            "music": (n * 2 + n // 5) % 5, "title_fill": (n * 3) % 5, "side": -1 if (n // 2) % 2 else 1,
            "flip": -1 if (n // 3) % 2 else 1, "enter": "side" if n % 2 else "front", "dish": dish_for(data)}


def use_look(look):
    """Tell the shared video engine which music, title colour and cooking sound to use."""
    sc.CHORDS, sc.CHORD_SECONDS, sc.PLUCKS = MUSIC[look.get("music", 0)]
    sc.TITLE_FILL = TITLE_FILLS[look.get("title_fill", 0)]
    sc.COOK_SOUND = "pound" if look.get("station") == "mortar" else "sizzle"


# ---------- one food fact -> a little scene with dialogue, camera shots and actions ----------
def to_story(data, n):
    sid = zlib.crc32(data["title"].encode("utf-8")) + n
    rnd = random.Random(sid)
    look = make_look(n, data)
    use_look(look)
    scenes, title = data["scenes"], data["title"]
    wow = WOW[:]
    rnd.shuffle(wow)
    lines = []

    def card(k):
        return {"emoji": scenes[k]["emoji"].strip(), "headline": scenes[k]["headline"].strip(), "no": k + 1}

    def chef(text, shot, tags=(), k=None, **more):
        lines.append({"who": "chef", "text": text, "shot": shot, "tags": list(tags),
                      **({"card": card(k)} if k is not None else {}), **more})

    def kid(text, shot, tags=(), **more):
        lines.append({"who": "kid", "text": text, "shot": shot, "tags": list(tags), **more})

    def say(k):
        return scenes[k]["speech"].strip()

    def react(k, shot, tags=()):
        said = scenes[k]["bubble"].strip()
        asks = said.endswith("?") or any(w in said for w in ("ไหน", "อะไร", "ยังไง", "ไหม", "เหรอ", "ทำไม"))
        kid(("เอ๊ะ! " if asks else wow[k % len(wow)]) + said, shot, tags)      # no "I see!" before a question

    last = len(scenes) - 1
    fmt = look["format"]
    if fmt == "visit":          # the guest walks up and asks
        kid(rnd.choice(OPENERS), "follow_kid", ["walkin"])
        chef(say(0), "two", ["wave", "smile"], 0)
        kid(scenes[0]["bubble"].strip(), "close_kid")
        for k in range(1, last):
            shot = ("close_chef", "cook", "two")[(k - 1) % 3]
            chef(say(k), shot, ["cook"] if shot == "cook" else [], k)
            react(k, "close_kid" if shot != "close_chef" else "two")
    elif fmt == "quiz":         # หมูเชฟ asks, 3-2-1, then the answer
        chef(f"มาเล่นเกมทายกันค่ะ! วันนี้เรื่อง {title}", "wide", ["wave", "smile", "tocam"])
        chef(say(0), "close_chef", ["tocam"], 0)
        kid("ขอคิดแป๊บนึงนะครับ... " + scenes[0]["bubble"].strip(), "close_kid")
        chef("คนดูลองทายในใจก่อนนะคะ สาม... สอง... หนึ่ง!", "two", ["count", "tocam"])
        for k in range(1, last):
            shot = ("serve", "cook", "close_chef")[(k - 1) % 3]
            chef(("เฉลยค่ะ! " if k == 1 else "") + say(k), "close_chef" if shot == "serve" else shot,
                 ["cook"] if shot == "cook" else ["smile"], k)
            react(k, "two" if k == 1 else "close_kid")
    elif fmt == "list":         # a numbered list, told straight to the camera
        num = {3: "สาม", 4: "สี่", 5: "ห้า", 6: "หก", 7: "เจ็ด"}.get(len(scenes), "หลาย")
        chef(f"{num}เรื่องน่ารู้วันนี้ {title} เริ่มกันเลยค่ะ!", "wide", ["wave", "smile", "tocam"])
        for k in range(0, last):
            shot = ("close_chef", "two", "cook")[k % 3]
            chef(say(k), shot, ["cook"] if shot == "cook" else ["tocam"], k)
            if k != 1:
                react(k, "close_kid")
    elif fmt == "friend":       # the guest brings a question a friend asked
        kid(f"หมูเชฟครับ! เพื่อนถามผมเรื่อง {title} ผมตอบไม่ได้เลย", "follow_kid", ["walkin"])
        chef("ได้เลยค่ะ เดี๋ยวหมูเชฟเล่าให้ฟัง", "close_chef", ["wave", "smile"])
        chef(say(0), "wide", [], 0)
        for k in range(1, last):
            shot = ("cook", "two", "close_chef")[(k - 1) % 3]
            react(k - 1, "close_kid")
            chef(say(k), shot, ["cook"] if shot == "cook" else [], k)
    else:                       # "cooking": starts at the stove, the story is told while cooking
        kid("โอ้โห กลิ่นหอมมาก! หมูเชฟทำอะไรอยู่ครับ", "wide", ["smile"])
        chef(f"ทำอาหารไป เล่าเรื่องไปค่ะ วันนี้เรื่อง {title}", "cook", ["cook"])
        chef(say(0), "two", ["smile"], 0)
        kid(scenes[0]["bubble"].strip(), "close_kid")
        for k in range(1, last):
            shot = ("cook", "close_chef", "two")[(k - 1) % 3]
            chef(say(k), shot, ["cook"] if shot == "cook" else [], k)
            react(k, "two" if shot == "close_chef" else "close_kid")
    chef(say(last), "serve", ["serve", "smile"], last)
    if fmt == "friend":
        kid("ขอบคุณครับ! ผมจะรีบไปเล่าให้เพื่อนฟังเลย", "close_kid", ["smile", "happy"], hold=0.3)
    else:
        react(last, "close_kid", ["smile", "happy"])
        lines[-1]["hold"] = 0.3
    chef(OUTROS[(n + n // 4) % len(OUTROS)], "two", ["bye", "smile"])

    tags = [t if t.startswith("#") else "#" + t for t in data["hashtags"]]
    for t in ("#หมูเชฟ", "#เรื่องอาหาร", "#การ์ตูน"):
        if t not in tags:
            tags.append(t)
    caption = f"{data['caption'].strip()}\n{' '.join(t.replace(' ', '') for t in tags)}"
    side = look["side"]
    cast = {"kid": {**GUESTS[look["guest"]], "x": -0.85 * side}, "chef": {**CHEF, "x": 0.85 * side}}
    print("look: " + ", ".join(f"{k}={v}" for k, v in look.items() if k != "dish") + f", guest={cast['kid']['name']}")
    return {"title": title, "caption": caption, "seed": sid % 1000, "cast": cast, "look": look,
            "lines": lines, "ending": {"shot": "end", "tags": ["hearts"], "hold": 2.8}}


# ---------- the fact card that pops up at the top (4 designs) ----------
_cards = {}


def card_sprite(c, style, numbered):
    from PIL import Image, ImageDraw
    key = (c["emoji"], c["headline"], style, numbered)
    if key in _cards:
        return _cards[key]
    W = 940
    probe = ImageDraw.Draw(Image.new("RGB", (1, 1)))
    f = mc.font(62)
    # fill, border, text, border width, corner
    fill, line, ink, bw, r = [((40, 22, 30, 215), (255, 196, 90, 255), (255, 236, 170), 7, 44),
                              ((255, 252, 240, 245), (235, 90, 80, 255), (70, 40, 40), 10, 14),
                              ((235, 70, 95, 235), (255, 255, 255, 255), (255, 255, 255), 8, 70),
                              ((34, 74, 58, 240), (176, 122, 70, 255), (240, 250, 240), 16, 18)][style]
    em = mc.emoji_picture(c["emoji"], 220 if style == 2 else 150)
    if style == 2 and em is not None:   # big emoji sitting on top of a coloured ribbon
        rows = mc.wrap(probe, c["headline"], f, W - 110)[:3]
        lap, top = 150, 150 + 84
    else:
        rows = mc.wrap(probe, c["headline"], f, W - 100)[:3]
        lap, top = 0, 30 + (160 if em is not None else 0)
    H = top + len(rows) * 80 + 38
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle([5, lap + 5, W - 6, H - 6], r, fill=fill, outline=line, width=bw)
    if em is not None:
        im.paste(em, ((W - em.width) // 2, 4 if style == 2 else 26), em)
    for k, row in enumerate(rows):
        l, t, rr, b = d.textbbox((0, 0), row, font=f)
        d.text(((W - (rr - l)) // 2 - l, top + k * 80 - t), row, font=f, fill=ink)
    if numbered:
        nf = mc.font(84)
        cy = lap + 4 if lap else 86       # on the low card the number sits on the corner, off the text
        d.ellipse([26, cy - 60, 146, cy + 60], fill=line)
        l, t, rr, b = d.textbbox((0, 0), str(c["no"]), font=nf)
        d.text((86 - (l + rr) / 2, cy - (t + b) / 2), str(c["no"]), font=nf,
               fill=(40, 22, 30) if style in (0, 2) else (255, 255, 255))
    if style == 1:    # a paper note, a little crooked
        im = im.rotate(2.5 if c["no"] % 2 else -2.5, resample=Image.BICUBIC, expand=True)
    _cards[key] = im
    return im


def overlay(img, t, tl):
    from PIL import Image
    look = tl.get("look", {})
    lines = tl["lines"]
    for ln in lines:      # quiz: big 3 - 2 - 1
        if "count" in ln["tags"] and t >= ln["start"]:
            step = (ln["end"] - ln["start"]) * 0.55 / 3
            k = int((t - ln["start"] - (ln["end"] - ln["start"]) * 0.45) // step)
            if 0 <= k <= 2 and t < ln["end"] + 0.1:
                sp = sc.text_block([str(3 - k)], 330, (255, 226, 80), stroke=22)
                img.paste(sp, (540 - sp.width // 2, 150), sp)
                return img
    cards = [(i, ln) for i, ln in enumerate(lines) if "card" in ln]
    for i, ln in cards:
        # the card stays until the next thing that needs the space at the top
        nxt = next((x["start"] for x in lines[i + 1:] if "card" in x or "bye" in x["tags"] or "count" in x["tags"]),
                   tl["duration"])
        a, b = ln["start"] - 0.1, nxt - 0.2
        if a <= t < b:
            if t < 3.4:        # the title is still showing
                return img
            sp = card_sprite(ln["card"], look.get("card", 0), look.get("format") == "list")
            s = 0.55 + 0.45 * sc.ease_back((t - a) / 0.28)
            fade = min(1.0, (b - t) / 0.2)
            if abs(s - 1) > 0.01:
                sp = sp.resize((max(1, int(sp.width * s)), max(1, int(sp.height * s))), Image.LANCZOS)
            if fade < 1:
                sp = fc.faded(sp, fade)
            img.paste(sp, (540 - sp.width // 2, 150), sp)
            break
    return img


sc.OVERLAY = overlay


def voice():
    n = next_number()
    if os.environ.get("FOOD_LOOK", "").strip():     # looks test: a different fact for each look
        facts = json.loads(fc.FACTS.read_text(encoding="utf-8"))
        data = facts[(n * 7 + 3) % len(facts)]
    else:
        data = fc.next_fact()
    print(f"food fact: {data['title']}")
    story = to_story(data, n)
    sc.pick_story = lambda: (n, story)
    sc.voice()


def timeline():
    return json.loads((mc.OUT / "timeline.json").read_text(encoding="utf-8"))


def advance():
    tl = timeline()
    today = datetime.now(mc.sf.BKK).strftime("%Y-%m-%d")
    history = fc.past_topics() + [{"date": today, "title": tl["title"], "n": tl["look"]["n"],
                                   "place": tl["look"]["place"], "format": tl["look"]["format"]}]
    fc.HISTORY.write_text(json.dumps(history[-200:], ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"remembered: {tl['title']} (look {tl['look']['n']})")


if __name__ == "__main__":
    if "--send" in sys.argv:
        mc.send("🍳 คลิปการ์ตูนหมูเชฟ (3D) พร้อมแล้ว")
    elif "voice" in sys.argv:
        voice()
    elif "video" in sys.argv:
        use_look(timeline().get("look", {}))
        sc.video()
    elif "advance" in sys.argv:
        advance()
    else:
        sys.exit("use: food_story.py voice | video | advance | --send")

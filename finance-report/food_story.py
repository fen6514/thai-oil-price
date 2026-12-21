"""
Food channel cartoon (3D): a kid, น้องต้น, walks up to หมูเชฟ's stall at a night market.
หมูเชฟ tells today's Thai food fact (from data/food_facts.json - same facts as before)
while cooking, a picture card pops up for each part, and the story ends with หมูเชฟ
serving a dish. Our own characters; rendered free with Blender on GitHub.

Steps (run by .github/workflows/food-clip.yml):
  python finance-report/food_story.py voice      # pick the fact, voices + music -> food-out/voice.wav, timeline.json
  blender -b -P finance-report/food_scene.py -- finance-report/food-out --part 0 --parts 20
  python finance-report/food_story.py video      # subtitles, fact cards -> clip.mp4, cover.jpg, frames.jpg, meta.json
  python finance-report/food_story.py advance    # remember the fact (not repeated until the list is used up)
  python finance-report/food_story.py --send     # send the video to LINE_USER_ID (Fen only)
"""

import json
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
sc.CHORDS = [(261.6, 329.6, 392.0), (196.0, 246.9, 293.7), (220.0, 261.6, 329.6), (174.6, 220.0, 261.6)]
sc.CHORD_SECONDS = 2.0    # brighter and quicker than the story clip: C - G - Am - F

CAST = {
    "kid": {"name": "น้องต้น", "label": [120, 210, 255], "voice": "th-TH-NiwatNeural", "pitch": 1.2,
            "skin": [238, 194, 156], "hair": [52, 36, 30], "style": "cap", "cap": [250, 170, 40],
            "top": [70, 150, 235], "pants": [44, 52, 86], "x": -0.85},
    "chef": {"name": "หมูเชฟ", "label": [255, 150, 190], "voice": "th-TH-PremwadeeNeural", "pitch": 1.0,
             "kind": "pig", "x": 0.85},
}
OPENERS = ["หมูเชฟครับ! วันนี้มีเรื่องอาหารอะไรเล่าให้ฟังบ้าง",
           "หิวแล้วครับหมูเชฟ! วันนี้มีเรื่องอะไรสนุก ๆ ไหม",
           "หมูเชฟ! ผมสงสัยเรื่องอาหารอีกแล้วครับ",
           "สวัสดีครับหมูเชฟ! วันนี้สอนอะไรผมดี"]
WOW = ["โห! ", "อ๋อ~ ", "ว้าว! "]
OUTRO = "ถ้าชอบเรื่องอาหารแบบนี้ กดติดตามหมูเชฟไว้นะคะ แล้วมาฟังเรื่องใหม่กันค่ะ"


def to_story(data):
    """One food fact -> a little scene with dialogue, camera shots and actions."""
    sid = zlib.crc32(data["title"].encode("utf-8"))
    scenes = data["scenes"]
    card = lambda s: {"emoji": s["emoji"].strip(), "headline": s["headline"].strip()}   # noqa: E731
    lines = [{"who": "kid", "text": OPENERS[sid % len(OPENERS)], "shot": "follow_kid", "tags": ["walkin"]},
             {"who": "chef", "text": scenes[0]["speech"].strip(), "shot": "two", "tags": ["wave", "smile"],
              "card": card(scenes[0])},
             {"who": "kid", "text": scenes[0]["bubble"].strip(), "shot": "close_kid", "tags": []}]
    middle = ["close_chef", "cook", "two"]
    for k, s in enumerate(scenes[1:-1]):
        shot = middle[k % len(middle)]
        lines.append({"who": "chef", "text": s["speech"].strip(), "shot": shot,
                      "tags": ["cook"] if shot == "cook" else [], "card": card(s)})
        lines.append({"who": "kid", "text": WOW[k % len(WOW)] + s["bubble"].strip(),
                      "shot": "close_kid" if shot != "close_chef" else "two", "tags": []})
    last = scenes[-1]
    lines.append({"who": "chef", "text": last["speech"].strip(), "shot": "serve", "tags": ["serve", "smile"],
                  "card": card(last)})
    lines.append({"who": "kid", "text": "ว้าว! " + last["bubble"].strip(), "shot": "close_kid",
                  "tags": ["smile", "happy"], "hold": 0.3})
    lines.append({"who": "chef", "text": OUTRO, "shot": "two", "tags": ["bye", "smile"]})

    tags = [t if t.startswith("#") else "#" + t for t in data["hashtags"]]
    for t in ("#หมูเชฟ", "#เรื่องอาหาร", "#การ์ตูน"):
        if t not in tags:
            tags.append(t)
    caption = f"{data['caption'].strip()}\n{' '.join(t.replace(' ', '') for t in tags)}"
    return {"title": data["title"], "caption": caption, "seed": sid % 1000, "cast": CAST,
            "lines": lines, "ending": {"shot": "end", "tags": ["hearts"], "hold": 2.8}}


# ---------- the fact card that pops up at the top ----------
_cards = {}


def card_sprite(c):
    from PIL import Image, ImageDraw
    key = (c["emoji"], c["headline"])
    if key not in _cards:
        W = 940
        probe = ImageDraw.Draw(Image.new("RGB", (1, 1)))
        f = mc.font(62)
        rows = mc.wrap(probe, c["headline"], f, W - 90)[:3]
        em = mc.emoji_picture(c["emoji"], 150)
        top = 30 + (160 if em is not None else 0)
        H = top + len(rows) * 80 + 34
        im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        d = ImageDraw.Draw(im)
        d.rounded_rectangle([4, 4, W - 5, H - 5], 44, fill=(40, 22, 30, 215), outline=(255, 196, 90, 255), width=7)
        if em is not None:
            im.paste(em, ((W - em.width) // 2, 24), em)
        for k, row in enumerate(rows):
            l, t, r, b = d.textbbox((0, 0), row, font=f)
            d.text(((W - (r - l)) // 2 - l, top + k * 80 - t), row, font=f, fill=(255, 236, 170))
        _cards[key] = im
    return _cards[key]


def overlay(img, t, tl):
    from PIL import Image
    cards = [ln for ln in tl["lines"] if "card" in ln]
    if not cards:
        return img
    stop_all = next((ln["start"] for ln in tl["lines"] if "bye" in ln["tags"]), tl["duration"])
    for k, ln in enumerate(cards):
        a = ln["start"] - 0.1
        b = (cards[k + 1]["start"] - 0.2) if k + 1 < len(cards) else stop_all - 0.1
        if a <= t < b:
            sp = card_sprite(ln["card"])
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
    data = fc.next_fact()
    print(f"food fact: {data['title']}")
    sc.pick_story = lambda: (0, to_story(data))
    sc.voice()


def advance():
    tl = json.loads((mc.OUT / "timeline.json").read_text(encoding="utf-8"))
    today = datetime.now(mc.sf.BKK).strftime("%Y-%m-%d")
    history = fc.past_topics() + [{"date": today, "title": tl["title"]}]
    fc.HISTORY.write_text(json.dumps(history[-200:], ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"remembered: {tl['title']}")


if __name__ == "__main__":
    if "--send" in sys.argv:
        mc.send("🍳 คลิปการ์ตูนหมูเชฟ (3D) พร้อมแล้ว")
    elif "voice" in sys.argv:
        voice()
    elif "video" in sys.argv:
        sc.video()
    elif "advance" in sys.argv:
        advance()
    else:
        sys.exit("use: food_story.py voice | video | advance | --send")

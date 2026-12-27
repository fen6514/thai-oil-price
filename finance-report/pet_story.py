"""
Pets channel cartoon (3D): a guest and a pet visit หมอหมู, a pig who is a vet and tells today's
pet fact (from data/pet_facts.json). Our own characters; rendered free with Blender on GitHub.

Works like food_story.py (same video engine): every clip gets its own LOOK - place, camera style,
story style, guest, pet, what happens on the exam table, card design and music take turns.

Steps (run by .github/workflows/pet-clip.yml):
  python finance-report/pet_story.py voice      # pick the fact, voices + music -> pet-out/voice.wav, timeline.json
  blender -b -P finance-report/food_scene.py -- finance-report/pet-out --part 0 --parts 20
  python finance-report/pet_story.py video      # subtitles, fact cards -> clip.mp4, cover.jpg, frames.jpg, meta.json
  python finance-report/pet_story.py advance    # remember the fact and the look
  python finance-report/pet_story.py --send     # send the video to LINE_USER_ID (Fen only)
Environment PET_LOOK=<number> tries a certain look (used by the looks test).
Environment PET_EVENT=<name> films a one-off invitation from data/pet_events.json instead of a pet fact
(it is not saved in the history, so the normal topics just carry on).
"""

import json
import os
import random
import sys
import zlib
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import food_story as fs  # noqa: E402  (cards, music, history - shared with the food channel)

sc, mc, fc = fs.sc, fs.mc, fs.fc
mc.OUT = HERE / "pet-out"
mc.WORK = mc.OUT / "work"
mc.CLIP_BRANCH = "pet-clips"
sc.NAME = "pets"
fc.FACTS = HERE / "data" / "pet_facts.json"
fc.HISTORY = HERE / "data" / "pet_history.json"
fs.CARD_STYLES[:] = [   # fill, border, text, border width, corner
    ((18, 62, 70, 225), (120, 230, 215, 255), (236, 255, 250), 7, 44),
    ((255, 253, 244, 245), (60, 170, 170, 255), (40, 70, 76), 10, 14),
    ((245, 140, 60, 238), (255, 255, 255, 255), (255, 255, 255), 8, 70),
    ((88, 72, 150, 238), (255, 214, 120, 255), (255, 250, 236), 14, 30),
    ((196, 36, 48, 240), (255, 222, 130, 255), (255, 255, 255), 12, 44)]    # the last one is only for events

DOCTOR = {"name": "หมอหมู", "label": [120, 235, 220], "voice": "th-TH-PremwadeeNeural", "pitch": 1.15,
          "edge_pitch": 1.1, "kind": "pigvet"}
_guest = {"voice": "th-TH-NiwatNeural"}
GUESTS = [
    {**_guest, "name": "น้องภูมิ", "label": [160, 240, 130], "pitch": 1.22, "edge_pitch": 1.14, "skin": [240, 198, 160],
     "hair": [60, 40, 30], "hat": "cap", "cap": [60, 170, 90], "top": [250, 200, 70], "pants": [60, 90, 150],
     "bag": [90, 130, 220], "scale": 0.92},
    {**_guest, "name": "พี่เก่ง", "label": [255, 190, 120], "pitch": 1.0, "skin": [224, 176, 134],
     "hair": [36, 30, 34], "hat": "none", "cap": [40, 40, 50], "top": [120, 90, 190], "pants": [50, 50, 60]},
    {**_guest, "name": "ลุงชัย", "label": [200, 220, 255], "pitch": 0.86, "edge_pitch": 0.9, "skin": [230, 186, 150],
     "hair": [206, 206, 212], "hat": "none", "cap": [200, 200, 206], "top": [210, 90, 80], "pants": [80, 76, 70],
     "glasses": True, "moustache": True, "scale": 1.04},
    {**_guest, "name": "น้องโอม", "label": [255, 225, 100], "pitch": 1.3, "edge_pitch": 1.2, "skin": [250, 212, 180],
     "hair": [90, 56, 36], "hat": "cap", "cap": [230, 80, 80], "top": [80, 180, 220], "pants": [230, 226, 214],
     "scale": 0.86},
]
PLACES = ["clinic", "park", "living", "beach", "field", "mountain"]
FORMATS = ["visit", "quiz", "list", "friend", "care"]
CAMERAS = ["classic", "orbit", "hero", "diorama"]
STATIONS = ["bath", "check", "brush", "feed"]
PET_NAMES = {"dog": "น้องหมา", "cat": "น้องแมว", "rabbit": "น้องกระต่าย", "hamster": "แฮมสเตอร์", "parrot": "นกแก้ว",
             "turtle": "น้องเต่า", "fish": "ปลาทอง"}
TREATS = {"dog": ["bone", "ball", "bowl"], "cat": ["bowl", "ball"], "rabbit": ["carrot"], "hamster": ["bowl"],
          "parrot": ["bowl"], "turtle": ["bowl"], "fish": ["bowl"]}
WOW = ["โห! ", "อ๋อ~ ", "ว้าว! ", "จริงดิ! ", "เพิ่งรู้เลย! ", "อย่างนี้นี่เอง! "]
OUTROS = ["ใครรักสัตว์เหมือนกัน กดติดตามหมอหมูไว้นะคะ แล้วมาฟังเรื่องใหม่กันค่ะ",
          "ที่บ้านเลี้ยงตัวอะไรกันบ้างคะ คอมเมนต์บอกหมอหมูหน่อย แล้วกดติดตามด้วยนะคะ",
          "อยากรู้เรื่องสัตว์เลี้ยงอะไรอีก พิมพ์บอกหมอหมูได้เลยค่ะ อย่าลืมกดติดตามนะคะ",
          "แชร์ให้เพื่อนที่มีสัตว์เลี้ยงรู้ด้วยนะคะ แล้วเจอกันใหม่กับหมอหมูค่ะ"]


def next_number():
    if os.environ.get("PET_LOOK", "").strip():
        return int(os.environ["PET_LOOK"])
    past = fc.past_topics()
    if past and "next" in past[-1]:      # a chosen look for the next clip (written in pet_history.json by hand)
        return int(past[-1]["next"])
    return max(h.get("n", i) for i, h in enumerate(past)) + 1 if past else 0


def make_look(n, data):
    kind = data["pet"]
    station = STATIONS[(n + n // 4) % 4]
    if kind in ("fish", "parrot", "turtle", "hamster") and station in ("bath", "brush"):    # not for these little ones
        station = "check" if station == "bath" else "feed"
    return {"n": n, "channel": "pets", "place": PLACES[n % 6], "format": FORMATS[n % 5], "camera": CAMERAS[(n + n // 12) % 4],
            "station": station, "guest": (n + n // 6) % 4, "card": (n + n // 5) % 4, "music": (n * 2 + 1 + n // 5) % 5,
            "title_fill": (n * 3 + 2) % 5, "side": -1 if (n // 2) % 2 else 1, "flip": -1 if (n // 3) % 2 else 1,
            "enter": "side" if (n + n // 5) % 2 else "front", "pet": {"kind": kind, "coat": n + n // 4},
            "dish": {"kind": TREATS[kind][n % len(TREATS[kind])], "food": [170, 110, 60], "bits": [230, 90, 80]}}


def use_look(look):
    fs.use_look(look)
    sc.COOK_SOUND = "bubble"
    sc.PET_CALL = look.get("pet", {}).get("kind", "dog")


# ---------- one pet fact -> a little scene ----------
def to_story(data, n):
    sid = zlib.crc32(data["title"].encode("utf-8")) + n
    rnd = random.Random(sid)
    look = make_look(n, data)
    use_look(look)
    scenes, title = data["scenes"], data["title"]
    name = PET_NAMES[data["pet"]]
    wow = WOW[:]
    rnd.shuffle(wow)
    lines = []

    def doc(text, shot, tags=(), k=None, **more):
        c = {"card": {"emoji": scenes[k]["emoji"].strip(), "headline": scenes[k]["headline"].strip(), "no": k + 1}} \
            if k is not None else {}
        lines.append({"who": "chef", "text": text, "shot": shot, "tags": list(tags) + (["cook"] if shot == "cook" else []),
                      **c, **more})

    def kid(text, shot, tags=(), **more):
        lines.append({"who": "kid", "text": text, "shot": shot, "tags": list(tags), **more})

    def say(k):
        return scenes[k]["speech"].strip()

    def react(k, shot, tags=()):
        said = scenes[k]["bubble"].strip()
        asks = said.endswith("?") or any(w in said for w in ("ไหน", "อะไร", "ยังไง", "ไหม", "เหรอ", "ทำไม"))
        kid(("เอ๊ะ! " if asks else "" if k == 0 else wow[k % len(wow)]) + said, shot, tags)

    last = len(scenes) - 1
    fmt = look["format"]
    if fmt == "visit":          # the guest and the pet walk in with a question
        kid(rnd.choice([f"หมอหมูครับ! พา{name}มาหาครับ", f"สวัสดีครับหมอหมู! {name}มาเที่ยวหาครับ",
                        f"หมอหมูครับ! วันนี้มีเรื่อง{name}มาถามครับ"]), "follow_kid", ["walkin", "call"])
        doc(say(0), "two", ["wave", "smile"], 0)
        kid(scenes[0]["bubble"].strip(), "close_kid")
        for k in range(1, last):
            shot = ("pet", "cook", "close_chef")[(k - 1) % 3]
            doc(say(k), shot, [], k)
            react(k, "two" if shot == "close_chef" else "close_kid")
    elif fmt == "quiz":
        doc(f"มาทายกันค่ะ! วันนี้เรื่อง {title}", "wide", ["wave", "smile", "tocam"])
        doc(say(0), "close_chef", ["tocam"], 0)
        kid("ขอคิดก่อนนะครับ... " + scenes[0]["bubble"].strip(), "close_kid")
        doc("คนดูลองทายในใจก่อนนะคะ สาม... สอง... หนึ่ง!", "pet", ["count"])
        for k in range(1, last):
            doc(("เฉลยค่ะ! " if k == 1 else "") + say(k), ("close_chef", "cook", "pet")[(k - 1) % 3], ["smile"], k)
            react(k, "two" if k == 1 else "close_kid")
    elif fmt == "list":
        num = {3: "สาม", 4: "สี่", 5: "ห้า", 6: "หก", 7: "เจ็ด"}.get(len(scenes), "หลาย")
        doc(f"{num}เรื่องน่ารู้วันนี้ {title} เริ่มกันเลยค่ะ!", "wide", ["wave", "smile", "tocam"])
        for k in range(0, last):
            shot = ("close_chef", "pet", "cook")[k % 3]
            doc(say(k), shot, ["tocam"] if shot == "close_chef" else [], k)
            if k != 1:
                react(k, "close_kid" if k else "two")
    elif fmt == "friend":
        kid(f"หมอหมูครับ! เพื่อนถามผมเรื่อง {title} ผมตอบไม่ได้เลย", "follow_kid", ["walkin"])
        doc("ได้เลยค่ะ เดี๋ยวหมอหมูเล่าให้ฟัง", "close_chef", ["wave", "smile"])
        doc(say(0), "wide", [], 0)
        for k in range(1, last):
            react(k - 1, "close_kid")
            doc(say(k), ("cook", "pet", "close_chef")[(k - 1) % 3], [], k)
    else:                       # "care": told while looking after the pet
        kid(f"หมอหมูครับ! ฝากดูแล{name}หน่อยครับ", "wide", ["smile", "call"])
        doc(f"ได้เลยค่ะ ดูแลไป เล่าเรื่องไป วันนี้เรื่อง {title}", "cook")
        doc(say(0), "two", ["smile"], 0)
        kid(scenes[0]["bubble"].strip(), "close_kid")
        for k in range(1, last):
            shot = ("cook", "pet", "close_chef")[(k - 1) % 3]
            doc(say(k), shot, [], k)
            react(k, "two" if shot == "close_chef" else "close_kid")
    doc(say(last), "serve", ["serve", "smile"], last)
    if fmt == "friend":
        kid("ขอบคุณครับ! ผมจะรีบไปเล่าให้เพื่อนฟังเลย", "close_kid", ["smile", "happy"], hold=0.3)
    else:
        react(last, "pet" if n % 2 else "close_kid", ["smile", "happy", "call"])
        lines[-1]["hold"] = 0.3
    doc(OUTROS[(n + n // 4) % len(OUTROS)], "two", ["bye", "smile"])

    tags = [t if t.startswith("#") else "#" + t for t in data["hashtags"]]
    for t in ("#หมอหมู", "#สัตว์เลี้ยง", "#การ์ตูน"):
        if t not in tags:
            tags.append(t)
    caption = (f"{data['caption'].strip()}\nข้อมูลทั่วไปเพื่อความรู้ ถ้าน้องป่วยควรพาไปหาสัตวแพทย์นะคะ\n"
               f"{' '.join(t.replace(' ', '') for t in tags)}")
    side = look["side"]
    cast = {"kid": {**GUESTS[look["guest"]], "x": -0.85 * side}, "chef": {**DOCTOR, "x": 0.85 * side}}
    print("look: " + ", ".join(f"{k}={v}" for k, v in look.items() if k != "dish") + f", guest={cast['kid']['name']}")
    return {"title": title, "caption": caption, "seed": sid % 1000, "cast": cast, "look": look,
            "lines": lines, "ending": {"shot": "end", "tags": ["hearts"], "hold": 2.8}}


def event_story(name):
    """A one-off clip (a pet event), written out line by line in data/pet_events.json."""
    ev = json.loads((HERE / "data" / "pet_events.json").read_text(encoding="utf-8"))[name]
    look = {"n": 0, "channel": "pets", **ev["look"]}
    use_look(look)
    side = look["side"]
    cast = {"kid": {**GUESTS[ev["guest"]], "hat": "none", "x": -0.85 * side}, "chef": {**DOCTOR, "x": 0.85 * side}}
    return {"title": ev["title"], "caption": ev["caption"], "seed": zlib.crc32(name.encode()) % 1000, "cast": cast, "look": look,
            "lines": ev["lines"], "ending": {"shot": "end", "tags": ["hearts"], "hold": 2.8}}


def voice():
    event = os.environ.get("PET_EVENT", "").strip()
    if event:
        story = event_story(event)
        print(f"pet event: {story['title']}")
        sc.pick_story = lambda: (0, story)
        return sc.voice()
    n = next_number()
    if os.environ.get("PET_LOOK", "").strip():     # looks test: a different fact for each look
        facts = json.loads(fc.FACTS.read_text(encoding="utf-8"))
        data = facts[(n * 5 + 1) % len(facts)]
    else:
        data = fc.next_fact()
    print(f"pet fact: {data['title']}")
    story = to_story(data, n)
    sc.pick_story = lambda: (n, story)
    sc.voice()


if __name__ == "__main__":
    if "--send" in sys.argv:
        mc.send("🐾 คลิปการ์ตูนหมอหมู (3D) พร้อมแล้ว")
    elif "voice" in sys.argv:
        voice()
    elif "video" in sys.argv:
        use_look(fs.timeline().get("look", {}))
        sc.video()
    elif "advance" in sys.argv:
        if fs.timeline().get("look", {}).get("event"):
            print("a one-off event clip - the normal topics are not touched")
        else:
            fs.advance()
    else:
        sys.exit("use: pet_story.py voice | video | advance | --send")

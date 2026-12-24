"""
Health channel cartoon (3D): a guest trains with โค้ชหมู, a pig who is a fitness coach and explains
today's health or fitness fact (from data/health_facts.json) while they exercise together. Our own characters.

Works exactly like food_story.py / pet_story.py and shares their engine; this file only holds what is
different: the people, the places, the exercises and what they say. The 3D parts are in health_parts.py.

  python finance-report/health_story.py voice | video | advance | --send
Output: finance-report/health-out, branch health-clips. HEALTH_LOOK=<number> tries a certain look.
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
mc.OUT = HERE / "health-out"
mc.WORK = mc.OUT / "work"
mc.CLIP_BRANCH = "health-clips"
sc.NAME = "health"
fc.FACTS = HERE / "data" / "health_facts.json"
fc.HISTORY = HERE / "data" / "health_history.json"
fs.CARD_STYLES[:] = [   # fill, border, text, border width, corner
    ((30, 48, 92, 228), (180, 230, 80, 255), (246, 255, 226), 7, 44),
    ((255, 255, 250, 245), (250, 120, 50, 255), (44, 56, 90), 10, 14),
    ((236, 74, 90, 238), (255, 255, 255, 255), (255, 255, 255), 8, 70),
    ((30, 120, 96, 240), (255, 220, 110, 255), (244, 255, 246), 14, 30)]

COACH = {"name": "โค้ชหมู", "label": [190, 240, 90], "voice": "th-TH-PremwadeeNeural", "pitch": 1.06,
         "edge_pitch": 1.04, "kind": "pigcoach"}
_guest = {"voice": "th-TH-NiwatNeural"}
GUESTS = [
    {**_guest, "name": "พี่แมน", "label": [140, 210, 255], "pitch": 1.0, "skin": [236, 192, 154],
     "hair": [34, 28, 32], "hat": "none", "cap": [40, 40, 50], "top": [90, 150, 230], "pants": [54, 56, 70], "glasses": True},
    {**_guest, "name": "น้องนิว", "label": [255, 215, 110], "pitch": 1.25, "edge_pitch": 1.16, "skin": [248, 210, 176],
     "hair": [70, 44, 32], "hat": "cap", "cap": [250, 200, 60], "top": [236, 90, 80], "pants": [50, 70, 130], "scale": 0.9},
    {**_guest, "name": "ลุงชาติ", "label": [180, 240, 190], "pitch": 0.85, "edge_pitch": 0.9, "skin": [218, 170, 130],
     "hair": [200, 200, 206], "hat": "none", "cap": [200, 200, 206], "top": [90, 170, 120], "pants": [86, 80, 74],
     "moustache": True, "scale": 1.04},
    {**_guest, "name": "พี่ตั้ม", "label": [255, 170, 200], "pitch": 0.94, "edge_pitch": 0.95, "skin": [206, 154, 112],
     "hair": [26, 22, 26], "hat": "cap", "cap": [60, 70, 90], "top": [250, 170, 60], "pants": [40, 44, 56]},
]
PLACES = ["gym", "track", "studio", "beach", "rooftop", "field"]
FORMATS = ["visit", "quiz", "list", "friend", "workout"]
CAMERAS = ["classic", "orbit", "hero", "diorama"]
TREATS = ["water", "apple", "banana", "salad"]
MOVES = {"squat": "สควอท", "jack": "กระโดดตบ", "march": "ย่ำเท้า", "stretch": "ยืดตัว", "lift": "ยกดัมเบล", "breathe": "หายใจลึก ๆ",
         "punch": "ชกลม", "drink": "จิบน้ำ", "balance": "ยืนขาเดียว", "plank": "แพลงก์"}
WOW = ["โห! ", "อ๋อ~ ", "ว้าว! ", "จริงดิ! ", "เพิ่งรู้เลย! ", "อย่างนี้นี่เอง! "]
OPENERS = ["โค้ชหมูครับ! วันนี้มีเรื่องสุขภาพอะไรมาสอนบ้าง", "มาแล้วครับโค้ชหมู! วันนี้ขอเคล็ดลับดี ๆ หน่อย",
           "สวัสดีครับโค้ชหมู! ผมอยากแข็งแรงขึ้น เริ่มยังไงดี"]
OUTROS = ["อยากแข็งแรงไปด้วยกัน กดติดตามโค้ชหมูไว้นะคะ แล้วมาขยับกันใหม่ค่ะ",
          "วันนี้ขยับร่างกายกันหรือยังคะ คอมเมนต์บอกโค้ชหมูหน่อย แล้วกดติดตามด้วยนะคะ",
          "อยากรู้เรื่องสุขภาพอะไรอีก พิมพ์บอกโค้ชหมูได้เลยค่ะ อย่าลืมกดติดตามนะคะ",
          "แชร์ให้คนที่คุณห่วงใยด้วยนะคะ แล้วเจอกันใหม่กับโค้ชหมูค่ะ"]


def next_number():
    if os.environ.get("HEALTH_LOOK", "").strip():
        return int(os.environ["HEALTH_LOOK"])
    past = fc.past_topics()
    if past and "next" in past[-1]:      # a chosen look for the next clip (written in health_history.json by hand)
        return int(past[-1]["next"])
    return max(h.get("n", i) for i, h in enumerate(past)) + 1 if past else 0


def make_look(n, data):
    return {"n": n, "channel": "health", "place": PLACES[n % 6], "format": FORMATS[n % 5], "camera": CAMERAS[(n + n // 12) % 4],
            "station": "none", "guest": (n + n // 6) % 4, "card": (n + n // 5) % 4, "music": (n * 2 + n // 5) % 5,
            "title_fill": (n * 3 + 1) % 5, "side": -1 if (n // 2) % 2 else 1, "flip": -1 if (n // 3) % 2 else 1,
            "enter": "side" if n % 2 else "front",
            "dish": {"kind": data.get("treat", TREATS[(n + n // 4) % 4]), "food": [120, 206, 244], "bits": [255, 255, 255]}}


# ---------- one health fact -> a little scene ----------
def to_story(data, n):
    sid = zlib.crc32(data["title"].encode("utf-8")) + n
    rnd = random.Random(sid)
    look = make_look(n, data)
    fs.use_look(look)
    scenes, title, moves = data["scenes"], data["title"], data["moves"]
    if any(m not in MOVES for m in moves):
        sys.exit(f"unknown exercise in {title}: {moves}")
    wow = WOW[:]
    rnd.shuffle(wow)
    lines, used = [], [0]

    def coach(text, shot, tags=(), k=None, **more):
        tags = list(tags)
        if shot == "move":            # the next exercise of this topic
            shot = "move_" + moves[used[0] % len(moves)]
            used[0] += 1
            tags.append("move")
        c = {"card": {"emoji": scenes[k]["emoji"].strip(), "headline": scenes[k]["headline"].strip(), "no": k + 1}} \
            if k is not None else {}
        lines.append({"who": "chef", "text": text, "shot": shot, "tags": tags, **c, **more})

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
    if fmt == "visit":          # the guest walks up and asks
        kid(rnd.choice(OPENERS), "follow_kid", ["walkin"])
        coach(say(0), "two", ["wave", "smile"], 0)
        kid(scenes[0]["bubble"].strip(), "close_kid")
        for k in range(1, last):
            shot = ("move", "close_chef")[(k - 1) % 2]
            coach(say(k), shot, [], k)
            react(k, "two" if shot == "close_chef" else "close_kid")
    elif fmt == "quiz":         # the first scene never gives the answer away
        coach(f"มาทายกันค่ะ! วันนี้เรื่อง {title}", "wide", ["wave", "smile", "tocam"])
        coach(say(0), "close_chef", ["tocam"], 0)
        kid("ขอคิดก่อนนะครับ... " + scenes[0]["bubble"].strip(), "close_kid")
        coach("คนดูลองทายในใจก่อนนะคะ สาม... สอง... หนึ่ง!", "move", ["count"])
        for k in range(1, last):
            shot = ("close_chef", "move")[(k - 1) % 2]
            coach(("เฉลยค่ะ! " if k == 1 else "") + say(k), shot, ["smile"], k)
            react(k, "two" if k == 1 else "close_kid")
    elif fmt == "list":
        num = {3: "สาม", 4: "สี่", 5: "ห้า", 6: "หก", 7: "เจ็ด"}.get(len(scenes), "หลาย")
        coach(f"{num}เรื่องน่ารู้วันนี้ {title} เริ่มกันเลยค่ะ!", "wide", ["wave", "smile", "tocam"])
        for k in range(0, last):
            shot = ("close_chef", "move")[k % 2]
            coach(say(k), shot, ["tocam"] if shot == "close_chef" else [], k)
            if k != 1:
                react(k, "close_kid" if k else "two")
    elif fmt == "friend":
        kid(f"โค้ชหมูครับ! เพื่อนถามผมเรื่อง {title} ผมตอบไม่ได้เลย", "follow_kid", ["walkin"])
        coach("ได้เลยค่ะ เดี๋ยวโค้ชหมูเล่าให้ฟัง", "close_chef", ["wave", "smile"])
        coach(say(0), "wide", [], 0)
        for k in range(1, last):
            react(k - 1, "close_kid")
            coach(say(k), ("move", "close_chef")[(k - 1) % 2], [], k)
    else:                       # "workout": they start moving straight away
        coach(f"มาขยับไปด้วยกันค่ะ! วันนี้เรื่อง {title}", "move", ["smile"])
        kid("พร้อมแล้วครับโค้ช!", "close_kid", ["smile"])
        coach(say(0), "two", ["smile"], 0)
        kid(scenes[0]["bubble"].strip(), "close_kid")
        for k in range(1, last):
            shot = ("move", "close_chef")[(k - 1) % 2]
            coach(say(k), shot, [], k)
            react(k, "two" if shot == "close_chef" else "close_kid")
    coach(say(last), "serve", ["serve", "smile"], last)
    if fmt == "friend":
        kid("ขอบคุณครับ! ผมจะรีบไปชวนเพื่อนมาขยับด้วยกันเลย", "close_kid", ["smile", "happy"], hold=0.3)
    else:
        react(last, "close_kid", ["smile", "happy"])
        lines[-1]["hold"] = 0.3
    coach(OUTROS[(n + n // 4) % len(OUTROS)], "two", ["bye", "smile"])

    tags = [t if t.startswith("#") else "#" + t for t in data["hashtags"]]
    for t in ("#โค้ชหมู", "#สุขภาพ", "#การ์ตูน"):
        if t not in tags:
            tags.append(t)
    caption = (f"{data['caption'].strip()}\nข้อมูลทั่วไปเพื่อความรู้ ถ้ามีโรคประจำตัว ตั้งครรภ์ หรือมีอาการเจ็บ ควรปรึกษาแพทย์ก่อนนะคะ\n"
               f"{' '.join(t.replace(' ', '') for t in tags)}")
    side = look["side"]
    cast = {"kid": {**GUESTS[look["guest"]], "x": -0.85 * side}, "chef": {**COACH, "x": 0.85 * side}}
    print("look: " + ", ".join(f"{k}={v}" for k, v in look.items() if k != "dish") + f", guest={cast['kid']['name']}, moves={moves}")
    return {"title": title, "caption": caption, "seed": sid % 1000, "cast": cast, "look": look,
            "lines": lines, "ending": {"shot": "end", "tags": ["hearts"], "hold": 2.8}}


def voice():
    n = next_number()
    if os.environ.get("HEALTH_LOOK", "").strip():     # looks test: a different fact for each look
        facts = json.loads(fc.FACTS.read_text(encoding="utf-8"))
        data = facts[(n * 5 + 1) % len(facts)]
    else:
        data = fc.next_fact()
    print(f"health fact: {data['title']}")
    story = to_story(data, n)
    sc.pick_story = lambda: (n, story)
    sc.voice()


if __name__ == "__main__":
    if "--send" in sys.argv:
        mc.send("💪 คลิปการ์ตูนโค้ชหมู (3D) พร้อมแล้ว")
    elif "voice" in sys.argv:
        voice()
    elif "video" in sys.argv:
        fs.use_look(fs.timeline().get("look", {}))
        sc.video()
    elif "advance" in sys.argv:
        fs.advance()
    else:
        sys.exit("use: health_story.py voice | video | advance | --send")

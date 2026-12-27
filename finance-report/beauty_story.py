"""
Beauty & fashion channel cartoon (3D): a guest visits หมูปัง, a pig who is a fashion stylist and explains
today's beauty or fashion fact (from data/beauty_facts.json) while they try things out. Our own characters.

Works exactly like food_story.py / health_story.py and shares their engine; this file only holds what is
different: the people, the places, the actions and what they say. The 3D parts are in beauty_parts.py.

  python finance-report/beauty_story.py voice | video | advance | --send
Output: finance-report/beauty-out, branch beauty-clips. BEAUTY_LOOK=<number> tries a certain look.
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
mc.OUT = HERE / "beauty-out"
mc.WORK = mc.OUT / "work"
mc.CLIP_BRANCH = "beauty-clips"
sc.NAME = "beauty"
fc.FACTS = HERE / "data" / "beauty_facts.json"
fc.HISTORY = HERE / "data" / "beauty_history.json"
fs.CARD_STYLES[:] = [   # fill, border, text, border width, corner
    ((120, 40, 110, 232), (255, 200, 110, 255), (255, 240, 250), 7, 44),
    ((255, 248, 250, 246), (240, 110, 160, 255), (96, 40, 80), 10, 14),
    ((246, 104, 150, 238), (255, 255, 255, 255), (255, 255, 255), 8, 70),
    ((36, 32, 48, 240), (232, 190, 110, 255), (255, 246, 226), 14, 30)]

STYLIST = {"name": "หมูปัง", "label": [255, 150, 210], "voice": "th-TH-NiwatNeural", "pitch": 1.12,
           "edge_pitch": 1.1, "kind": "pigstyle"}
_guest = {"voice": "th-TH-PremwadeeNeural"}
GUESTS = [
    {**_guest, "name": "น้องมิ้นต์", "label": [150, 240, 210], "pitch": 1.14, "edge_pitch": 1.1, "skin": [250, 214, 184],
     "hair": [70, 42, 34], "hat": "long", "top": [120, 206, 186], "pants": [250, 246, 236], "skirt": [250, 246, 236], "scale": 0.95},
    {**_guest, "name": "พี่ฝน", "label": [140, 200, 255], "pitch": 1.0, "edge_pitch": 1.0, "skin": [226, 176, 138],
     "hair": [28, 24, 32], "hat": "bob", "top": [90, 130, 220], "pants": [44, 50, 80], "glasses": True},
    {**_guest, "name": "ป้าแอน", "label": [255, 214, 130], "pitch": 0.92, "edge_pitch": 0.92, "skin": [240, 198, 164],
     "hair": [150, 92, 60], "hat": "bun", "top": [240, 150, 70], "pants": [120, 74, 60], "skirt": [150, 90, 70], "scale": 1.02},
    {**_guest, "name": "น้องเจน", "label": [220, 180, 255], "pitch": 1.08, "edge_pitch": 1.06, "skin": [206, 152, 112],
     "hair": [36, 26, 30], "hat": "pony", "top": [170, 120, 220], "pants": [70, 96, 150], "scale": 0.97},
]
PLACES = ["boutique", "shopstreet", "salon", "garden", "closet", "runway"]   # indoor rooms on even places (guests walk in from the front there)
FORMATS = ["visit", "quiz", "list", "friend", "tryit"]
CAMERAS = ["classic", "orbit", "hero", "diorama"]
TREATS = ["bag", "lipstick", "cream", "perfume", "mirror"]
MOVES = ("wash", "cream", "spray", "mirror", "brush", "catwalk", "twirl", "change", "pose", "shades")   # beauty_parts.py
WOW = ["โห! ", "อ๋อ~ ", "ว้าว! ", "จริงดิ! ", "เพิ่งรู้เลย! ", "อย่างนี้นี่เอง! "]
OPENERS = ["หมูปังคะ! วันนี้มีเคล็ดลับสวย ๆ อะไรมาบอกบ้าง", "มาแล้วค่ะหมูปัง! วันนี้ขอตัวช่วยให้ปังหน่อย",
           "สวัสดีค่ะหมูปัง! ช่วยดูให้ฉันหน่อยได้ไหม"]
OUTROS = ["อยากปังไปด้วยกัน กดติดตามหมูปังไว้นะครับ แล้วเจอกันใหม่ครับ",
          "เรื่องนี้รู้มาก่อนไหมครับ คอมเมนต์บอกหมูปังหน่อย แล้วกดติดตามด้วยนะครับ",
          "อยากรู้เรื่องความงามหรือแฟชั่นอะไรอีก พิมพ์บอกหมูปังได้เลยครับ",
          "แชร์ให้เพื่อนสายสวยรู้ด้วยนะครับ แล้วเจอกันใหม่กับหมูปังครับ"]


def next_number():
    if os.environ.get("BEAUTY_LOOK", "").strip():
        return int(os.environ["BEAUTY_LOOK"])
    past = fc.past_topics()
    return max(h.get("n", i) for i, h in enumerate(past)) + 1 if past else 0


def make_look(n, data):
    return {"n": n, "channel": "beauty", "place": PLACES[n % 6], "format": FORMATS[n % 5], "camera": CAMERAS[(n + n // 12) % 4],
            "station": "none", "guest": (n + n // 6) % 4, "card": (n + n // 5) % 4, "music": (n * 2 + 1 + n // 5) % 5,
            "title_fill": (n * 3 + 3) % 5, "side": -1 if (n // 2) % 2 else 1, "flip": -1 if (n // 3) % 2 else 1,
            "enter": "side" if n % 2 else "front",
            "dish": {"kind": data.get("treat", TREATS[n % 5]), "food": [255, 150, 200], "bits": [255, 255, 255]}}


# ---------- one beauty fact -> a little scene ----------
def to_story(data, n):
    sid = zlib.crc32(data["title"].encode("utf-8")) + n
    rnd = random.Random(sid)
    look = make_look(n, data)
    fs.use_look(look)
    scenes, title, moves = data["scenes"], data["title"], data["moves"]
    if any(m not in MOVES for m in moves):
        sys.exit(f"unknown action in {title}: {moves}")
    wow = WOW[:]
    rnd.shuffle(wow)
    lines, used = [], [0]

    def pang(text, shot, tags=(), k=None, **more):
        tags = list(tags)
        if shot == "move":            # the next action of this topic
            shot = "move_" + moves[used[0] % len(moves)]
            used[0] += 1
            tags.append("move")
        c = {"card": {"emoji": scenes[k]["emoji"].strip(), "headline": scenes[k]["headline"].strip(), "no": k + 1}} \
            if k is not None else {}
        lines.append({"who": "chef", "text": text, "shot": shot, "tags": tags, **c, **more})

    def guest(text, shot, tags=(), **more):
        lines.append({"who": "kid", "text": text, "shot": shot, "tags": list(tags), **more})

    def say(k):
        return scenes[k]["speech"].strip()

    def react(k, shot, tags=()):
        said = scenes[k]["bubble"].strip()
        asks = said.endswith("?") or any(w in said for w in ("ไหน", "อะไร", "ยังไง", "ไหม", "เหรอ", "ทำไม"))
        guest(("เอ๊ะ! " if asks else "" if k == 0 else wow[k % len(wow)]) + said, shot, tags)

    last = len(scenes) - 1
    fmt = look["format"]
    if fmt == "visit":          # the guest walks up and asks
        guest(rnd.choice(OPENERS), "follow_kid", ["walkin"])
        pang(say(0), "two", ["wave", "smile"], 0)
        guest(scenes[0]["bubble"].strip(), "close_kid")
        for k in range(1, last):
            shot = ("move", "close_chef")[(k - 1) % 2]
            pang(say(k), shot, [], k)
            react(k, "two" if shot == "close_chef" else "close_kid")
    elif fmt == "quiz":         # the first scene never gives the answer away
        pang(f"มาทายกันครับ! วันนี้เรื่อง {title}", "wide", ["wave", "smile", "tocam"])
        pang(say(0), "close_chef", ["tocam"], 0)
        guest("ขอคิดก่อนนะคะ... " + scenes[0]["bubble"].strip(), "close_kid")
        pang("คนดูลองทายในใจก่อนนะครับ สาม... สอง... หนึ่ง!", "move", ["count"])
        for k in range(1, last):
            shot = ("close_chef", "move")[(k - 1) % 2]
            pang(("เฉลยครับ! " if k == 1 else "") + say(k), shot, ["smile"], k)
            react(k, "two" if k == 1 else "close_kid")
    elif fmt == "list":
        num = {3: "สาม", 4: "สี่", 5: "ห้า", 6: "หก", 7: "เจ็ด"}.get(len(scenes), "หลาย")
        pang(f"{num}เรื่องน่ารู้วันนี้ {title} เริ่มกันเลยครับ!", "wide", ["wave", "smile", "tocam"])
        for k in range(0, last):
            shot = ("close_chef", "move")[k % 2]
            pang(say(k), shot, ["tocam"] if shot == "close_chef" else [], k)
            if k != 1:
                react(k, "close_kid" if k else "two")
    elif fmt == "friend":
        guest(f"หมูปังคะ! เพื่อนถามฉันเรื่อง {title} ฉันตอบไม่ได้เลย", "follow_kid", ["walkin"])
        pang("ได้เลยครับ เดี๋ยวหมูปังเล่าให้ฟัง", "close_chef", ["wave", "smile"])
        pang(say(0), "wide", [], 0)
        for k in range(1, last):
            react(k - 1, "close_kid")
            pang(say(k), ("move", "close_chef")[(k - 1) % 2], [], k)
    else:                       # "tryit": they try it straight away
        pang(f"มาลองไปด้วยกันครับ! วันนี้เรื่อง {title}", "move", ["smile"])
        guest("พร้อมปังแล้วค่ะ!", "close_kid", ["smile"])
        pang(say(0), "two", ["smile"], 0)
        guest(scenes[0]["bubble"].strip(), "close_kid")
        for k in range(1, last):
            shot = ("move", "close_chef")[(k - 1) % 2]
            pang(say(k), shot, [], k)
            react(k, "two" if shot == "close_chef" else "close_kid")
    pang(say(last), "serve", ["serve", "smile"], last)
    if fmt == "friend":
        guest("ขอบคุณค่ะ! ฉันจะรีบไปเล่าให้เพื่อนฟังเลย", "close_kid", ["smile", "happy"], hold=0.3)
    else:
        react(last, "close_kid", ["smile", "happy"])
        lines[-1]["hold"] = 0.3
    pang(OUTROS[(n + n // 4) % len(OUTROS)], "two", ["bye", "smile"])

    tags = [t if t.startswith("#") else "#" + t for t in data["hashtags"]]
    for t in ("#หมูปัง", "#ความงาม", "#การ์ตูน"):
        if t not in tags:
            tags.append(t)
    note = "ผิวแต่ละคนไม่เหมือนกัน ถ้าแพ้หรือระคายเคืองให้หยุดใช้ และปรึกษาแพทย์ผิวหนังนะครับ\n" if data.get("skin") else ""
    caption = f"{data['caption'].strip()}\n{note}{' '.join(t.replace(' ', '') for t in tags)}"
    side = look["side"]
    cast = {"kid": {**GUESTS[look["guest"]], "x": -0.85 * side}, "chef": {**STYLIST, "x": 0.85 * side}}
    print("look: " + ", ".join(f"{k}={v}" for k, v in look.items() if k != "dish") + f", guest={cast['kid']['name']}, moves={moves}")
    return {"title": title, "caption": caption, "seed": sid % 1000, "cast": cast, "look": look,
            "lines": lines, "ending": {"shot": "end", "tags": ["hearts"], "hold": 2.8}}


def voice():
    n = next_number()
    if os.environ.get("BEAUTY_LOOK", "").strip():     # looks test: a different fact for each look
        facts = json.loads(fc.FACTS.read_text(encoding="utf-8"))
        data = facts[(n * 5) % len(facts)]
    else:
        data = fc.next_fact()
    print(f"beauty fact: {data['title']}")
    story = to_story(data, n)
    sc.pick_story = lambda: (n, story)
    sc.voice()


if __name__ == "__main__":
    if "--send" in sys.argv:
        mc.send("💄 คลิปการ์ตูนหมูปัง (3D) พร้อมแล้ว")
    elif "voice" in sys.argv:
        voice()
    elif "video" in sys.argv:
        fs.use_look(fs.timeline().get("look", {}))
        sc.video()
    elif "advance" in sys.argv:
        fs.advance()
    else:
        sys.exit("use: beauty_story.py voice | video | advance | --send")

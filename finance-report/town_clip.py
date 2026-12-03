"""
3D "ในเมืองนี้..." clip: a blocky 3D หมูออม walks through a little town, grows each time
it picks up a coin, then passes a shop and either buys a treat and shrinks, or says no and keeps
growing (a new story from data/town_stories.json each time). Big words pop up one group at a
time as they are spoken. All our own design; rendered free with Blender on GitHub.

Steps (run by .github/workflows/town-clip.yml):
  python finance-report/town_clip.py voice     # voice + sound effects -> town-out/voice.wav, timeline.json
  blender -b -P finance-report/town_scene.py -- finance-report/town-out   # build the town, render frames
  python finance-report/town_clip.py video     # add the pop-up words -> clip.mp4, cover.jpg, frames.jpg
  python finance-report/town_clip.py --send    # push the clip to LINE_USER_ID (Fen only)
"""

import array
import json
import math
import re
import subprocess
import sys
import wave
from datetime import datetime
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import make_clip as mc  # noqa: E402  (voice, fonts, LINE sending)

mc.OUT = HERE / "town-out"
mc.WORK = mc.OUT / "work"
mc.CLIP_BRANCH = "town-clips"
FPS = 24
SR = mc.SR
LEAD, TAIL = 0.8, 1.2   # seconds of picture before the first word / after the last

# Stories live in data/town_stories.json and are used in turn (data/town_history.json remembers
# which comes next). In a story, "|" = one pop-up word group and {tag} = something happens on screen
# when this group is said: {coin} pick up a coin and grow, {buy} take the treat from the shop,
# {shrink} shrink, {skip} shake the head at the shop and walk on.
STORIES = HERE / "data" / "town_stories.json"
HISTORY = HERE / "data" / "town_history.json"


def pick_story():
    stories = json.loads(STORIES.read_text(encoding="utf-8"))
    nxt = json.loads(HISTORY.read_text(encoding="utf-8")).get("next", 0) if HISTORY.exists() else 0
    index = nxt % len(stories)
    return index, stories[index]


def advance(index):
    """Remember that this story was used, so the next clip tells the next one."""
    HISTORY.write_text(json.dumps({"next": index + 1}) + "\n", encoding="utf-8")
    print(f"next 3D story will be #{index + 1}")


# ---------- voice + sound effects ----------
def trim(snd, thr=600):
    """Cut the silence the voice service leaves before and after each phrase."""
    idx = [i for i in range(0, len(snd), 50) if abs(snd[i]) > thr]
    if not idx:
        return snd
    a = max(0, idx[0] - int(0.03 * SR))
    b = min(len(snd), idx[-1] + int(0.06 * SR))
    return snd[a:b]


def tone(audio, at, dur, f0, f1, amp, decay):
    """Mix a beep into the soundtrack: frequency slides f0 -> f1 over `dur` seconds."""
    start, n, phase = int(at * SR), int(dur * SR), 0.0
    if start + n > len(audio):
        audio.extend([0] * (start + n - len(audio)))
    for i in range(n):
        tt = i / SR
        phase += 2 * math.pi * (f0 + (f1 - f0) * tt / dur) / SR
        env = math.exp(-tt * decay) * min(1.0, i / (0.004 * SR))
        v = audio[start + i] + int(amp * env * math.sin(phase))
        audio[start + i] = max(-32000, min(32000, v))


def effect(audio, kind, t):
    if kind == "coin":      # ding-ding
        tone(audio, t, 0.09, 1319, 1319, 5000, 10)
        tone(audio, t + 0.09, 0.35, 1760, 1760, 5000, 7)
    elif kind in ("buy", "boba"):    # pop
        tone(audio, t, 0.14, 380, 900, 6000, 12)
    elif kind == "shrink":  # boing down
        tone(audio, t, 0.6, 700, 120, 6500, 2.5)
    elif kind == "skip":    # "uh-uh" (no thanks)
        tone(audio, t, 0.13, 520, 520, 4500, 9)
        tone(audio, t + 0.17, 0.2, 400, 400, 4500, 7)


def voice():
    mc.WORK.mkdir(parents=True, exist_ok=True)
    index, story = pick_story()
    print(f"3D story #{index}: {story['treat']}, {story['sky']}")
    chunks = []
    for sentence in story["story"]:
        for part in sentence.split("|"):
            chunks.append({"text": re.sub(r"\{\w+\}", "", part).strip(),
                           "tags": re.findall(r"\{(\w+)\}", part), "last": False})
        chunks[-1]["last"] = True
    paths = [mc.WORK / f"w{n:02d}.mp3" for n in range(len(chunks))]
    mc.speak_all([c["text"] for c in chunks], paths)

    audio = array.array("h", [0] * int(LEAD * SR))
    events = []
    for c, p in zip(chunks, paths):
        snd = trim(mc.samples(p))
        c["start"] = len(audio) / SR
        audio.extend(snd)
        c["end"] = len(audio) / SR
        audio.extend([0] * int((0.35 if c["last"] else 0.05) * SR))
        events += [{"type": tag, "t": c["start"]} for tag in c["tags"]]
    audio.extend([0] * int(TAIL * SR))
    for e in events:
        effect(audio, e["type"], e["t"])

    with wave.open(str(mc.OUT / "voice.wav"), "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(SR)
        wf.writeframes(audio.tobytes())
    timeline = {"fps": FPS, "duration": len(audio) / SR, "chunks": chunks, "events": events,
                "story": index, "treat": story["treat"], "sky": story["sky"], "seed": 3 + index,
                "caption": story["caption"]}
    (mc.OUT / "timeline.json").write_text(json.dumps(timeline, ensure_ascii=False, indent=1), encoding="utf-8")
    for c in chunks:
        print(f"{c['start']:5.2f}-{c['end']:5.2f}  {c['text']}  {c['tags'] or ''}")
    print(f"length {timeline['duration']:.1f} s, events: {events}")


# ---------- pop-up words on the rendered frames ----------
def ease_back(x):
    x, c = min(max(x, 0.0), 1.0), 1.70158
    return 1 + (c + 1) * (x - 1) ** 3 + c * (x - 1) ** 2


_words = {}


def word_sprite(text, gold):
    from PIL import Image, ImageDraw
    key = (text, gold)
    if key not in _words:
        probe = ImageDraw.Draw(Image.new("RGB", (1, 1)))
        size = 124
        while size > 60:
            f = mc.font(size)
            l, t, r, b = probe.textbbox((0, 0), text, font=f, stroke_width=10)
            if r - l <= 860:
                break
            size -= 6
        im = Image.new("RGBA", (r - l + 8, b - t + 8), (0, 0, 0, 0))
        ImageDraw.Draw(im).text((4 - l, 4 - t), text, font=f, fill=(255, 214, 64) if gold else (255, 255, 255),
                                stroke_width=10, stroke_fill=(0, 0, 0))
        _words[key] = im
    return _words[key]


def current_word(chunks, t):
    for k, c in enumerate(chunks):
        nxt = chunks[k + 1]["start"] if k + 1 < len(chunks) else c["end"] + 0.8
        stop = min(nxt, c["end"] + 0.25) if c["last"] else nxt
        if c["start"] <= t < stop:
            return c, t - c["start"]
    return None, 0


def video():
    from PIL import Image
    tl = json.loads((mc.OUT / "timeline.json").read_text(encoding="utf-8"))
    frames = sorted((mc.OUT / "render").glob("f*.png"))
    if not frames:
        sys.exit("no rendered frames found - did Blender fail?")
    print(f"{len(frames)} frames rendered")
    mc.WORK.mkdir(parents=True, exist_ok=True)
    clip = mc.OUT / "clip.mp4"
    enc = subprocess.Popen(
        ["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", "1080x1920",
         "-r", str(FPS), "-i", "-", "-i", str(mc.OUT / "voice.wav"), "-c:v", "libx264", "-preset", "veryfast",
         "-crf", "21", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "128k", "-ar", "44100",
         "-shortest", "-movflags", "+faststart", str(clip)], stdin=subprocess.PIPE)
    stills = {int(len(frames) * (k + 0.5) / 10) for k in range(10)}
    coin_t = next((e["t"] for e in tl["events"] if e["type"] == "coin"), 2.0)
    cover_i = min(len(frames) - 1, int((coin_t + 0.5) * FPS))
    for i, p in enumerate(frames):
        t = i / FPS
        img = Image.open(p).convert("RGB").resize((1080, 1920), Image.LANCZOS)
        c, since = current_word(tl["chunks"], t)
        if c and c["text"]:
            sp = word_sprite(c["text"], bool(c["tags"]))
            s = 0.6 + 0.4 * ease_back(since / 0.16)
            if abs(s - 1) > 0.01:
                sp = sp.resize((max(1, int(sp.width * s)), max(1, int(sp.height * s))), Image.LANCZOS)
            img.paste(sp, (500 - sp.width // 2, 620 - sp.height // 2), sp)
        if i in stills or i == cover_i:
            img.save(mc.WORK / f"s{i:05d}.png")
        enc.stdin.write(img.tobytes())
    enc.stdin.close()
    if enc.wait() != 0:
        raise RuntimeError("ffmpeg failed to make the video")

    Image.open(mc.WORK / f"s{cover_i:05d}.png").convert("RGB").save(mc.OUT / "cover.jpg", quality=85)
    shots = sorted(p for p in mc.WORK.glob("s*.png") if int(p.stem[1:]) in stills)
    cols, tw, th = 5, 270, 480
    sheet = Image.new("RGB", (cols * tw, -(-len(shots) // cols) * th), (0, 0, 0))
    for k, p in enumerate(shots):
        sheet.paste(Image.open(p).convert("RGB").resize((tw, th)), ((k % cols) * tw, (k // cols) * th))
    sheet.save(mc.OUT / "frames.jpg", quality=85)

    stamp = datetime.now(mc.sf.BKK).strftime("%Y-%m-%d-%H%M")
    caption = tl["caption"]
    meta = {"video": f"town-{stamp}.mp4", "cover": f"town-cover-{stamp}.jpg", "caption": caption,
            "date": stamp[:10], "story": tl["story"]}
    (mc.OUT / "meta.json").write_text(json.dumps(meta, ensure_ascii=False, indent=1), encoding="utf-8")
    (mc.OUT / "caption.txt").write_text(caption, encoding="utf-8")
    print(f"clip saved: {clip} ({len(frames) / FPS:.0f} s, {clip.stat().st_size / 1e6:.1f} MB)")


if __name__ == "__main__":
    if "--send" in sys.argv:
        mc.send("🏘️ คลิปเมืองหมูออม (3D) พร้อมแล้ว")
    elif "voice" in sys.argv:
        voice()
    elif "video" in sys.argv:
        video()
    elif "advance" in sys.argv:
        advance(json.loads((mc.OUT / "timeline.json").read_text(encoding="utf-8"))["story"])
    else:
        sys.exit("use: town_clip.py voice | video | advance | --send")

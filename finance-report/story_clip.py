"""
3D story clip ("เรื่องสั้นในโลกเกม"): two blocky characters act out a short story with
dialogue in a neon night town - several camera shots, named subtitles, music and sound.
All our own characters and stories (data/world_stories.json); rendered free with Blender.

Steps (run by .github/workflows/story-clip.yml):
  python finance-report/story_clip.py voice     # voices + music -> story-out/voice.wav, timeline.json
  blender -b -P finance-report/story_scene.py -- finance-report/story-out --part 0 --parts 16
  python finance-report/story_clip.py video     # subtitles, title, effects -> clip.mp4, cover.jpg, frames.jpg
  python finance-report/story_clip.py advance   # next run tells the next story
  python finance-report/story_clip.py --send    # push the clip to LINE_USER_ID (Fen only)
"""

import array
import json
import math
import random
import subprocess
import sys
import wave
from datetime import datetime
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import make_clip as mc  # noqa: E402  (voice services, fonts, Thai line wrapping, LINE sending)

mc.OUT = HERE / "story-out"
mc.WORK = mc.OUT / "work"
mc.CLIP_BRANCH = "story-clips"
FPS = 24
SR = mc.SR
LEAD = 0.7
NAME = "story"     # file names on the clip branch: story-<date>.mp4
OVERLAY = None     # optional extra drawing on each frame: OVERLAY(img, t, timeline) -> img
# background music chords (A minor - F - C - G: gentle and a bit sad) and how long each lasts
CHORDS = [(220.0, 261.6, 329.6), (174.6, 220.0, 261.6), (261.6, 329.6, 392.0), (196.0, 246.9, 293.7)]
CHORD_SECONDS = 4.0
PLUCKS = 0                       # > 0: that many soft plucked notes per chord on top of the pad
TITLE_FILL = (255, 214, 64)      # colour of the title in the first seconds
COOK_SOUND = "sizzle"            # or "pound" (mortar and pestle) or "bubble" (pets channel)
PET_CALL = "dog"                 # pets channel: whose voice the "call" sound is
STORIES = HERE / "data" / "world_stories.json"
HISTORY = HERE / "data" / "world_history.json"


def pick_story():
    stories = json.loads(STORIES.read_text(encoding="utf-8"))
    nxt = json.loads(HISTORY.read_text(encoding="utf-8")).get("next", 0) if HISTORY.exists() else 0
    return nxt % len(stories), stories[nxt % len(stories)]


def advance(index):
    HISTORY.write_text(json.dumps({"next": index + 1}) + "\n", encoding="utf-8")
    print(f"next story will be #{index + 1}")


# ---------- sound ----------
def mix(audio, at, snd, gain=1.0):
    start = int(at * SR)
    if start + len(snd) > len(audio):
        audio.extend([0] * (start + len(snd) - len(audio)))
    for i, v in enumerate(snd):
        audio[start + i] = max(-32000, min(32000, audio[start + i] + int(v * gain)))


def tone(audio, at, dur, f0, f1, amp, decay, square=False):
    start, n, phase = int(at * SR), int(dur * SR), 0.0
    if start + n > len(audio):
        audio.extend([0] * (start + n - len(audio)))
    for i in range(n):
        tt = i / SR
        phase += 2 * math.pi * (f0 + (f1 - f0) * tt / dur) / SR
        env = math.exp(-tt * decay) * min(1.0, i / (0.004 * SR))
        w = math.sin(phase)
        if square:
            w = 1.0 if w > 0 else -1.0
        audio[start + i] = max(-32000, min(32000, audio[start + i] + int(amp * env * w)))


def effect(audio, kind, t):
    rnd = random.Random(int(t * 100))
    if kind == "reset":      # glitch: falling buzz + crackles
        tone(audio, t, 0.7, 420, 55, 5200, 2.2, square=True)
        for k in range(4):
            at = t + 0.08 + k * 0.11
            mix(audio, at, [rnd.randint(-3500, 3500) for _ in range(int(0.04 * SR))])
    elif kind == "count":    # quiz countdown: tick-tock
        for k in range(6):
            tone(audio, t + 0.9 + k * 0.4, 0.08, 900 if k % 2 else 1200, 900, 2600, 30)
    elif kind == "cook" and COOK_SOUND == "pound":   # mortar and pestle: tok, tok, tok
        for k in range(5):
            tone(audio, t + 0.35 + k * 0.42, 0.14, 210, 110, 6500, 22)
    elif kind == "cook" and COOK_SOUND == "bubble":  # soft pops
        for k in range(9):
            f = rnd.randint(420, 900)
            tone(audio, t + 0.3 + k * 0.17, 0.09, f, f * 1.7, 1500, 26)
    elif kind == "move":     # exercising together: a short whistle, then a light beat
        for k in range(2):
            tone(audio, t + 0.02 + k * 0.16, 0.12, 2300, 2450, 1100, 9)
        for k in range(8):
            tone(audio, t + 0.45 + k * 0.475, 0.12, 150, 70, 3600, 20)
            tone(audio, t + 0.6875 + k * 0.475, 0.05, 1900, 1500, 700, 45)
    elif kind == "call":     # the pet says hello
        if PET_CALL == "dog":
            for k in range(2):
                tone(audio, t + 0.05 + k * 0.26, 0.15, 520, 210, 1500, 14, square=True)
        elif PET_CALL == "cat":
            tone(audio, t + 0.05, 0.22, 560, 900, 2600, 3)
            tone(audio, t + 0.24, 0.3, 900, 520, 2600, 6)
        elif PET_CALL == "parrot":
            for k in range(4):
                tone(audio, t + 0.05 + k * 0.14, 0.1, 2100, 3000, 1700, 18)
        else:
            for k in range(3):
                tone(audio, t + 0.05 + k * 0.13, 0.07, 1500, 1900, 1300, 26)
    elif kind == "cook":     # sizzle in the wok + a whoosh of flame
        n = int(1.4 * SR)
        mix(audio, t + 0.2, [int(rnd.randint(-2600, 2600) * min(1.0, i / 2000) * (1 - i / n)) for i in range(n)])
        tone(audio, t + 0.3, 0.5, 160, 320, 3000, 3)
    elif kind in ("reveal", "serve"):   # rising sparkle
        for k, f in enumerate((523, 659, 784, 1046, 1318, 1568)):
            tone(audio, t + 0.25 + k * 0.16, 0.5, f, f, 3600, 4.5)
    elif kind == "hearts":   # warm chime
        for k, f in enumerate((784, 988, 1175, 1568)):
            tone(audio, t + k * 0.22, 0.9, f, f, 3000, 3.0)
    elif kind == "wave":
        tone(audio, t, 0.12, 700, 1000, 2500, 10)


def music(audio, length):
    """Soft background pad: slow chords (A minor - F - C - G), quiet under the voices."""
    chords = CHORDS
    per = CHORD_SECONDS
    n = int(length * SR)
    if n > len(audio):
        audio.extend([0] * (n - len(audio)))
    two_pi = 2 * math.pi
    for i in range(n):
        t = i / SR
        k = int(t / per)
        local = t - k * per
        env = min(1.0, local / 0.9, (per - local) / 0.9) * min(1.0, t / 1.5, (length - t) / 1.5)
        if env <= 0:
            continue
        ch = chords[k % 4]
        v = sum(math.sin(two_pi * f * t) + 0.3 * math.sin(two_pi * 2 * f * t) for f in ch)
        audio[i] = max(-32000, min(32000, audio[i] + int(520 * env * v)))
    if PLUCKS:
        step, k = per / PLUCKS, 0
        while 0.5 + k * step < length - 1.5:
            f = 2 * chords[(k // PLUCKS) % 4][(0, 2, 1, 2)[k % 4]]
            tone(audio, k * step, 0.45, f, f, 750, 7)
            k += 1


def pitched(mp3, factor, out):
    """Make the (single) Google voice sound like different characters by moving its pitch."""
    mc.run(["ffmpeg", "-y", "-v", "error", "-i", str(mp3), "-ac", "1", "-ar", str(SR), "-af",
            f"asetrate={int(SR * factor)},aresample={SR},atempo={1 / factor:.4f}", str(out)])
    return out


def trim(snd, thr=500):
    idx = [i for i in range(0, len(snd), 50) if abs(snd[i]) > thr]
    if not idx:
        return snd
    return snd[max(0, idx[0] - int(0.03 * SR)):min(len(snd), idx[-1] + int(0.08 * SR))]


def record(lines, cast):
    """Each character gets their own Microsoft voice if it works; otherwise the Google voice for
    everyone, pitched up or down per character. Never a mix of the two."""
    paths = [mc.WORK / f"l{i:02d}.mp3" for i in range(len(lines))]
    try:
        for ln, p in zip(lines, paths):
            mc._say_retry("edge", cast[ln["who"]]["voice"], "+5%", mc.say_numbers(ln["text"]), p, tries=2)
        print("voices: Microsoft (one per character)")
        out = []
        for ln, p in zip(lines, paths):
            shift = cast[ln["who"]].get("edge_pitch", 1.0)
            out.append(trim(mc.samples(p if shift == 1.0 else pitched(p, shift, p.with_suffix(".wav")))))
        return out
    except Exception as e:
        print(f"Microsoft voices refused ({e}) - using the Google voice with a different pitch per character")
    out = []
    for ln, p in zip(lines, paths):
        mc._say_retry("google", "th", None, ln["text"], p)
        out.append(trim(mc.samples(pitched(p, cast[ln["who"]].get("pitch", 1.0), p.with_suffix(".wav")))))
    return out


def voice():
    mc.WORK.mkdir(parents=True, exist_ok=True)
    index, story = pick_story()
    cast, lines = story["cast"], story["lines"]
    print(f"story #{index}: {story['title']}")
    sounds = record(lines, cast)

    audio = array.array("h", [0] * int(LEAD * SR))
    events, shots, out_lines = [], [], []
    mouth = {who: [] for who in cast}
    for k, (ln, snd) in enumerate(zip(lines, sounds)):
        start = len(audio) / SR
        audio.extend(snd)
        end = len(audio) / SR
        audio.extend([0] * int((0.45 + ln.get("hold", 0)) * SR))
        out_lines.append({"who": ln["who"], "text": ln["text"], "start": start, "end": end,
                          "tags": ln.get("tags", []), **({"card": ln["card"]} if "card" in ln else {})})
        events += [{"type": tag, "t": start} for tag in ln.get("tags", [])]
        shots.append({"shot": ln["shot"], "t": 0.0 if k == 0 else max(0.0, start - 0.12)})
        # mouth opening per video frame while this character speaks
        per = SR / FPS
        loud = []
        for f in range(int(len(snd) / per) + 1):
            part = snd[int(f * per):int((f + 1) * per)][::3]
            loud.append(math.sqrt(sum(v * v for v in part) / max(1, len(part))) if part else 0.0)
        peak = (sorted(loud)[int(len(loud) * 0.9)] if loud else 1) or 1
        f0 = int(start * FPS)
        for who in cast:
            arr = mouth[who]
            if len(arr) < f0 + len(loud):
                arr.extend([0.0] * (f0 + len(loud) - len(arr)))
        for f, v in enumerate(loud):
            mouth[ln["who"]][f0 + f] = round(min(1.0, v / peak), 2)

    end_t = len(audio) / SR
    ending = story.get("ending", {})
    shots.append({"shot": ending.get("shot", "end"), "t": end_t - 0.2})
    events += [{"type": tag, "t": end_t} for tag in ending.get("tags", [])]
    total = end_t + ending.get("hold", 3.0)
    audio.extend([0] * int(max(0.0, total - len(audio) / SR) * SR))
    music(audio, total)
    for e in events:
        effect(audio, e["type"], e["t"])

    with wave.open(str(mc.OUT / "voice.wav"), "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(SR)
        wf.writeframes(audio.tobytes())
    timeline = {"fps": FPS, "duration": total, "lines": out_lines, "events": events, "shots": shots,
                "mouth": mouth, "cast": cast, "story": index, "title": story["title"],
                "caption": story["caption"], "seed": story.get("seed", 5), "look": story.get("look", {})}
    (mc.OUT / "timeline.json").write_text(json.dumps(timeline, ensure_ascii=False), encoding="utf-8")
    for ln in out_lines:
        print(f"{ln['start']:5.2f}-{ln['end']:5.2f} {ln['who']:>4}: {ln['text']} {ln['tags'] or ''}")
    print(f"length {total:.1f} s")


# ---------- subtitles, title and effects on the rendered frames ----------
def ease_back(x):
    x, c = min(max(x, 0.0), 1.0), 1.70158
    return 1 + (c + 1) * (x - 1) ** 3 + c * (x - 1) ** 2


_cache = {}


STICKY = {"ๆ", "ค่ะ", "คะ", "ครับ", "นะ", "นะคะ", "ฯ", "!", "?", "...", "…", "%"}   # never start a new row
_old_wrap = mc.wrap


def wrap(draw, text, fnt, width):
    """Like make_clip.wrap, but Thai rows only break between whole words (needs pythainlp)."""
    try:
        from pythainlp.tokenize import word_tokenize
    except Exception:
        return _old_wrap(draw, text, fnt, width)
    units = []      # (space before it or not, word)
    for i, chunk in enumerate(text.split()):
        for j, w in enumerate(word_tokenize(chunk, keep_whitespace=False)):
            glue = " " if i and j == 0 else ""
            if units and (w in STICKY or w[0] in mc.THAI_MARKS):
                units[-1] = (units[-1][0], units[-1][1] + glue + w)
            else:
                units.append((glue, w))
    rows, row = [], ""
    for glue, w in units:
        if row and draw.textlength(row + glue + w, font=fnt) > width:
            rows.append(row)
            row = w
        else:
            row = row + glue + w if row else w
    if row:
        rows.append(row)
    return [r for part in rows for r in (_old_wrap(draw, part, fnt, width)
                                        if draw.textlength(part, font=fnt) > width else [part])]


mc.wrap = wrap


def text_block(lines_text, size, fill, stroke=9):
    from PIL import Image, ImageDraw
    key = (tuple(lines_text), size, tuple(fill), stroke)
    if key not in _cache:
        f = mc.font(size)
        probe = ImageDraw.Draw(Image.new("RGB", (1, 1)))
        boxes = [probe.textbbox((0, 0), ln, font=f, stroke_width=stroke) for ln in lines_text]
        w = max(b[2] - b[0] for b in boxes) + 12
        step = int(size * 1.25)
        im = Image.new("RGBA", (w, step * len(lines_text) + 16), (0, 0, 0, 0))
        d = ImageDraw.Draw(im)
        for k, (ln, b) in enumerate(zip(lines_text, boxes)):
            d.text(((w - (b[2] - b[0])) // 2 - b[0], 6 + k * step - b[1]), ln, font=f, fill=tuple(fill),
                   stroke_width=stroke, stroke_fill=(10, 6, 20))
        _cache[key] = im
    return _cache[key]


def subtitle(text, who, cast):
    from PIL import Image, ImageDraw
    probe = ImageDraw.Draw(Image.new("RGB", (1, 1)))
    for size in (60, 54, 48, 42):     # long lines get smaller letters, so nothing is cut off
        rows = mc.wrap(probe, text, mc.font(size), 860)
        if len(rows) <= 3:
            break
    body = text_block(rows, size, (255, 255, 255))
    name = text_block([cast[who]["name"]], 50, cast[who]["label"], stroke=8)
    return name, body


def current_line(lines, t):
    for k, ln in enumerate(lines):
        nxt = lines[k + 1]["start"] - 0.05 if k + 1 < len(lines) else ln["end"] + 1.2
        if ln["start"] - 0.05 <= t < min(nxt, ln["end"] + 1.2):
            return ln, t - ln["start"]
    return None, 0


def video():
    from PIL import Image, ImageChops
    tl = json.loads((mc.OUT / "timeline.json").read_text(encoding="utf-8"))
    frames = sorted((mc.OUT / "render").glob("f*.png"))
    if not frames:
        sys.exit("no rendered frames found - did Blender fail?")
    print(f"{len(frames)} frames rendered")
    mc.WORK.mkdir(parents=True, exist_ok=True)
    cast, lines = tl["cast"], tl["lines"]
    resets = [e["t"] for e in tl["events"] if e["type"] == "reset"]
    reveal = next((e["t"] for e in tl["events"] if e["type"] == "reveal"), tl["duration"] / 2)
    subs = {}
    clip = mc.OUT / "clip.mp4"
    enc = subprocess.Popen(
        ["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", "1080x1920",
         "-r", str(FPS), "-i", "-", "-i", str(mc.OUT / "voice.wav"), "-c:v", "libx264", "-preset", "veryfast",
         "-crf", "20", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "160k", "-ar", "44100",
         "-shortest", "-movflags", "+faststart", str(clip)], stdin=subprocess.PIPE)
    # frame numbers come from the file names (a looks test only films a few of them)
    numbers = [int(p.stem[1:]) - 1 for p in frames]
    stills = {numbers[int(len(frames) * (k + 0.5) / 10)] for k in range(10)}
    cover_i = min(numbers, key=lambda v: abs(v - int((reveal + 2.2) * FPS)))
    from PIL import ImageDraw
    probe = ImageDraw.Draw(Image.new("RGB", (1, 1)))
    title = text_block(mc.wrap(probe, tl["title"], mc.font(84), 900)[:2], 84, TITLE_FILL, stroke=12)
    total = (numbers[-1] + 1) / FPS
    for i, p in zip(numbers, frames):
        t = i / FPS
        img = Image.open(p).convert("RGB").resize((1080, 1920), Image.LANCZOS)
        # glitch when the town resets: colours split, rows slide, white flash
        for r in resets:
            k = t - r
            if 0 <= k < 0.5:
                rnd = random.Random(i)
                amt = int(18 * (1 - k / 0.5)) + 2
                rch, gch, bch = img.split()
                img = Image.merge("RGB", (ImageChops.offset(rch, amt, 0), gch, ImageChops.offset(bch, -amt, 0)))
                for _ in range(5):
                    y0 = rnd.randint(0, 1800)
                    band = img.crop((0, y0, 1080, y0 + rnd.randint(20, 90)))
                    img.paste(ImageChops.offset(band, rnd.randint(-60, 60), 0), (0, y0))
                if k < 0.12:
                    img = Image.blend(img, Image.new("RGB", img.size, (255, 255, 255)), 0.6 * (1 - k / 0.12))
        # the story title pops in at the top for the first seconds (the hook)
        if t < 3.4:
            s = 0.5 + 0.5 * ease_back(t / 0.3)
            a = min(1.0, (3.4 - t) / 0.3)
            sp = title if abs(s - 1) < 0.01 else title.resize((int(title.width * s), int(title.height * s)))
            if a < 1:
                sp = sp.copy()
                sp.putalpha(sp.getchannel("A").point(lambda v: int(v * a)))
            img.paste(sp, (530 - sp.width // 2, 330 - sp.height // 2), sp)
        if OVERLAY is not None:
            img = OVERLAY(img, t, tl)
        # who is talking + what they say
        ln, since = current_line(lines, t)
        if ln:
            key = (ln["who"], ln["text"])
            if key not in subs:
                subs[key] = subtitle(ln["text"], ln["who"], cast)
            name, body = subs[key]
            rise = int(24 * (1 - min(1.0, max(0.0, since) / 0.18)))
            img.paste(name, (530 - name.width // 2, 1400 + rise), name)
            img.paste(body, (530 - body.width // 2, 1465 + rise), body)
        if t > total - 0.8:   # fade out
            img = Image.blend(img, Image.new("RGB", img.size, (0, 0, 0)), min(1.0, (t - total + 0.8) / 0.8))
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
    meta = {"video": f"{NAME}-{stamp}.mp4", "cover": f"{NAME}-cover-{stamp}.jpg", "caption": tl["caption"],
            "date": stamp[:10], "story": tl["story"], "title": tl["title"]}
    (mc.OUT / "meta.json").write_text(json.dumps(meta, ensure_ascii=False, indent=1), encoding="utf-8")
    (mc.OUT / "caption.txt").write_text(tl["caption"], encoding="utf-8")
    print(f"clip saved: {clip} ({total:.0f} s, {clip.stat().st_size / 1e6:.1f} MB)")


if __name__ == "__main__":
    if "--send" in sys.argv:
        mc.send("🎬 คลิปเรื่องสั้น 3D พร้อมแล้ว")
    elif "voice" in sys.argv:
        voice()
    elif "video" in sys.argv:
        video()
    elif "advance" in sys.argv:
        advance(json.loads((mc.OUT / "timeline.json").read_text(encoding="utf-8"))["story"])
    else:
        sys.exit("use: story_clip.py voice | video | advance | --send")

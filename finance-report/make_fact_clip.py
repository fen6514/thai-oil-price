"""
Daily "money fact" TikTok clip: หมูออม explains one simple finance fact or tip.

Each day's script (topic, 4-6 scenes with an emoji, a big headline, a speech-bubble
line and what หมูออม says) comes from the checked list in data/money_facts.json (free).
Optional, paid: if a FACT_CLAUDE_API_KEY secret is added, Claude writes a new one daily. The picture,
voice and animation reuse make_clip.py. Topics already used are remembered in
finance-report/data/fact_history.json so they don't repeat.

How the workflow runs it:
  python finance-report/make_fact_clip.py           # write script with Claude, make the clip in finance-report/fact-out/
  (workflow pushes the clip to the "fact-clips" branch and saves fact_history.json)
  python finance-report/make_fact_clip.py --send    # push the clip to LINE_USER_ID

Secrets (GitHub secrets - never put them in this file):
  FACT_CLAUDE_API_KEY - Claude API key (the workflow passes it as ANTHROPIC_API_KEY)
  FINANCE_LINE_TOKEN, LINE_USER_ID - same as the daily news clip
"""

import json
import math
import sys
from datetime import datetime
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import make_clip as mc  # noqa: E402  (piggy, voice, video, LINE sending)

mc.OUT = HERE / "fact-out"
mc.WORK = mc.OUT / "work"
mc.CLIP_BRANCH = "fact-clips"
mc.HEADER = "หมูออมสอนเรื่องเงิน"
HISTORY = HERE / "data" / "fact_history.json"
MODEL = "claude-opus-5-5"

SYSTEM = """You write the script for a short daily TikTok clip in Thai. The presenter is
"หมูออม", a friendly cartoon piggy bank (female voice: end sentences with ค่ะ / นะคะ).
Each clip teaches ONE simple personal-finance fact, idea or tip to ordinary Thai people
who know nothing about finance. Make it fun, warm and very easy to understand.

Good topics: saving habits, budgeting (e.g. 50/30/20), emergency funds, compound interest,
inflation, how credit-card / loan interest adds up, minimum-payment traps, avoiding scams,
what a stock / bond / mutual fund / gold / savings account is, diversification, DCA,
risk vs return, needs vs wants, the history of money, surprising money facts.

Accuracy rules (very important - nobody checks the clip before it is posted):
- Only well-established, evergreen facts. If unsure about a fact, choose another topic.
- Do NOT state current figures that change (tax rates or brackets, interest rates,
  prices, laws, product terms). For number examples, use simple made-up numbers and
  say so (e.g. "สมมติว่า...").
- No advice to buy or sell any specific stock, fund, coin, company or product, no
  predictions, no promises of profit.
- Don't mention that you are an AI.

Format:
- title: the topic, max ~30 Thai characters (shown on every frame).
- scenes: 5 scenes (4-6 allowed). Scene 1 = a hook question or surprising fact.
  Middle scenes = the explanation and one simple example. Last scene = "สรุป" with one
  practical takeaway.
  - emoji: exactly ONE common emoji that pictures the scene (e.g. 💰 🐷 📈 🧾 🏦 💳 ⏳).
  - headline: big on-screen text, max ~35 Thai characters.
  - bubble: speech-bubble text, max ~35 Thai characters.
  - speech: what หมูออม says, 1-2 short spoken sentences (about 20-40 Thai words).
  The whole clip should be about 45-60 seconds when read aloud.
- caption: a short, catchy TikTok caption in Thai (one line, may include 1-2 emoji).
- hashtags: 4-6 Thai hashtags without spaces, each starting with #."""

SCHEMA = {
    "type": "object",
    "properties": {
        "title": {"type": "string"},
        "scenes": {"type": "array", "items": {
            "type": "object",
            "properties": {"emoji": {"type": "string"}, "headline": {"type": "string"},
                           "bubble": {"type": "string"}, "speech": {"type": "string"}},
            "required": ["emoji", "headline", "bubble", "speech"],
            "additionalProperties": False}},
        "caption": {"type": "string"},
        "hashtags": {"type": "array", "items": {"type": "string"}},
    },
    "required": ["title", "scenes", "caption", "hashtags"],
    "additionalProperties": False,
}


def past_topics():
    try:
        return json.loads(HISTORY.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return []


FACTS = HERE / "data" / "money_facts.json"


def next_fact():
    """Free: the next fact from money_facts.json that wasn't used recently (loops when all are used)."""
    facts = json.loads(FACTS.read_text(encoding="utf-8"))
    recent = [h["title"] for h in past_topics()][-(len(facts) - 1):] if len(facts) > 1 else []
    for fact in facts:
        if fact["title"] not in recent and valid(fact):
            print(f"fact from the list: {fact['title']} ({len(facts)} facts in the list)")
            return fact
    sys.exit("no usable fact in money_facts.json")


def valid(data):
    try:
        return (isinstance(data["title"], str) and 3 <= len(data["scenes"]) <= 7
                and all(all(isinstance(s[k], str) and s[k].strip()
                            for k in ("emoji", "headline", "bubble", "speech")) for s in data["scenes"])
                and isinstance(data["caption"], str) and isinstance(data["hashtags"], list))
    except (KeyError, TypeError):
        return False


def write_script():
    """Today's script: free fact list by default; Claude writes a new one only if a
    FACT_CLAUDE_API_KEY secret is ever added (paid)."""
    import os
    if not os.environ.get("ANTHROPIC_API_KEY", "").strip():
        return next_fact()
    used = [h["title"] for h in past_topics()][-90:]
    today = datetime.now(mc.sf.BKK).strftime("%Y-%m-%d")
    ask = (f"Today is {today}. Write today's clip.\n"
           "Topics already used (pick something clearly different):\n"
           + ("\n".join(f"- {t}" for t in used) if used else "- (none yet)"))
    try:
        import anthropic
    except ImportError:
        sys.exit("anthropic package not installed")
    client = anthropic.Anthropic(max_retries=3)
    try:
        response = client.beta.messages.create(
            model=MODEL,
            max_tokens=16000,
            betas=["server-side-fallback-2026-07-01"],
            fallbacks="default",
            output_config={"effort": "medium",
                           "format": {"type": "json_schema", "schema": SCHEMA}},
            system=SYSTEM,
            messages=[{"role": "user", "content": ask}],
        )
    except anthropic.AuthenticationError:
        sys.exit("Claude API key is wrong - update the FACT_CLAUDE_API_KEY secret")
    except anthropic.RateLimitError:
        sys.exit("Claude rate limit or no credit left - check billing at platform.claude.com")
    except anthropic.APIStatusError as e:
        sys.exit(f"Claude API error {e.status_code}: {e.message}")
    except anthropic.APIConnectionError:
        sys.exit("could not reach the Claude API")
    if response.stop_reason != "end_turn":
        sys.exit(f"Claude stopped early ({response.stop_reason}) - no clip today")
    try:
        data = json.loads(next(b.text for b in response.content if b.type == "text"))
    except (StopIteration, ValueError) as e:
        sys.exit(f"could not read Claude's answer: {e}")
    u = response.usage
    print(f"Claude usage: input {u.input_tokens} tokens, output {u.output_tokens} tokens")
    if not 3 <= len(data["scenes"]) <= 7:
        sys.exit(f"Claude returned {len(data['scenes'])} scenes - expected 4-6")
    return data


def to_scenes(data):
    scenes = [{"title": data["title"], "emoji": s["emoji"].strip()[:8],
               "big": (s["headline"].strip(), None),
               "lines": [(s["bubble"].strip(), s["speech"].strip())]}
              for s in data["scenes"]]
    scenes.append({"title": data["title"], "emoji": "🐷",
                   "big": ("ความรู้เรื่องเงินง่าย ๆ ทุกวัน", "ข้อมูลเพื่อการเรียนรู้ ไม่ใช่คำแนะนำการลงทุน"),
                   "lines": [("กดติดตามหมูออมด้วยนะ",
                              "ถ้าได้ความรู้ กดติดตามหมูออมไว้นะคะ พรุ่งนี้มีเรื่องใหม่มาเล่าค่ะ")]})
    return scenes


# ---------- animation: everything on screen moves ----------
# Each scene: new background colour fades in, the emoji pops in with sparkles over turning
# light rays and keeps floating, the headline slides up line by line with a gold underline,
# the speech bubble pops out, หมูออม hops and a coin drops into its slot. Gold coins float
# up in the background; the last scene rains confetti while หมูออม bounces.
import random  # noqa: E402
from functools import lru_cache  # noqa: E402

W, H = mc.W, mc.H
CX = (mc.LEFT + mc.TEXT_RIGHT) // 2   # centre of the safe area (TikTok's buttons are on the right)
STROKE = (24, 12, 44)
SCENE_COLOURS = [((38, 16, 74), (112, 38, 128)),    # purple
                 ((6, 46, 70), (14, 112, 124)),     # teal
                 ((12, 22, 64), (36, 84, 170)),     # blue
                 ((66, 18, 40), (160, 52, 82)),     # berry
                 ((10, 52, 40), (22, 122, 82))]     # green
SMALL_PRINT = "ข้อมูลเพื่อการเรียนรู้ ไม่ใช่คำแนะนำการลงทุน"
_rnd = random.Random(7)
FLOATERS = [(_rnd.uniform(0, W), _rnd.uniform(0, H + 200), _rnd.choice([36, 48, 60]),
             _rnd.uniform(35, 80), _rnd.uniform(0, 6.3), _rnd.choice([0.3, 0.45])) for _ in range(11)]
CONFETTI_COLOURS = [(255, 209, 64), (255, 105, 140), (90, 200, 255), (130, 230, 140), (255, 255, 255)]
CONFETTI = [(_rnd.uniform(0, W), _rnd.uniform(-H, -20), _rnd.uniform(280, 520), _rnd.uniform(0, 6.3),
             _rnd.choice(CONFETTI_COLOURS), _rnd.uniform(10, 18)) for _ in range(60)]


def _pil():
    from PIL import Image, ImageDraw, ImageFilter, ImageOps
    return Image, ImageDraw, ImageFilter, ImageOps


def clamp(x):
    return min(max(x, 0.0), 1.0)


def ease_out(x):
    return 1 - (1 - clamp(x)) ** 3


def ease_back(x):   # overshoots a little, then settles = "pop"
    x, c = clamp(x), 1.70158
    return 1 + (c + 1) * (x - 1) ** 3 + c * (x - 1) ** 2


def faded(im, a):
    if a >= 0.99:
        return im
    out = im.copy()
    out.putalpha(out.getchannel("A").point([int(v * max(a, 0.0)) for v in range(256)]))
    return out


def paste(img, sprite, x, y):
    img.paste(sprite, (int(round(x)), int(round(y))), sprite)


@lru_cache(None)
def probe():
    Image, ImageDraw, _, _ = _pil()
    return ImageDraw.Draw(Image.new("RGB", (1, 1)))


@lru_cache(None)
def gradient(i):
    Image, ImageDraw, ImageFilter, _ = _pil()
    top, bottom = SCENE_COLOURS[i % len(SCENE_COLOURS)]
    img = Image.new("RGB", (W, H))
    d = ImageDraw.Draw(img)
    for y in range(H):
        t = y / (H - 1)
        d.line([(0, y), (W, y)], fill=tuple(int(a + (b - a) * t) for a, b in zip(top, bottom)))
    mask = Image.new("L", (W, H), 0)
    m = ImageDraw.Draw(mask)
    rnd = random.Random(i)
    for _ in range(7):   # soft light spots
        x, y, r = rnd.randint(0, W), rnd.randint(0, H), rnd.randint(140, 360)
        m.ellipse([x - r, y - r, x + r, y + r], fill=rnd.randint(20, 50))
    mask = mask.filter(ImageFilter.GaussianBlur(80))
    return Image.composite(Image.new("RGB", (W, H), (255, 255, 255)), img, mask)


@lru_cache(None)
def text_sprite(text, size, fill, bold=True, stroke=5):
    Image, ImageDraw, _, _ = _pil()
    f = mc.font(size, bold)
    l, t, r, b = probe().textbbox((0, 0), text, font=f, stroke_width=stroke)
    im = Image.new("RGBA", (r - l + 4, b - t + 4), (0, 0, 0, 0))
    ImageDraw.Draw(im).text((2 - l, 2 - t), text, font=f, fill=fill, stroke_width=stroke, stroke_fill=STROKE)
    return im, t - 2


@lru_cache(None)
def static_layer(title):
    """Header, date and title (top) and the small print (bottom), as see-through pictures."""
    Image, ImageDraw, _, _ = _pil()
    canvas = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(canvas)
    d.text((mc.LEFT, 120), mc.HEADER, font=mc.font(34), fill=mc.GOLD)
    d.text((mc.LEFT, 168), mc.sf.thai_today(), font=mc.font(36, bold=False), fill=mc.MUTED)
    y = 250
    for ln in mc.wrap(d, title, mc.font(72), mc.TEXT_RIGHT - mc.LEFT)[:2]:
        d.text((mc.LEFT, y), ln, font=mc.font(72), fill=mc.WHITE, stroke_width=4, stroke_fill=STROKE)
        y += 92
    d.text((mc.LEFT, 1700), SMALL_PRINT, font=mc.font(30, False), fill=mc.MUTED)
    return canvas.crop((0, 0, W, y + 30)), canvas.crop((0, 1680, W, 1760)), y


@lru_cache(None)
def coin(size, alpha=1.0):
    Image, ImageDraw, _, _ = _pil()
    s = size * 3
    im = Image.new("RGBA", (s, s), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.ellipse([0, 0, s - 1, s - 1], fill=(214, 160, 40), outline=(150, 100, 20), width=max(2, s // 14))
    m = s // 6
    d.ellipse([m, m, s - 1 - m, s - 1 - m], fill=(246, 200, 80))
    d.text((s / 2, s / 2), "฿", font=mc.font(int(s * 0.5)), fill=(170, 110, 20), anchor="mm")
    return faded(im.resize((size, size), Image.LANCZOS), alpha)


@lru_cache(None)
def rays():
    Image, ImageDraw, _, ImageOps = _pil()
    s = 720
    im = Image.new("RGBA", (s, s), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    for k in range(12):
        d.pieslice([0, 0, s, s], k * 30, k * 30 + 14, fill=(255, 255, 255, 40))
    from PIL import ImageChops
    fall = ImageOps.invert(Image.radial_gradient("L").resize((s, s)))   # fade towards the edge
    im.putalpha(ImageChops.multiply(im.getchannel("A"), fall))
    return im


@lru_cache(None)
def glow():
    Image, _, _, ImageOps = _pil()
    s = 520
    fall = ImageOps.invert(Image.radial_gradient("L").resize((s, s)))
    im = Image.new("RGBA", (s, s), (255, 232, 160, 0))
    im.putalpha(fall.point(lambda v: int(max(0, v - 60) * 0.7)))
    return im


@lru_cache(None)
def emoji(ch):
    return mc.emoji_picture(ch, 300)


@lru_cache(None)
def bubble_sprite(text):
    Image, ImageDraw, _, _ = _pil()
    canvas = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    mc.bubble(ImageDraw.Draw(canvas), text)
    box = canvas.getbbox()
    return canvas.crop(box), box[0], box[1]


def star(d, cx, cy, r, fill):
    pts = []
    for k in range(8):
        a = k * math.pi / 4
        rr = r if k % 2 == 0 else r * 0.32
        pts.append((cx + rr * math.cos(a), cy + rr * math.sin(a)))
    d.polygon(pts, fill=fill)


def burst(d, cx, cy, p, n=10, near=120, far=340, size=20):
    if not 0 <= p < 1:
        return
    r = near + (far - near) * ease_out(p)
    for k in range(n):
        a = k * 2 * math.pi / n + 0.3
        col = (255, 220, 90) if k % 2 else (255, 255, 255)
        star(d, cx + r * math.cos(a), cy + r * math.sin(a), size * (1 - p) + 3, col + (int(255 * (1 - p)),))


def animated_frame(info):
    Image, ImageDraw, _, _ = _pil()
    scene, t, ts = info["scene"], info["t"], info["ts"]
    i, count = info["index"], info["count"]
    outro = i == count - 1

    # background: this scene's colour fades in over the last one
    img = (Image.blend(gradient(i - 1), gradient(i), ease_out(ts / 0.4)) if i > 0 and ts < 0.4
           else gradient(i).copy())
    d = ImageDraw.Draw(img, "RGBA")

    # gold coins floating up and turning
    for x0, y0, size, speed, phase, alpha in FLOATERS:
        y = (y0 - speed * t) % (H + 200) - 100
        x = x0 + 28 * math.sin(t * 1.1 + phase)
        c = coin(size, alpha)
        w = max(4, int(c.width * abs(math.cos(t * 1.6 + phase))))
        paste(img, c.resize((w, c.height)), x - w / 2, y - c.height / 2)

    top, bottom, title_bottom = static_layer(scene["title"])
    ecy = title_bottom + 220   # emoji centre

    # turning light rays + pulsing glow behind the emoji
    r = rays().rotate(t * 25, resample=Image.BICUBIC)
    paste(img, faded(r, ts / 0.5), CX - r.width / 2, ecy - r.height / 2)
    g = glow()
    gs = int(g.width * (0.92 + 0.08 * math.sin(t * 4)))
    g = g.resize((gs, gs))
    paste(img, faded(g, ts / 0.5), CX - gs / 2, ecy - gs / 2)

    paste(img, top, 0, 0)
    paste(img, bottom, 0, 1680)

    # emoji: pops in with sparkles, then floats and rocks
    burst(d, CX, ecy, (ts - 0.25) / 0.7)
    em = emoji(scene["emoji"]) if scene.get("emoji") else None
    if em is not None:
        s = ease_back(ts / 0.45)
        if s > 0.02:
            e2 = em if abs(s - 1) < 0.01 else em.resize(
                (max(1, int(em.width * s)), max(1, int(em.height * s))), Image.LANCZOS)
            e2 = e2.rotate(7 * math.sin(t * 2 * math.pi / 2.8), resample=Image.BICUBIC, expand=True)
            paste(img, e2, CX - e2.width / 2, ecy + 14 * math.sin(t * 2 * math.pi / 2.2) - e2.height / 2)

    # headline: lines slide up one by one, then a gold underline grows
    main_text, small = scene.get("big") or ("", None)
    f = mc.font(66)
    lines = mc.wrap(probe(), main_text, f, mc.TEXT_RIGHT - mc.LEFT)[:4]
    y, step = ecy + 210, int(66 * 1.3)
    for k, ln in enumerate(lines):
        e = ease_out((ts - 0.45 - 0.15 * k) / 0.4)
        if e > 0:
            sp, oy = text_sprite(ln, 66, (255, 255, 255))
            paste(img, faded(sp, e), CX - sp.width / 2, y + k * step + oy + 80 * (1 - e))
    yb = y + len(lines) * step
    if lines:
        grow = ease_out((ts - 0.6 - 0.15 * len(lines)) / 0.4)
        if grow > 0:
            half = max(probe().textlength(ln, font=f) for ln in lines) / 2 * grow
            d.rounded_rectangle([CX - half, yb + 6, CX + half, yb + 20], 7, fill=mc.GOLD)
    if small:
        e = ease_out((ts - 1.2) / 0.5)
        if e > 0:
            for k, ln in enumerate(mc.wrap(probe(), small, mc.font(38, False), mc.TEXT_RIGHT - mc.LEFT)[:2]):
                sp, oy = text_sprite(ln, 38, mc.GOLD, False, 3)
                paste(img, faded(sp, e), CX - sp.width / 2, yb + 50 + k * 50 + oy)

    # หมูออม: hops in each scene (bounces all through the last one), bobs and rocks
    bob = 8 * math.sin(t * 2 * math.pi / 1.6)
    if outro:
        hop = 55 * math.sin(math.pi * ((ts % 0.9) / 0.9))
        squash = 0.0
    else:
        hop = 75 * math.sin(math.pi * clamp(ts / 0.5)) if ts < 0.5 else 0.0
        squash = 0.09 * math.sin(math.pi * (ts - 0.5) / 0.2) if 0.5 <= ts < 0.7 else 0.0
    cx = mc.PIG_X + 180
    shadow = 110 * (1 - hop / 160)
    d.ellipse([cx - shadow, mc.PIG_Y + 312, cx + shadow, mc.PIG_Y + 336], fill=(0, 0, 0, 70))

    # a coin drops into the piggy's slot
    if not outro:
        p = (ts - 0.6) / 0.5
        if 0 <= p < 1:
            c = coin(64)
            w = max(4, int(64 * abs(math.cos(ts * 9))))
            yc = (mc.PIG_Y - 260) + (mc.PIG_Y + bob + 130 - (mc.PIG_Y - 260)) * p * p
            paste(img, c.resize((w, 64)), cx - w / 2, yc - 32)

    pg = mc.pig(info["mouth"], info["blink"])
    if squash:
        pg = pg.resize((int(360 * (1 + squash)), int(340 * (1 - squash))), Image.LANCZOS)
    pg = pg.rotate(4 * math.sin(t * 2 * math.pi / 2.1), resample=Image.BICUBIC, expand=True)
    cy = mc.PIG_Y + 170 + bob - hop + 340 * squash / 2
    paste(img, pg, cx - pg.width / 2, cy - pg.height / 2)
    if not outro:
        burst(d, cx, mc.PIG_Y + 80 + bob, (ts - 1.1) / 0.35, n=6, near=20, far=90, size=14)  # "ding!"

    # speech bubble pops out of the piggy's mouth
    if info["caption"]:
        e = (ts - 0.3) / 0.35
        if e > 0:
            b, bx, by = bubble_sprite(info["caption"])
            s = max(0.05, ease_back(e))
            if abs(s - 1) > 0.01:
                b = b.resize((max(1, int(b.width * s)), max(1, int(b.height * s))), Image.LANCZOS)
            ax, ay = 334, 1490 + 3 * math.sin(t * 3)   # tail tip
            paste(img, b, ax + (bx - ax) * s, ay + (by - 1490) * s)

    # confetti on the last scene
    if outro:
        for x0, y0, speed, phase, col, sz in CONFETTI:
            yy = y0 + speed * ts
            if -20 < yy < H + 20:
                xx = x0 + 40 * math.sin(ts * 2 + phase)
                a = ts * 5 + phase
                pts = [(xx + dx * math.cos(a) - dy * math.sin(a), yy + dx * math.sin(a) + dy * math.cos(a))
                       for dx, dy in ((-sz, -sz / 2), (sz, -sz / 2), (sz, sz / 2), (-sz, sz / 2))]
                d.polygon(pts, fill=col)

    # progress: bar along the top + one dot per scene
    d.rectangle([0, 0, W, 10], fill=(255, 255, 255, 40))
    d.rectangle([0, 0, int(W * min(1.0, t / info["total"])), 10], fill=mc.GOLD)
    for k in range(count):
        x = mc.TEXT_RIGHT - (count - 1 - k) * 34
        rr = 12 + 2 * math.sin(t * 6) if k == i else 8
        d.ellipse([x - rr, 140 - rr, x + rr, 140 + rr],
                  fill=mc.GOLD if k <= i else (255, 255, 255, 80))
    return img


def main():
    if "--send" in sys.argv:
        mc.send("🐷 คลิปความรู้การเงินวันนี้พร้อมแล้ว")
        return
    mc.FRAME_HOOK = animated_frame
    mc.WORK.mkdir(parents=True, exist_ok=True)
    data = write_script()
    print(f"topic: {data['title']}")
    for s in data["scenes"]:
        print(f"  {s['emoji']} {s['headline']} | {s['bubble']} | {s['speech']}")
    mc.build_clip(to_scenes(data))

    tags = [t if t.startswith("#") else "#" + t for t in data["hashtags"]]
    for t in ("#หมูออม", "#ความรู้การเงิน"):
        if t not in tags:
            tags.append(t)
    caption = f"{data['caption'].strip()}\n{' '.join(t.replace(' ', '') for t in tags)}"
    stamp = datetime.now(mc.sf.BKK).strftime("%Y-%m-%d-%H%M")
    meta = {"video": f"fact-{stamp}.mp4", "cover": f"fact-cover-{stamp}.jpg", "caption": caption,
            "title": data["title"]}
    (mc.OUT / "meta.json").write_text(json.dumps(meta, ensure_ascii=False, indent=1), encoding="utf-8")
    (mc.OUT / "caption.txt").write_text(caption, encoding="utf-8")
    (mc.OUT / "script.json").write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")

    history = past_topics() + [{"date": stamp[:10], "title": data["title"]}]
    HISTORY.parent.mkdir(exist_ok=True)
    HISTORY.write_text(json.dumps(history[-200:], ensure_ascii=False, indent=1), encoding="utf-8")
    print("caption:\n" + caption)


if __name__ == "__main__":
    main()

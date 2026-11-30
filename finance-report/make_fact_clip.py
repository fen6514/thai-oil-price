"""
Daily "money fact" TikTok clip: หมูออม explains one simple finance fact or tip.

An AI writes a new, easy Thai script every day - free GitHub Models (GPT-4.1) by default,
or Claude if a FACT_CLAUDE_API_KEY secret is ever added (topic, 4-6 scenes with an
emoji, a big headline, a speech-bubble line and what หมูออม says). The picture,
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


GITHUB_MODELS_URL = "https://models.github.ai/inference/chat/completions"
GITHUB_MODELS = ["openai/gpt-4.1", "openai/gpt-4o", "openai/gpt-4o-mini"]  # tried in order
JSON_SHAPE = """

Reply with ONLY a JSON object of exactly this shape (no other text):
{"title": "...", "scenes": [{"emoji": "...", "headline": "...", "bubble": "...", "speech": "..."}],
 "caption": "...", "hashtags": ["#...", "#..."]}"""


def valid(data):
    try:
        return (isinstance(data["title"], str) and 3 <= len(data["scenes"]) <= 7
                and all(all(isinstance(s[k], str) and s[k].strip()
                            for k in ("emoji", "headline", "bubble", "speech")) for s in data["scenes"])
                and isinstance(data["caption"], str) and isinstance(data["hashtags"], list))
    except (KeyError, TypeError):
        return False


def write_script_free(ask):
    """Free: GitHub Models, using the workflow's own GITHUB_TOKEN (needs 'models: read')."""
    import os
    import urllib.error
    import urllib.request
    token = os.environ.get("GITHUB_TOKEN", "").strip()
    if not token:
        sys.exit("GITHUB_TOKEN is missing - the workflow must pass it")
    for model in GITHUB_MODELS:
        body = {"model": model, "temperature": 0.9, "response_format": {"type": "json_object"},
                "messages": [{"role": "system", "content": SYSTEM + JSON_SHAPE},
                             {"role": "user", "content": ask}]}
        req = urllib.request.Request(GITHUB_MODELS_URL, data=json.dumps(body).encode("utf-8"),
                                     method="POST",
                                     headers={"Authorization": f"Bearer {token}",
                                              "Content-Type": "application/json",
                                              "Accept": "application/vnd.github+json",
                                              "X-GitHub-Api-Version": "2022-11-28"})
        raw = ""
        try:
            with urllib.request.urlopen(req, timeout=120) as r:
                raw = r.read().decode("utf-8", "replace")
            content = json.loads(raw)["choices"][0]["message"]["content"] or ""
            raw = content
            # tolerate ```json fences or a sentence around the JSON
            start, end = content.find("{"), content.rfind("}")
            data = json.loads(content[start:end + 1])
        except urllib.error.HTTPError as e:
            print(f"{model}: HTTP {e.code} {e.read().decode('utf-8', 'replace')[:300]}", file=sys.stderr)
            continue
        except Exception as e:
            print(f"{model}: {e} | reply starts: {raw[:300]!r}", file=sys.stderr)
            continue
        if valid(data):
            print(f"script written by {model} (GitHub Models, free)")
            return data
        print(f"{model}: answer had the wrong shape - trying the next model", file=sys.stderr)
    sys.exit("GitHub Models could not write a script today")


def write_script():
    """Today's script: Claude if a FACT_CLAUDE_API_KEY secret exists, otherwise free GitHub Models."""
    import os
    used = [h["title"] for h in past_topics()][-90:]
    today = datetime.now(mc.sf.BKK).strftime("%Y-%m-%d")
    ask = (f"Today is {today}. Write today's clip.\n"
           "Topics already used (pick something clearly different):\n"
           + ("\n".join(f"- {t}" for t in used) if used else "- (none yet)"))
    if not os.environ.get("ANTHROPIC_API_KEY", "").strip():
        return write_script_free(ask)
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


def main():
    if "--send" in sys.argv:
        mc.send("🐷 คลิปความรู้การเงินวันนี้พร้อมแล้ว")
        return
    mc.OUT.mkdir(exist_ok=True)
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

"""Post MooOom clips to TikTok with the official Content Posting API.

Runs only inside GitHub Actions. The client secret comes from a GitHub Secret
(env TIKTOK_SECRET) and is never printed. Tokens are kept in an ENCRYPTED file
(AES-GCM, key made from the client secret) on the "tiktok-store" branch, so the
public repo never contains a readable token.

  python tiktok_post.py connect --mode sandbox --code <one-time code>
  python tiktok_post.py post    --mode sandbox --clip money-fact --privacy SELF_ONLY
"""
import argparse
import hashlib
import json
import os
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

from cryptography.hazmat.primitives.ciphers.aead import AESGCM

# Client keys are public IDs (also used on the connect web page).
CLIENT_KEYS = {"sandbox": "sbaw0hp41nhzsf501r", "live": "awti05xhd1gs1zw2"}
REDIRECT_URI = "https://fen6514.github.io/thai-oil-price/callback.html"
API = "https://open.tiktokapis.com"
REPO_RAW = "https://raw.githubusercontent.com/fen6514/thai-oil-price"
CLIPS = {"money-fact": "fact-clips", "news": "clips", "3d-town": "town-clips", "food": "food-clips", "pets": "pet-clips",
         "health": "health-clips", "beauty": "beauty-clips"}
# Each TikTok account (channel) has its own saved login. "money" = the first account (หมูออม).
ACCOUNTS = {"money": "ช่องการเงิน (หมูออม)", "food": "ช่องอาหาร (หมูเชฟ)", "pets": "ช่องสัตว์เลี้ยง (หมอหมู)",
            "health": "ช่องสุขภาพ (โค้ชหมู)", "beauty": "ช่องความงามและแฟชั่น (หมูปัง)"}
ONE_CLIP = ("food", "pets", "health", "beauty")   # channels with one kind of clip (same name as the account)
ACCOUNT = "money"   # set from --account
STORE = Path(os.environ.get("TIKTOK_STORE", "tt-store"))
MAX_SINGLE = 64 * 1024 * 1024
CHUNK = 10 * 1024 * 1024


def secret() -> str:
    s = os.environ.get("TIKTOK_SECRET", "").strip()
    if not s:
        sys.exit("The client secret is missing. Add it in GitHub → Settings → Secrets and variables → Actions "
                 "(TIKTOK_SANDBOX_SECRET for the test version, TIKTOK_CLIENT_SECRET for the live version).")
    return s


def mask(value: str) -> None:
    """Tell GitHub Actions never to show this value in the log."""
    if value and os.environ.get("GITHUB_ACTIONS"):
        print(f"::add-mask::{value}", flush=True)


# ---------- encrypted token store ----------

def _key() -> bytes:
    return hashlib.sha256(b"mooOom-tiktok-store:v1:" + secret().encode()).digest()


def store_path(mode: str) -> Path:
    return STORE / (f"token-{mode}.bin" if ACCOUNT == "money" else f"token-{mode}-{ACCOUNT}.bin")


def _aad(mode: str) -> bytes:
    return (mode if ACCOUNT == "money" else f"{mode}:{ACCOUNT}").encode()


def save_tokens(mode: str, tok: dict) -> None:
    STORE.mkdir(parents=True, exist_ok=True)
    nonce = os.urandom(12)
    data = AESGCM(_key()).encrypt(nonce, json.dumps(tok).encode(), _aad(mode))
    store_path(mode).write_bytes(nonce + data)


def load_tokens(mode: str) -> dict:
    p = store_path(mode)
    if not p.exists():
        sys.exit(f"No saved TikTok login for the '{ACCOUNT}' account ({mode}). Sign in to that TikTok account at "
                 "https://fen6514.github.io/thai-oil-price/connect.html and run the 'TikTok connect' workflow "
                 f"with account = {ACCOUNT}.")
    raw = p.read_bytes()
    try:
        tok = json.loads(AESGCM(_key()).decrypt(raw[:12], raw[12:], _aad(mode)))
    except Exception:
        sys.exit("Could not unlock the saved login (was the client secret changed?). Please connect again.")
    mask(tok.get("access_token", ""))
    mask(tok.get("refresh_token", ""))
    return tok


# ---------- HTTP helpers ----------

def http(method: str, url: str, body=None, headers=None, raw: bytes | None = None):
    headers = dict(headers or {})
    data = raw
    if body is not None:
        if headers.get("Content-Type", "").startswith("application/x-www-form-urlencoded"):
            data = urllib.parse.urlencode(body).encode()
        else:
            data = json.dumps(body).encode()
            headers.setdefault("Content-Type", "application/json; charset=UTF-8")
    req = urllib.request.Request(url, data=data, method=method, headers=headers)
    try:
        with urllib.request.urlopen(req, timeout=300) as r:
            text = r.read().decode("utf-8", "replace")
            status = r.status
    except urllib.error.HTTPError as e:
        text = e.read().decode("utf-8", "replace")
        status = e.code
    try:
        return status, json.loads(text) if text else {}
    except json.JSONDecodeError:
        return status, {"raw": text[:500]}


def token_request(mode: str, fields: dict) -> dict:
    body = {"client_key": CLIENT_KEYS[mode], "client_secret": secret(), **fields}
    status, res = http("POST", f"{API}/v2/oauth/token/", body,
                       {"Content-Type": "application/x-www-form-urlencoded", "Cache-Control": "no-cache"})
    if "access_token" not in res:
        sys.exit(f"TikTok refused the login (HTTP {status}): "
                 f"{res.get('error', '')} {res.get('error_description', '')}".strip())
    mask(res["access_token"])
    mask(res.get("refresh_token", ""))
    now = int(time.time())
    return {
        "access_token": res["access_token"],
        "refresh_token": res.get("refresh_token", ""),
        "access_expires": now + int(res.get("expires_in", 0)),
        "refresh_expires": now + int(res.get("refresh_expires_in", 0)),
        "scope": res.get("scope", ""),
        "open_id": res.get("open_id", ""),
    }


def api(token: str, path: str, body: dict | None = None) -> dict:
    status, res = http("POST", f"{API}{path}", body if body is not None else {},
                       {"Authorization": f"Bearer {token}"})
    err = res.get("error", {})
    if status != 200 or err.get("code") not in (None, "ok"):
        sys.exit(f"TikTok API error on {path} (HTTP {status}): {err.get('code')} – {err.get('message')}")
    return res.get("data", {})


# ---------- commands ----------

def connect(mode: str, code: str) -> None:
    code = urllib.parse.unquote(code.strip())
    mask(code)
    tok = token_request(mode, {"code": code, "grant_type": "authorization_code", "redirect_uri": REDIRECT_URI})
    save_tokens(mode, tok)
    days = (tok["refresh_expires"] - int(time.time())) // 86400
    print(f"✅ Connected the {ACCOUNT} account ({mode}). Allowed: {tok['scope']}. Login stays valid for about {days} days "
          "and renews itself every time the poster runs.")


def refresh(mode: str) -> dict:
    tok = load_tokens(mode)
    new = token_request(mode, {"grant_type": "refresh_token", "refresh_token": tok["refresh_token"]})
    if not new["refresh_token"]:
        new["refresh_token"] = tok["refresh_token"]
        new["refresh_expires"] = tok["refresh_expires"]
    save_tokens(mode, new)
    return new


def bkk_today():
    import datetime as dt
    return (dt.datetime.now(dt.timezone.utc) + dt.timedelta(hours=7)).date()


def last_slot():
    """The most recent posting day (Mon/Wed/Fri) up to today, Bangkok time.
    GitHub sometimes starts scheduled runs hours late, even after midnight."""
    import datetime as dt
    day = bkk_today()
    while day.weekday() not in (0, 2, 4):
        day -= dt.timedelta(days=1)
    return day


def sent_file(mode: str) -> Path:
    return STORE / f"sent-{mode}-{ACCOUNT}.txt"


def already_sent(mode: str) -> bool:
    """True if this account already got its draft for the latest posting day
    (e.g. it was sent by hand while GitHub's schedule was running late)."""
    p = sent_file(mode)
    last = p.read_text().strip() if p.exists() else ""
    if last and last >= last_slot().isoformat():
        print(f"⏭️  The {ACCOUNT} account already got its draft on {last} – not sending it twice.")
        return True
    return False


def mark_sent(mode: str) -> None:
    STORE.mkdir(parents=True, exist_ok=True)
    sent_file(mode).write_text(bkk_today().isoformat())


def todays_clip() -> str:
    """Posting days are Mon/Wed/Fri. Posts take turns: money fact, 3D town, money fact, 3D town...
    (counted from Monday 30 Nov 2026, so Mon 7 Dec 2026 is the first 3D town day)."""
    import datetime as dt
    today = bkk_today()
    slot = {0: 0, 2: 1, 4: 2}.get(today.weekday())
    if slot is None:
        return "money-fact"
    count = (today - dt.date(2026, 11, 30)).days // 7 * 3 + slot
    return "3d-town" if count % 2 else "money-fact"


def made_on(clip: str) -> str | None:
    """The date (YYYY-MM-DD, Bangkok) the latest clip of this kind was made, or None if unknown."""
    try:
        if clip == "money-fact":
            return json.loads(download("main", "finance-report/data/fact_history.json"))[-1]["date"]
        return json.loads(download(CLIPS[clip], "meta.json")).get("date")
    except Exception as e:
        print(f"(could not check when the {clip} clip was made: {type(e).__name__})", file=sys.stderr)
        return None


def ready() -> bool:
    """True if the clip whose turn it is today has been made today."""
    want = ACCOUNT if ACCOUNT in ONE_CLIP else todays_clip()
    made = made_on(want)
    ok = made == bkk_today().isoformat()
    print(f"📅 Today's turn: {want} (latest made: {made}) – " + ("ready" if ok else "not ready yet"))
    return ok


def resolve_clip(clip: str) -> str:
    if ACCOUNT in ONE_CLIP:   # these channels only post their own kind of clip
        if clip not in ("auto", ACCOUNT):
            sys.exit(f"The {ACCOUNT} account only posts {ACCOUNT} clips (asked for '{clip}').")
        made = made_on(ACCOUNT)
        if clip == "auto" and made != bkk_today().isoformat():
            sys.exit(f"Today's {ACCOUNT} clip isn't ready (latest is from {made}) – check its clip workflow run.")
        return ACCOUNT
    if clip in ONE_CLIP:
        sys.exit(f"{clip} clips go to the {clip} account – choose account = {clip}.")
    if clip != "auto":
        return clip
    clip = todays_clip()
    if clip == "3d-town":   # only use the 3D clip if today's one was made; otherwise post the money fact
        made = made_on("3d-town")
        if made != bkk_today().isoformat():
            print(f"⚠️  Today's 3D clip isn't ready (latest is from {made}) – sending the money-fact clip instead.")
            clip = "money-fact"
    print(f"📅 Today's turn: {clip}")
    return clip


def download(branch: str, name: str) -> bytes:
    """Get a file from the repo. raw.githubusercontent.com can show a copy that is some minutes old,
    so ask GitHub's API first (always current) when the workflow gives us its token."""
    token = os.environ.get("GH_TOKEN", "").strip()
    if token:
        repo = REPO_RAW.split(".com/", 1)[1]
        req = urllib.request.Request(f"https://api.github.com/repos/{repo}/contents/{name}?ref={branch}", headers={
            "Authorization": f"Bearer {token}", "Accept": "application/vnd.github.raw+json",
            "User-Agent": "clip-poster"})
        try:
            with urllib.request.urlopen(req, timeout=120) as r:
                return r.read()
        except urllib.error.URLError as e:
            print(f"(GitHub API: {e} – using the raw link)", file=sys.stderr)
    url = f"{REPO_RAW}/{branch}/{name}?nocache={int(time.time())}"
    with urllib.request.urlopen(url, timeout=120) as r:
        return r.read()


def tiktok_ready(video: bytes) -> bytes:
    """TikTok needs 23-60 frames per second; our cartoon clips are made at 20.
    If needed, re-save the clip at 30 fps (frames are repeated, it looks the same)."""
    import subprocess
    import tempfile
    with tempfile.TemporaryDirectory() as tmp:
        src, dst = Path(tmp, "in.mp4"), Path(tmp, "out.mp4")
        src.write_bytes(video)
        rate = subprocess.run(
            ["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=r_frame_rate",
             "-of", "default=nw=1:nk=1", str(src)], capture_output=True, text=True, check=True).stdout.strip()
        num, _, den = rate.partition("/")
        fps = float(num) / float(den or 1)
        if 23 <= fps <= 60:
            return video
        print(f"🎞️  Clip is {fps:g} fps – converting to 30 fps for TikTok")
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(src), "-vf", "fps=30", "-c:v", "libx264",
                        "-preset", "veryfast", "-crf", "20", "-pix_fmt", "yuv420p", "-c:a", "copy",
                        "-movflags", "+faststart", str(dst)], check=True)
        return dst.read_bytes()


def chunks(size: int) -> tuple[int, int]:
    return (size, 1) if size <= MAX_SINGLE else (CHUNK, size // CHUNK)


def upload(upload_url: str, video: bytes, chunk_size: int, count: int) -> None:
    mask(upload_url)
    size = len(video)
    for i in range(count):
        start = i * chunk_size
        end = size if i == count - 1 else start + chunk_size
        status, res = http("PUT", upload_url, raw=video[start:end], headers={
            "Content-Type": "video/mp4",
            "Content-Length": str(end - start),
            "Content-Range": f"bytes {start}-{end - 1}/{size}",
        })
        if status not in (200, 201, 206):
            sys.exit(f"Upload failed on part {i + 1}/{count} (HTTP {status}): {res}")
        print(f"⬆️  Uploaded part {i + 1}/{count}")


def line_caption(clip: str, caption: str) -> None:
    """Send the caption to Fen's LINE, ready to copy into the TikTok draft."""
    token = os.environ.get("FINANCE_LINE_TOKEN", "").strip()
    user = os.environ.get("LINE_USER_ID", "").strip()
    if not token or not user:
        print("(LINE secrets not available – caption not sent to LINE)")
        return
    msgs = [{"type": "text", "text": f"📥 ส่งคลิป {clip} ไปที่กล่องจดหมาย TikTok ของ{ACCOUNTS[ACCOUNT]} แล้ว\n"
                                     "เปิดแอป TikTok > สลับไปบัญชีนี้ > แจ้งเตือน (หรือ Inbox) > แตะคลิป\n"
                                     "วางแคปชันด้านล่าง เปิดป้าย \"AI-generated content\" แล้วกดโพสต์ได้เลย 👇"},
            {"type": "text", "text": caption[:4900]}]
    status, res = http("POST", "https://api.line.me/v2/bot/message/push", {"to": user, "messages": msgs},
                       {"Authorization": f"Bearer {token}"})
    print(f"💬 Caption sent to LINE (HTTP {status})" if status == 200 else f"LINE push failed (HTTP {status}): {res}")


def draft(mode: str, clip: str) -> None:
    """Send the clip to the creator's TikTok inbox as a draft; the creator posts it in the app."""
    branch = CLIPS[clip]
    video = tiktok_ready(download(branch, "latest.mp4"))
    caption = download(branch, "caption.txt").decode("utf-8").strip()
    size = len(video)
    print(f"🎬 Clip: {clip} ({size / 1e6:.1f} MB) from branch '{branch}'")

    token = refresh(mode)["access_token"]
    chunk_size, count = chunks(size)
    data = api(token, "/v2/post/publish/inbox/video/init/", {
        "source_info": {"source": "FILE_UPLOAD", "video_size": size,
                        "chunk_size": chunk_size, "total_chunk_count": count}})
    upload(data["upload_url"], video, chunk_size, count)

    for _ in range(60):
        time.sleep(10)
        st = api(token, "/v2/post/publish/status/fetch/", {"publish_id": data["publish_id"]})
        s = st.get("status")
        print(f"   status: {s}")
        if s in ("SEND_TO_USER_INBOX", "PUBLISH_COMPLETE"):
            print("✅ Draft is in your TikTok inbox – open the TikTok app to post it.")
            mark_sent(mode)
            line_caption(clip, caption)
            return
        if s == "FAILED":
            sys.exit(f"❌ TikTok could not take the draft: {st.get('fail_reason')}")
    sys.exit("TikTok is still processing after 10 minutes – check the TikTok app.")


def post(mode: str, clip: str, privacy: str) -> None:
    branch = CLIPS[clip]
    video = tiktok_ready(download(branch, "latest.mp4"))
    caption = download(branch, "caption.txt").decode("utf-8").strip()
    size = len(video)
    print(f"🎬 Clip: {clip} ({size / 1e6:.1f} MB) from branch '{branch}'")

    tok = refresh(mode)
    token = tok["access_token"]

    info = api(token, "/v2/post/publish/creator_info/query/")
    options = info.get("privacy_level_options", [])
    print(f"👤 Posting as the connected account. Allowed privacy: {', '.join(options)}; "
          f"max length {info.get('max_video_post_duration_sec')} s")
    if privacy not in options:
        sys.exit(f"Privacy '{privacy}' is not allowed for this account/app right now "
                 f"(allowed: {', '.join(options)}). Unapproved apps can only post SELF_ONLY.")

    chunk_size, count = chunks(size)
    body = {
        "post_info": {
            "title": caption[:2200],
            "privacy_level": privacy,
            "disable_comment": bool(info.get("comment_disabled", False)),
            "disable_duet": bool(info.get("duet_disabled", False)),
            "disable_stitch": bool(info.get("stitch_disabled", False)),
            "video_cover_timestamp_ms": 1500,
            "is_aigc": True,
        },
        "source_info": {"source": "FILE_UPLOAD", "video_size": size,
                        "chunk_size": chunk_size, "total_chunk_count": count},
    }
    data = api(token, "/v2/post/publish/video/init/", body)
    publish_id = data["publish_id"]
    upload(data["upload_url"], video, chunk_size, count)

    for _ in range(60):
        time.sleep(10)
        st = api(token, "/v2/post/publish/status/fetch/", {"publish_id": publish_id})
        s = st.get("status")
        print(f"   status: {s}")
        if s == "PUBLISH_COMPLETE":
            print(f"✅ Posted to TikTok ({privacy}).")
            mark_sent(mode)
            return
        if s == "FAILED":
            sys.exit(f"❌ TikTok could not publish the video: {st.get('fail_reason')}")
    sys.exit("TikTok is still processing after 10 minutes – check the TikTok app.")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("command", choices=["connect", "post", "draft", "which"])
    ap.add_argument("--mode", choices=list(CLIENT_KEYS), default="sandbox")
    ap.add_argument("--account", choices=list(ACCOUNTS), default="money")
    ap.add_argument("--skip-if-sent", action="store_true",
                    help="scheduled runs: do nothing if this account already got today's draft")
    ap.add_argument("--only-if-ready", action="store_true",
                    help="runs started by a finished clip: do nothing until today's clip has been made")
    ap.add_argument("--check", action="store_true", help="only show what would happen, send nothing")
    ap.add_argument("--code", default=os.environ.get("TIKTOK_CODE", ""))
    ap.add_argument("--clip", choices=list(CLIPS) + ["auto"], default="money-fact")
    ap.add_argument("--privacy", default="SELF_ONLY",
                    choices=["SELF_ONLY", "MUTUAL_FOLLOW_FRIENDS", "FOLLOWER_OF_CREATOR", "PUBLIC_TO_EVERYONE"])
    a = ap.parse_args()
    global ACCOUNT
    ACCOUNT = a.account
    if a.command == "which":   # used by the 3D workflow: is today a 3D town day?
        turn = todays_clip()
        if turn == "3d-town" and made_on(turn) == bkk_today().isoformat():
            turn = "3d-town (already made today)"
        print(turn)
        return
    if a.command in ("post", "draft"):
        if a.check:
            print(f"Already sent for {last_slot()}: {already_sent(a.mode)}. Today's clip ready: {ready()}. "
                  "Check only – nothing was sent.")
            return
        if a.skip_if_sent and already_sent(a.mode):
            return
        if a.only_if_ready and not ready():
            print("⏳ Nothing sent now – it is sent when that clip is finished (or by the evening backup).")
            return
        a.clip = resolve_clip(a.clip)
    if a.command == "connect":
        if not a.code:
            sys.exit("Paste the one-time code from the TikTok connect page.")
        connect(a.mode, a.code)
    elif a.command == "draft":
        draft(a.mode, a.clip)
    else:
        post(a.mode, a.clip, a.privacy)


if __name__ == "__main__":
    main()

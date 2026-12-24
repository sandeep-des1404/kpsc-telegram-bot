"""Publish a video to Instagram Reels + YouTube (Shorts or long-form).

    py -m src.broadcast "<path>.mp4" "<caption>"               # auto-route by aspect
    py -m src.broadcast "<path>.mp4" "<caption>" --at "18:30"  # queue for later (IST)
    py -m src.broadcast "<path>.mp4" "<caption>" --yt          # YouTube only
    py -m src.broadcast "<path>.mp4" "<caption>" --ig          # Instagram only
    py -m src.broadcast "<path>.mp4" "<caption>" --long        # force YT long-form
    py -m src.broadcast --check                                # verify credentials
    py -m src.broadcast --queue                                # due jobs + tg shares

Pipeline: file -> Cloudinary (public URL) -> IG Graph API REELS container
-> media_publish -> YouTube Data API videos.insert. Queued jobs and results
live in state/broadcast.json; the Actions `auto` beat calls process_queue()
so scheduled posts and Telegram link shares land with the laptop off.
"""
import argparse
import datetime
import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
import uuid

import requests

from . import config, poster, state

IGRAPH = "https://graph.facebook.com/v21.0"
IST = datetime.timezone(datetime.timedelta(hours=5, minutes=30))
YT_CATEGORY = "27"  # Education
YT_UPLOAD = "https://www.googleapis.com/upload/youtube/v3/videos"
MAX_ATTEMPTS = 3


def _raise(r):
    try:
        r.raise_for_status()
    except requests.HTTPError:
        raise RuntimeError(
            f"{r.request.method} {r.url.split('?')[0]} -> {r.status_code}: {r.text[:300]}")


def _need(*names):
    missing = [n for n in names if not getattr(config, n)]
    if missing:
        raise RuntimeError("missing env: " + ", ".join(missing))


# ---------------------------------------------------------------- Cloudinary

def cloudinary_upload(path):
    """Signed video upload. Returns (secure_url, width, height, duration)."""
    _need("CLOUDINARY_CLOUD_NAME", "CLOUDINARY_API_KEY", "CLOUDINARY_API_SECRET")
    ts = int(time.time())
    sig = hashlib.sha1(
        f"timestamp={ts}{config.CLOUDINARY_API_SECRET}".encode()).hexdigest()
    with open(path, "rb") as f:
        r = requests.post(
            f"https://api.cloudinary.com/v1_1/{config.CLOUDINARY_CLOUD_NAME}"
            "/video/upload",
            data={"api_key": config.CLOUDINARY_API_KEY, "timestamp": ts,
                  "signature": sig},
            files={"file": f}, timeout=900)
    _raise(r)
    d = r.json()
    return d["secure_url"], d.get("width", 0), d.get("height", 0), d.get("duration", 0)


# ---------------------------------------------------------------- Instagram

def ig_publish(video_url, caption):
    _need("IG_ACCESS_TOKEN", "IG_BUSINESS_ACCOUNT_ID")
    uid = config.IG_BUSINESS_ACCOUNT_ID
    auth = {"access_token": config.IG_ACCESS_TOKEN}
    r = requests.post(f"{IGRAPH}/{uid}/media", data={
        "media_type": "REELS", "video_url": video_url,
        "caption": caption, **auth}, timeout=60)
    _raise(r)
    cid = r.json()["id"]

    for _ in range(40):  # ~10 min of processing headroom
        time.sleep(15)
        s = requests.get(f"{IGRAPH}/{cid}", params={
            "fields": "status_code", **auth}, timeout=30)
        _raise(s)
        code = s.json().get("status_code")
        if code == "FINISHED":
            break
        if code in ("ERROR", "EXPIRED"):
            raise RuntimeError(f"IG container {cid} status={code}")
    else:
        raise TimeoutError(f"IG container {cid} not FINISHED after ~10 min")

    p = requests.post(f"{IGRAPH}/{uid}/media_publish",
                      data={"creation_id": cid, **auth}, timeout=60)
    _raise(p)
    mid = p.json()["id"]
    pl = requests.get(f"{IGRAPH}/{mid}", params={
        "fields": "permalink", **auth}, timeout=30)
    _raise(pl)
    return pl.json().get("permalink") or f"https://www.instagram.com/reel/{mid}/"


def _env_set(key, value):
    env = os.path.join(os.path.dirname(__file__), "..", ".env")
    lines = open(env, encoding="utf-8").read().splitlines()
    for i, line in enumerate(lines):
        if line.startswith(key + "="):
            lines[i] = f"{key}={value}"
            break
    else:
        lines.append(f"{key}={value}")
    with open(env, "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")


# ------------------------------------------------------------------ YouTube

def _yt_token():
    _need("YT_CLIENT_ID", "YT_CLIENT_SECRET", "YT_REFRESH_TOKEN")
    r = requests.post("https://oauth2.googleapis.com/token", data={
        "client_id": config.YT_CLIENT_ID, "client_secret": config.YT_CLIENT_SECRET,
        "refresh_token": config.YT_REFRESH_TOKEN,
        "grant_type": "refresh_token"}, timeout=30)
    _raise(r)
    return r.json()["access_token"]


def _open_bytes(src):
    """Local path or URL -> (file object, size, cleanup)."""
    if os.path.exists(src):
        f = open(src, "rb")
        return f, os.path.getsize(src), f.close
    r = requests.get(src, stream=True, timeout=900)
    r.raise_for_status()
    tmp = tempfile.NamedTemporaryFile(delete=False, suffix=".mp4")
    shutil.copyfileobj(r.raw, tmp)
    tmp.close()
    f = open(tmp.name, "rb")

    def cleanup():
        f.close()
        os.unlink(tmp.name)
    return f, os.path.getsize(tmp.name), cleanup


def yt_publish(src, caption, long_form=False, title_hint=""):
    token = _yt_token()
    title = (caption.splitlines()[0].strip() if caption.strip() else "") \
        or title_hint or "Sandesha Academy"
    title = title[:95]
    desc = caption
    if not long_form:
        title += " #Shorts"
        desc = f"{caption}\n\n#Shorts"
    meta = {"snippet": {"title": title[:100], "description": desc[:5000],
                        "categoryId": YT_CATEGORY},
            "status": {"privacyStatus": "public",
                       "selfDeclaredMadeForKids": False}}

    f, size, cleanup = _open_bytes(src)
    try:
        r = requests.post(YT_UPLOAD,
                          params={"uploadType": "resumable",
                                  "part": "snippet,status"},
                          headers={
                              "Authorization": f"Bearer {token}",
                              "Content-Type": "application/json; charset=UTF-8",
                              "X-Upload-Content-Type": "video/mp4",
                              "X-Upload-Content-Length": str(size)},
                          data=json.dumps(meta), timeout=60)
        _raise(r)
        u = requests.put(r.headers["Location"], data=f,
                         headers={"Content-Type": "video/mp4",
                                  "Content-Length": str(size)}, timeout=1800)
        _raise(u)
    finally:
        cleanup()
    return f"https://youtu.be/{u.json()['id']}"


# -------------------------------------------------------------------- queue

def publish(src, caption, targets, video_url=None, long_form=False):
    """Publish to each target independently; partial success still returns URLs."""
    urls, errs = {}, []
    if "ig" in targets:
        try:
            urls["ig_url"] = ig_publish(video_url or src, caption)
            print(f"[ig] {urls['ig_url']}")
        except Exception as e:
            errs.append(f"IG failed: {e}")
    if "yt" in targets:
        try:
            urls["yt_url"] = yt_publish(
                src, caption, long_form,
                title_hint=os.path.splitext(os.path.basename(src))[0]
                if os.path.exists(src) else "")
            print(f"[yt] {urls['yt_url']}")
        except Exception as e:
            errs.append(f"YT failed: {e}")
    for e in errs:
        print(f"[broadcast] {e}")
    if errs and not urls:
        raise RuntimeError("; ".join(errs))
    return urls


def process_queue():
    """Actions-beat entry: publish due jobs, then share links to Telegram once."""
    data = state.load_broadcast()
    jobs = data.get("jobs", [])
    if not jobs:
        return
    changed = False
    now = datetime.datetime.now(IST)
    for job in jobs:
        if job.get("status") == "queued":
            at = datetime.datetime.fromisoformat(job["at"])
            if at > now:
                continue
            job["attempts"] = job.get("attempts", 0) + 1
            print(f"[broadcast] publishing due job {job['id']} "
                  f"(attempt {job['attempts']})")
            try:
                urls = publish(job["video_url"], job.get("caption", ""),
                               job.get("targets", ["ig", "yt"]),
                               video_url=job["video_url"],
                               long_form=job.get("long", False))
                job.update(urls)
                job["targets"] = [t for t in job.get("targets", ["ig", "yt"])
                                  if job.get(f"{t}_url")]
                job["status"] = "published"
                job.pop("error", None)
            except Exception as e:
                job["error"] = str(e)[:300]
                if job["attempts"] >= MAX_ATTEMPTS:
                    job["status"] = "failed"
                print(f"[broadcast] job {job['id']} failed: {e}")
            changed = True
        if job.get("status") == "published" and not job.get("tg_shared") \
                and all(job.get(f"{t}_url")
                        for t in job.get("targets", ["ig", "yt"])):
            if poster.send_message(_tg_text(job)):
                job["tg_shared"] = True
            changed = True
    if changed:
        state.save_broadcast(data)


def _tg_text(job):
    lines = ["🎬 ಹೊಸ Reel ಹೊರಟಿದೆ!", ""]
    if job.get("ig_url"):
        lines.append(f"📸 Instagram: {job['ig_url']}")
    if job.get("yt_url"):
        lines.append(f"▶️ YouTube: {job['yt_url']}")
    return "\n".join(lines)


# --------------------------------------------------------------------- misc

def _targets(width, height, args):
    """-> (platform list, long_form). Orientation routes unless flags override."""
    landscape = bool(width and height and width >= height)
    if args.ig:
        return ["ig"], False
    if args.yt or args.long or landscape:
        return ["yt"], bool(args.long or landscape)
    return ["ig", "yt"], False


def _parse_at(s):
    """'HH:MM' -> next occurrence in IST; 'YYYY-MM-DD HH:MM' also accepted."""
    now = datetime.datetime.now(IST)
    try:
        return datetime.datetime.strptime(s, "%Y-%m-%d %H:%M").replace(tzinfo=IST)
    except ValueError:
        pass
    h, m = s.split(":")
    at = now.replace(hour=int(h), minute=int(m), second=0, microsecond=0)
    if at <= now:
        at += datetime.timedelta(days=1)
    return at


def _push_state(msg):
    """Commit + push broadcast.json so the Actions beat sees queue changes."""
    repo = os.path.join(os.path.dirname(__file__), "..")

    def git(*a):
        return subprocess.run(["git", *a], cwd=repo,
                              capture_output=True, text=True)
    git("pull", "--rebase", "--autostash")
    git("add", "state/broadcast.json")
    if git("diff", "--cached", "--quiet").returncode == 0:
        return
    git("commit", "-m", msg)
    git("pull", "--rebase", "--autostash")
    r = git("push")
    if r.returncode != 0:
        print(f"[broadcast] git push failed: {r.stderr.strip()} "
              "(job is saved locally; push state/broadcast.json manually)")


def _new_job(video_path, caption, video_url, w, h, targets, long_form, at=None):
    return {
        "id": uuid.uuid4().hex[:8],
        "src_file": os.path.basename(video_path),
        "caption": caption,
        "video_url": video_url,
        "width": w, "height": h,
        "targets": targets, "long": long_form,
        "at": at.isoformat() if at else None,
        "status": "queued" if at else "published",
        "attempts": 0, "tg_shared": False,
    }


def _check():
    keys = ["CLOUDINARY_CLOUD_NAME", "CLOUDINARY_API_KEY", "CLOUDINARY_API_SECRET",
            "IG_ACCESS_TOKEN", "IG_BUSINESS_ACCOUNT_ID",
            "YT_CLIENT_ID", "YT_CLIENT_SECRET", "YT_REFRESH_TOKEN",
            "TELEGRAM_KPSC_BOT_TOKEN"]
    for k in keys:
        print(f"{k:26} {'set' if os.environ.get(k) else 'MISSING'}")

    if all(getattr(config, k) for k in keys[:3]):
        r = requests.get(
            f"https://api.cloudinary.com/v1_1/{config.CLOUDINARY_CLOUD_NAME}/usage",
            auth=(config.CLOUDINARY_API_KEY, config.CLOUDINARY_API_SECRET), timeout=30)
        print(f"cloudinary ping        {r.status_code}")
    if config.IG_ACCESS_TOKEN and config.IG_BUSINESS_ACCOUNT_ID:
        r = requests.get(f"{IGRAPH}/{config.IG_BUSINESS_ACCOUNT_ID}", params={
            "fields": "username", "access_token": config.IG_ACCESS_TOKEN}, timeout=30)
        print(f"instagram ping         {r.status_code} {r.text[:120]}")
    if config.YT_CLIENT_ID and config.YT_CLIENT_SECRET and config.YT_REFRESH_TOKEN:
        try:
            tok = _yt_token()
            r = requests.get("https://www.googleapis.com/youtube/v3/channels",
                             params={"part": "snippet", "mine": "true"},
                             headers={"Authorization": f"Bearer {tok}"}, timeout=30)
            title = (r.json().get("items") or [{}])[0].get(
                "snippet", {}).get("title", "?")
            print(f"youtube ping           {r.status_code} channel={title!r}")
        except Exception as e:
            print(f"youtube ping           FAIL {e}")


def main(argv=None):
    ap = argparse.ArgumentParser(prog="src.broadcast")
    ap.add_argument("video", nargs="?", help="path to the .mp4")
    ap.add_argument("caption", nargs="?", default="")
    ap.add_argument("--at", help='schedule, IST: "HH:MM" or "YYYY-MM-DD HH:MM"')
    ap.add_argument("--yt", action="store_true", help="YouTube only")
    ap.add_argument("--ig", action="store_true", help="Instagram only")
    ap.add_argument("--long", action="store_true",
                    help="force YouTube long-form (no #Shorts, skips IG)")
    ap.add_argument("--check", action="store_true", help="verify credentials")
    ap.add_argument("--queue", action="store_true",
                    help="publish due queued jobs + Telegram shares")
    args = ap.parse_args(argv)

    if args.check:
        _check()
        return
    if args.queue:
        process_queue()
        return
    if not args.video:
        ap.error("video path required")
    if not os.path.exists(args.video):
        sys.exit(f"file not found: {args.video}")

    print(f"[cloudinary] uploading {os.path.basename(args.video)} ...")
    video_url, w, h, dur = cloudinary_upload(args.video)
    print(f"[cloudinary] {video_url} ({w}x{h}, {dur:.0f}s)")
    targets, long_form = _targets(w, h, args)
    if "ig" not in targets and not args.yt and not args.long:
        print("[broadcast] landscape video -> YouTube long-form, skipping IG")

    if args.at:
        at = _parse_at(args.at)
        data = state.load_broadcast()
        data.setdefault("jobs", []).append(
            _new_job(args.video, args.caption, video_url, w, h,
                     targets, long_form, at))
        state.save_broadcast(data)
        _push_state("broadcast: queue job")
        print(f"[broadcast] queued for {at:%Y-%m-%d %H:%M} IST; the Actions "
              "beat publishes within ~30 min of that time")
        return

    urls = publish(args.video, args.caption, targets,
                   video_url=video_url, long_form=long_form)
    data = state.load_broadcast()
    job = _new_job(args.video, args.caption, video_url, w, h,
                   targets, long_form)
    job.update(urls)
    job["targets"] = [t for t in targets if job.get(f"{t}_url")]
    data.setdefault("jobs", []).append(job)
    state.save_broadcast(data)
    _push_state("broadcast: published job")
    print("[broadcast] links recorded; the next Actions beat posts them to Telegram")


if __name__ == "__main__":
    main()

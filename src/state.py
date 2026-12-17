"""Persistent state committed back to the repo by the workflow."""
import datetime
import json
import os

from . import config


def _load(path, default):
    try:
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return default


def _save(path, data):
    os.makedirs(config.STATE_DIR, exist_ok=True)
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=1)
    os.replace(tmp, path)


def load_seen():
    return set(_load(config.SEEN_PATH, {"urls": []}).get("urls", []))


def mark_seen(url):
    seen = _load(config.SEEN_PATH, {"urls": []})
    urls = seen.get("urls", [])
    urls.append(url)
    _save(config.SEEN_PATH, {"urls": urls[-3000:]})


def load_index():
    return _load(config.INDEX_PATH, {"posts": []})


def add_post(msg_id, kind, title_en, title_kn, tags, data=None, source_url=None):
    idx = load_index()
    link = f"https://t.me/{config.CHANNEL_USERNAME}/{msg_id}" if config.CHANNEL_USERNAME else ""
    entry = {
        "id": msg_id, "ts": datetime.datetime.now(datetime.timezone.utc).isoformat(),
        "type": kind, "title_en": title_en, "title_kn": title_kn,
        "tags": tags, "link": link,
    }
    if data:
        entry["data"] = data
    if source_url:
        entry["source_url"] = source_url
    idx["posts"].append(entry)
    _save(config.INDEX_PATH, {"posts": idx["posts"][-1500:]})


def _slots_path():
    return os.path.join(config.STATE_DIR, "slots.json")


def slot_done(key):
    return key in _load(_slots_path(), {"done": []}).get("done", [])


def mark_slot(key):
    done = _load(_slots_path(), {"done": []}).get("done", [])
    done.append(key)
    _save(_slots_path(), {"done": done[-100:]})


def posts_on(date):
    """Posts published on a given local (IST) date, sorted by time."""
    idx = load_index()
    out = []
    for p in idx["posts"]:
        ts = datetime.datetime.fromisoformat(p["ts"])
        ist = ts.astimezone(datetime.timezone(datetime.timedelta(hours=5, minutes=30)))
        if ist.date() == date:
            out.append(p)
    return sorted(out, key=lambda p: p["ts"])


def related_posts(tags, n=6, exclude_id=None):
    idx = load_index()
    posts = [p for p in idx["posts"] if p.get("link") and p.get("id") != exclude_id]
    def score(p):
        return len(set(tags) & set(p.get("tags", [])))
    scored = sorted(posts, key=lambda p: (score(p), p["ts"]), reverse=True)
    related = [p for p in scored if score(p) > 0][:n]
    if len(related) < n:  # pad with most recent
        recent = [p for p in posts if p not in related][-n:]
        related += [p for p in recent if p not in related][: n - len(related)]
    return related[:n]


def load_broadcast():
    return _load(config.BROADCAST_PATH, {"jobs": []})


def save_broadcast(data):
    _save(config.BROADCAST_PATH, data)


def load_qids():
    return set(_load(config.QIDS_PATH, {"qids": []}).get("qids", []))


def mark_qid(qid):
    q = _load(config.QIDS_PATH, {"qids": []})
    qids = q.get("qids", [])
    qids.append(qid)
    _save(config.QIDS_PATH, {"qids": qids[-3000:]})

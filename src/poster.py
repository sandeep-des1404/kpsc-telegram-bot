"""Telegram Bot API posting + STUDY MONK style post assembly."""
import json

import requests

from . import config

API = f"https://api.telegram.org/bot{config.BOT_TOKEN}"
MSG_LIMIT = 4000  # telegram hard limit is 4096
JOIN_FOOTER = f"📌Join - https://t.me/{config.CHANNEL_USERNAME}"


def _tg(method, **kwargs):
    files = kwargs.pop("files", None)
    r = requests.post(f"{API}/{method}", data=kwargs, files=files, timeout=60)
    data = r.json()
    if not data.get("ok"):
        print(f"[tg] {method} failed: {data}")
        return None
    return data["result"]


def send_message(text):
    text = text.rstrip()
    if text and not text.endswith(JOIN_FOOTER):
        text = f"{text}\n\n{JOIN_FOOTER}"
    if config.DRY_RUN:
        print("=" * 60 + "\n" + text + "\n" + "=" * 60)
        return {"message_id": 0}
    parts = [text[i:i + MSG_LIMIT] for i in range(0, len(text), MSG_LIMIT)] or [""]
    last = None
    for part in parts:
        last = _tg("sendMessage", chat_id=config.CHANNEL_ID, text=part,
                   disable_web_page_preview="true")
    return last


def send_photo(path, caption=""):
    if config.DRY_RUN:
        print(f"[photo] {path} caption={caption!r}")
        return {"message_id": 0}
    with open(path, "rb") as f:
        return _tg("sendPhoto", chat_id=config.CHANNEL_ID, caption=caption[:1024],
                   files={"photo": f})


def send_quiz(quiz):
    if config.DRY_RUN:
        print("[quiz]", quiz["question"], quiz["options"], "->", quiz["correct"])
        return {"message_id": 0}
    return _tg("sendPoll", chat_id=config.CHANNEL_ID,
               question=quiz["question"][:300],
               options=json.dumps(quiz["options"][:4]),
               type="quiz", correct_option_id=quiz["correct"],
               explanation=quiz.get("explanation", "")[:200],
               is_anonymous="true")


def assemble_deepdive(post, source_url):
    """Build the exact STUDY MONK message body."""
    lines = [post["headline_en"], "", post["section"], ""]
    for b in post["bullets"]:
        lines.append(f"✅ {b}")
        lines.append("")
    mv = post.get("monk_view") or []
    if mv:
        lines.append("Static GK 🤓")
        lines.append("")
        for b in mv:
            lines.append(f"✅ {b}")
            lines.append("")
    lines.append("🕵️ ಸುದ್ದಿಯ ಮೂಲ:-")
    lines.append(source_url)
    return "\n".join(lines)


def assemble_editorial(post, source_url):
    lines = [post["headline_en"], "", post["section"], ""]
    for b in post["bullets"]:
        lines += [f"✅ {b}", ""]
    lines += ["ಉಪನ್ಯಾಸಕ್ಕೆ ಉಪಯುಕ್ತ ಅಂಶಗಳು 📝", ""]
    for b in post.get("essay_points", []):
        lines += [f"✅ {b}", ""]
    lines += ["🕵️ ಮೂಲ:-", source_url]
    return "\n".join(lines)


def assemble_crosslink(channel_name, related):
    lines = [channel_name, "ನಿಮಗೆ ಗೊತ್ತಿದ್ದರೆ!!!", ""]
    for p in related:
        title = p.get("title_kn") or p.get("title_en") or "ಈ ಸುದ್ದಿ"
        lines.append(f"📍 {title}:- {p['link']}")
        lines.append("")
    return "\n".join(lines)

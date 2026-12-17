"""Question-bank PYQ fetcher — pulls admin-signed-off (live) questions from
the Sandesha Academy API and maps them into the quiz dict shape send_quiz()
expects. Falls back to None on any failure so callers can use Gemini."""
import os
import random

import requests

from . import config, state

# Telegram quiz-poll hard limits
QUESTION_LIMIT = 290
OPTION_LIMIT = 90
EXPLANATION_LIMIT = 190

IMG_RE = "img:"


def _option_texts(q):
    opts = []
    for o in q.get("options") or []:
        t = (o.get("text") if isinstance(o, dict) else o) or ""
        if t.strip().startswith(IMG_RE):
            return None  # option-level images can't render in a poll
        opts.append(t.strip())
    return opts


def _correct_idx(q, opts):
    for i, o in enumerate(q.get("options") or []):
        if isinstance(o, dict) and o.get("isCorrect"):
            return i
    letter = (q.get("correctOption") or "").strip().upper()
    return "ABCD".index(letter) if letter in "ABCD" else -1


def _short_explanation(text):
    """Fit the bank solution into Telegram's 200-char explanation limit."""
    text = " ".join((text or "").split())
    if len(text) <= EXPLANATION_LIMIT:
        return text
    cut = text[:EXPLANATION_LIMIT]
    # prefer ending at a sentence/phrase boundary
    for sep in (". ", "! ", "? ", "; ", ", ", " "):
        idx = cut.rfind(sep)
        if idx > EXPLANATION_LIMIT // 2:
            return cut[:idx + len(sep)].rstrip() + ("…" if sep == " " else "")
    return cut.rstrip() + "…"


def _to_quiz(q):
    opts = _option_texts(q)
    if not opts or len(opts) < 4:
        return None
    opts = opts[:4]
    if any(len(o) > OPTION_LIMIT for o in opts):
        return None  # option over Telegram's 100-char limit — skip, don't truncate
    correct = _correct_idx(q, opts)
    if not (0 <= correct < len(opts)):
        return None
    exam = q.get("examName") or "KPSC"
    year = q.get("year") or ""
    subject = q.get("subject") or ""
    header = f"[{exam} {year}]".replace("  ", " ").strip()
    question = f"{header}\n{q['question'].strip()}"
    if len(question) > QUESTION_LIMIT:
        return None  # too long for a poll — skip entirely, never truncate mid-question
    return {
        "question": question,
        "options": opts,
        "correct": correct,
        "explanation": _short_explanation(q.get("explanation")),
        "title_kn": f"PYQ · {exam} {year} · {subject}".replace("  ", " ").strip(),
        "tags": ["pyq", exam, subject],
        "_qid": str(q.get("_id")),
        "_image": (q.get("image") or "").split(";")[0].strip() or None,
        "_exam": f"{exam} {year}".strip(),
    }


def fetch_pyq(exams=None, subject=None):
    """Return one unused live question as a quiz dict, or None."""
    if not config.QB_API_URL:
        return None
    used = state.load_qids()
    exam_list = exams if exams is not None else config.QB_EXAMS
    random.shuffle(exam_list)
    for ex in exam_list or [None]:
        params = {"count": 15}
        if ex:
            params["exam"] = ex
        if subject:
            params["subject"] = subject
        try:
            r = requests.get(f"{config.QB_API_URL}/api/question-bank/random",
                             params=params, timeout=30)
            cands = []
            for q in r.json().get("data", []):
                qid = str(q.get("_id"))
                if qid in used:
                    continue
                qz = _to_quiz(q)
                if qz:
                    cands.append(qz)
                else:
                    # unpostable (too long, option images, bad answer) —
                    # mark used so we never re-sample it
                    state.mark_qid(qid)
                    used.add(qid)
            if cands:
                return random.choice(cands)
        except Exception as e:
            print(f"[qb] {ex or 'all'} failed: {str(e)[:100]}")
    return None


def download_image(url):
    """Download a question image (Cloudinary URL) for send_photo. None on fail."""
    try:
        r = requests.get(url, timeout=30)
        r.raise_for_status()
        os.makedirs(config.TMP_DIR, exist_ok=True)
        ext = os.path.splitext(url.split("?")[0])[1] or ".png"
        p = os.path.join(config.TMP_DIR, "qb-image" + ext)
        with open(p, "wb") as f:
            f.write(r.content)
        return p
    except Exception as e:
        print(f"[qb] image download failed: {str(e)[:100]}")
        return None

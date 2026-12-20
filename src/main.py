"""Orchestrator. Modes: deepdive | quiz | editorial | day | crosslink | quote | auto."""
import datetime
import os
import sys

from . import broadcast, config, generator, mailer, poster, qb, quotes, \
    screenshot, sources, state


def _story_pipeline(article, gen_fn, assemble_fn, kind):
    print(f"[post] {kind}: {article.get('title', '')[:80]}")
    post = gen_fn(article)
    body = assemble_fn(post, article["url"])
    shot = screenshot.snap_article(article["url"],
                                   post.get("headline_en") or article["title"],
                                   image_url=article.get("image"))
    if shot:
        poster.send_photo(shot)
    res = poster.send_message(body)
    if res:
        state.add_post(res["message_id"], kind,
                       post.get("headline_en", article["title"]),
                       post.get("title_kn", article["title"]),
                       post.get("tags") or article.get("tags", []),
                       data=post, source_url=article["url"])
        state.mark_seen(article["url"])
    return post


def do_deepdive():
    seen = state.load_seen()
    cands = sources.fetch_candidates(seen)
    print(f"[deepdive] {len(cands)} fresh candidates")
    if not cands:
        return
    article = generator.pick_best_story(cands)
    if not article:
        print("[deepdive] no syllabus-relevant story - skipping")
        return
    article["text"] = sources.extract_article_text(article["url"])
    _story_pipeline(article, generator.generate_deepdive,
                    poster.assemble_deepdive, "deepdive")


def do_editorial():
    seen = state.load_seen()
    feeds_backup = sources.FEEDS
    sources.FEEDS = [f for f in feeds_backup if "Opinion" in f[0]]
    cands = sources.fetch_candidates(seen, max_age_hours=60)
    sources.FEEDS = feeds_backup
    if not cands:
        print("[editorial] no fresh editorials")
        return
    article = generator.pick_best_story(cands)
    if not article:
        print("[editorial] no syllabus-relevant editorial - skipping")
        return
    article["text"] = sources.extract_article_text(article["url"])
    _story_pipeline(article, generator.generate_editorial,
                    poster.assemble_editorial, "editorial")


def do_quiz():
    # prefer a real signed-off PYQ from the question bank; fall back to
    # Gemini-invented questions when the bank is unreachable/exhausted
    quiz = qb.fetch_pyq()
    if quiz:
        image, qid, exam = (quiz.pop(k, None) for k in ("_image", "_qid", "_exam"))
        if image:
            shot = qb.download_image(image)
            if shot:
                poster.send_photo(shot, caption=f"📝 {exam} — PYQ")
        res = poster.send_quiz(quiz)
        if res:
            if qid:
                state.mark_qid(qid)
            state.add_post(res["message_id"], "quiz", quiz["question"][:80],
                           quiz.get("title_kn", "ರಸಪ್ರಶ್ನೆ"), quiz.get("tags", []),
                           data=quiz)
        return
    recent = state.load_index()["posts"][-3:]
    hint = [t for p in recent for t in p.get("tags", [])][:3] or None
    quiz = generator.generate_quiz(hint)
    res = poster.send_quiz(quiz)
    if res:
        state.add_post(res["message_id"], "quiz", quiz["question"][:80],
                       quiz.get("title_kn", "ರಸಪ್ರಶ್ನೆ"), quiz.get("tags", []),
                       data=quiz)


def do_day():
    obs = sources.today_observance()
    if not obs:
        print("[day] no observance today")
        return
    post = generator.generate_day_post(*obs)
    body = poster.assemble_deepdive(
        {"headline_en": post["headline_en"], "section": post["section"],
         "bullets": post["bullets"], "monk_view": []},
        "https://www.un.org/en/observances")
    res = poster.send_message(body)
    if res:
        state.add_post(res["message_id"], "day", post["headline_en"],
                       post.get("title_kn", obs[0]), post.get("tags", ["days"]),
                       data=post)


def do_crosslink():
    posts = state.load_index()["posts"]
    latest = next((p for p in reversed(posts) if p.get("link")), None)
    if not latest:
        print("[crosslink] nothing to link yet")
        return
    related = state.related_posts(latest.get("tags", []), exclude_id=latest["id"])
    if related:
        poster.send_message(poster.assemble_crosslink(config.CHANNEL_NAME, related))


def do_quote():
    path, quote, author, idx, photo_url = quotes.build_daily_card()
    caption = f"🌅 ಶುಭೋದಯ! ✨\n\n{poster.JOIN_FOOTER}"
    res = poster.send_photo(path, caption=caption)
    if res:
        quotes.mark_quote_used(idx, photo_url)


PROMO_IMAGE = os.path.join(os.path.dirname(__file__), "..", "assets",
                           "promo-darpana-2026.jpg")
PROMO_CAPTION = """🟨🟥 ಕರ್ನಾಟಕ ದರ್ಪಣ – 2026

ಕರ್ನಾಟಕದ ಸ್ಪರ್ಧಾತ್ಮಕ ಪರೀಕ್ಷಾರ್ಥಿಗಳಿಗಾಗಿ ವಾರ್ಷಿಕ ಪ್ರಚಲಿತ ವಿದ್ಯಮಾನಗಳ ಸಮಗ್ರ ಸಂಕಲನ.

🎯KAS,FDA,SDA,PSI,PC,GROUP-C

🌐Book ಲಿಂಕ್ - https://www.sandeshaacademy.com/course/2026

📖 ಜನವರಿ – ನವೆಂಬರ್ 2026

💰ಬೆಲೆ - Rs. 49/- ಮಾತ್ರ

📲 ಹೆಚ್ಚಿನ ಮಾಹಿತಿಗಾಗಿ:
ವಾಟ್ಸಾಪ್ -099026 32310

📌Join - https://t.me/spardha_sandesha"""


def do_promo():
    """Daily product promo: poster image + caption."""
    if not os.path.exists(PROMO_IMAGE):
        print(f"[promo] missing {PROMO_IMAGE}")
        return
    res = poster.send_photo(PROMO_IMAGE, caption=PROMO_CAPTION)
    if res:
        state.add_post(res["message_id"], "promo", "Karnataka Darpana 2026",
                       "ಕರ್ನಾಟಕ ದರ್ಪಣ 2026", ["promo"])


def _ypost_block(p, img_names):
    """Format one indexed post as a YouTube community draft block."""
    d = p.get("data") or {}
    letters = "ABCD"
    cta = ("\n📌 ದೈನಂದಿನ ರಸಪ್ರಶ್ನೆ ಮತ್ತು ಸುದ್ದಿಗಳಿಗಾಗಿ Telegram:\n"
           "https://t.me/spardha_sandesha\n")
    if p["type"] == "quiz" and d:
        opts = "\n".join(f"{letters[i]}) {o}" for i, o in enumerate(d["options"][:4]))
        return ("POLL\n----\nQUESTION:\n" + d["question"] +
                "\n\nOPTIONS:\n" + opts +
                f"\n\n(correct: option {letters[d['correct']]})" +
                "\n\nEXPLANATION (for comments):\n" + d.get("explanation", "") + "\n")
    if p["type"] in ("deepdive", "day", "editorial") and d:
        bullets = "\n".join(f"✅ {b}" for b in d.get("bullets", []))
        extra = d.get("monk_view") or d.get("essay_points") or []
        extra = ("\n\nಇನ್ನಷ್ಟು ಅಂಶಗಳು:\n" +
                 "\n".join(f"✅ {b}" for b in extra)) if extra else ""
        img = f"\n[attach {img_names[-1]}]\n" if img_names else ""
        return (f"IMAGE POST{img}\n----------\n" + d.get("headline_en", p["title_en"]) +
                "\n\n" + d.get("section", "") + "\n\n" + bullets + extra +
                "\n\n👉 Source: " + (p.get("source_url") or "") + cta)
    return f"POST (see {p.get('link','')}): {p['title_en']}\n"


def do_ypost():
    """Email YESTERDAY's posts as a YouTube community posting kit."""
    ist = datetime.timezone(datetime.timedelta(hours=5, minutes=30))
    yesterday = (datetime.datetime.now(ist) - datetime.timedelta(days=1)).date()
    posts = [p for p in state.posts_on(yesterday) if p["type"] != "crosslink"]
    if not posts:
        print(f"[ypost] no posts on {yesterday}")
        return

    blocks, images = [], []
    for p in posts:
        img_names = []
        if p["type"] in ("deepdive", "editorial") and p.get("source_url") \
                and len(images) < 6:
            shot = screenshot.snap_article(p["source_url"], p.get("title_en"))
            if shot:
                images.append((shot, f"post-image-{len(images)+1}.png"))
                img_names = [images[-1][1]]
        blocks.append(_ypost_block(p, img_names))

    quizzes = [b for b, p in zip(blocks, posts) if p["type"] == "quiz"]
    stories = [b for b, p in zip(blocks, posts) if p["type"] != "quiz"]

    body = f"""YouTube community kit - {yesterday:%d %b %Y} ({len(quizzes)} polls + {len(stories)} posts)

HOW TO USE: each block below is one YouTube community post. Spread them
through the day - polls get the best engagement.

"""
    body += "\n\n".join(quizzes)
    body += "\n\n" + "=" * 42 + "\n\n"
    body += "\n\n".join(stories)

    mailer.send_draft(f"YT community kit - {yesterday:%d %b}", body, images)


# IST posting slots -> mode. Used by `auto` mode (external scheduler pings
# workflow_dispatch every ~30 min; the bot resolves what is due right now).
SLOTS = [
    (5, 30, "quote"), (6, 45, "day"), (7, 15, "deepdive"), (8, 45, "deepdive"), (9, 0, "ypost"),
    (10, 0, "promo"), (10, 15, "deepdive"), (11, 45, "editorial"),
    (13, 15, "deepdive"), (14, 45, "deepdive"), (16, 15, "deepdive"),
    (17, 45, "deepdive"), (20, 15, "deepdive"),
    (21, 30, "deepdive"), (21, 30, "crosslink"), (22, 15, "deepdive"),
]
AUTO_WINDOW_MIN = 55  # allow a retry on the next 30-min ping if a run fails


def do_auto():
    ist = datetime.timezone(datetime.timedelta(hours=5, minutes=30))
    now = datetime.datetime.now(ist)
    due = []
    for h, m, mode in SLOTS:
        slot = now.replace(hour=h, minute=m, second=0, microsecond=0)
        if 0 <= (now - slot).total_seconds() / 60 <= AUTO_WINDOW_MIN:
            due.append((h, m, mode))
    if not due:
        print(f"[auto] {now:%H:%M} IST - no due slot")
    for h, m, mode in due:
        due_key = f"{now.date()} {h:02d}:{m:02d} {mode}"
        if state.slot_done(due_key):
            print(f"[auto] {now:%H:%M} IST - slot {due_key} already ran")
            continue
        print(f"[auto] {now:%H:%M} IST - running {mode}")
        try:
            MODES[mode]()
        except Exception as e:
            print(f"[auto] {mode} failed: {e}")
            continue
        state.mark_slot(due_key)

    # quiz drip — one question per hour, 07:00-20:59 IST only (cron pings
    # ~every 30 min; the hourly bucket key collapses each hour's pings to 1)
    quiz_key = f"quiz-drip {now.date()} {now.hour:02d}"
    if 7 <= now.hour < 21 and not state.slot_done(quiz_key):
        print(f"[auto] {now:%H:%M} IST - quiz drip")
        try:
            do_quiz()
        except Exception as e:
            print(f"[auto] quiz drip failed: {e}")
        else:
            state.mark_slot(quiz_key)

    # broadcast queue — scheduled IG/YouTube posts + Telegram link shares
    try:
        broadcast.process_queue()
    except Exception as e:
        print(f"[auto] broadcast queue failed: {e}")


MODES = {
    "deepdive": do_deepdive, "editorial": do_editorial, "quiz": do_quiz,
    "day": do_day, "crosslink": do_crosslink, "quote": do_quote,
    "ypost": do_ypost, "promo": do_promo, "auto": do_auto,
    "broadcast": broadcast.process_queue,
}


def main():
    mode = sys.argv[1] if len(sys.argv) > 1 else "deepdive"
    try:
        MODES[mode]()
    except KeyError:
        sys.exit(f"unknown mode {mode!r}; one of {list(MODES)}")
    except Exception as e:
        # fail soft: a bad run should not break the cron schedule
        print(f"[main] {mode} failed: {e}")


if __name__ == "__main__":
    main()

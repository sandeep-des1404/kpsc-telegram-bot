"""Orchestrator. Modes: deepdive | quiz | editorial | day | crosslink | auto."""
import datetime
import sys

from . import config, generator, mailer, poster, screenshot, sources, state


def _story_pipeline(article, gen_fn, assemble_fn, kind):
    print(f"[post] {kind}: {article.get('title', '')[:80]}")
    post = gen_fn(article)
    body = assemble_fn(post, article["url"])
    shot = screenshot.snap_article(article["url"])
    if shot:
        poster.send_photo(shot)
    res = poster.send_message(body)
    if res:
        state.add_post(res["message_id"], kind,
                       post.get("headline_en", article["title"]),
                       post.get("title_kn", article["title"]),
                       post.get("tags") or article.get("tags", []))
        state.mark_seen(article["url"])
    return post


def do_deepdive():
    seen = state.load_seen()
    cands = sources.fetch_candidates(seen)
    print(f"[deepdive] {len(cands)} fresh candidates")
    if not cands:
        return
    article = generator.pick_best_story(cands)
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
    article["text"] = sources.extract_article_text(article["url"])
    _story_pipeline(article, generator.generate_editorial,
                    poster.assemble_editorial, "editorial")


def do_quiz():
    recent = state.load_index()["posts"][-3:]
    hint = [t for p in recent for t in p.get("tags", [])][:3] or None
    quiz = generator.generate_quiz(hint)
    res = poster.send_quiz(quiz)
    if res:
        state.add_post(res["message_id"], "quiz", quiz["question"][:80],
                       quiz.get("title_kn", "ರಸಪ್ರಶ್ನೆ"), quiz.get("tags", []))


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
                       post.get("title_kn", obs[0]), post.get("tags", ["days"]))


def do_crosslink():
    posts = state.load_index()["posts"]
    latest = next((p for p in reversed(posts) if p.get("link")), None)
    if not latest:
        print("[crosslink] nothing to link yet")
        return
    related = state.related_posts(latest.get("tags", []), exclude_id=latest["id"])
    if related:
        poster.send_message(poster.assemble_crosslink(config.CHANNEL_NAME, related))


def do_ypost():
    """Email today's YouTube community post draft to the admin."""
    quiz = generator.generate_quiz()

    seen = state.load_seen()
    cands = sources.fetch_candidates(seen)
    article = generator.pick_best_story(cands) if cands else None
    shot = None
    story_block = ""
    if article:
        article["text"] = sources.extract_article_text(article["url"])
        post = generator.generate_deepdive(article)
        shot = screenshot.snap_article(article["url"])
        bullets = "\n".join(f"✅ {b}" for b in post["bullets"][:4])
        story_block = f"""==========================================
OPTION B: IMAGE POST  (attach post-image.png)
==========================================

{post['headline_en']}

{post['section']}

{bullets}

👉 ಪೂರ್ಣ ವಿವರ: {article['url']}

📌 ದೈನಂದಿನ ರಸಪ್ರಶ್ನೆ ಮತ್ತು ಸುದ್ದಿಗಳಿಗಾಗಿ Telegram:
https://t.me/spardha_sandesha
"""
        state.mark_seen(article["url"])

    letters = "ABCD"
    opts = "\n".join(f"{letters[i]}) {o}" for i, o in enumerate(quiz["options"][:4]))
    correct = letters[quiz["correct"]]
    body = f"""YouTube Community post draft - {datetime.date.today():%d %b %Y}

==========================================
OPTION A: COMMUNITY POLL  (highest engagement)
==========================================
In YouTube Studio -> Community -> create Poll, paste:

QUESTION:
{quiz['question']}

OPTIONS:
{opts}

(mark option {correct} if your poll type supports a correct answer)

EXPLANATION (for comments / follow-up post):
{quiz.get('explanation','')}

{story_block}"""

    mailer.send_draft("YT community post draft", body, shot)


MODES = {
    "deepdive": do_deepdive, "editorial": do_editorial, "quiz": do_quiz,
    "day": do_day, "crosslink": do_crosslink, "ypost": do_ypost,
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

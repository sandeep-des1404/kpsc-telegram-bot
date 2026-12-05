# KPSC Telegram Bot — STUDY MONK-style channel automation

Fully automated Kannada exam-prep channel. Posts STUDY MONK-format content
on a schedule via GitHub Actions — no laptop or server needed.

## What it posts (~20 messages/day)

| Time (IST) | Post type |
|---|---|
| 05:30 | Morning Kannada motivational quote card (verified quotes + daily scenic background) |
| 06:45 | Notable-day post (only when a day like Constitution Day matches) |
| 07:15 | Morning Kannada quiz poll |
| 08:45 – 22:15 | 7 news "deep dives" — article screenshot + English headline + Kannada bullets + "Static GK 🤓" + source link |
| 11:45 | Editorial digest (essay-writing points) |
| 16:15, 21:30 | Quiz polls |
| 21:30 | "ನಿಮಗೆ ಗೊತ್ತಿದ್ದರೆ!!!" cross-link recap to related old posts |

Sources: The Hindu (Karnataka, National, Sci-Tech, Sport, Opinion),
Prajavani (Karnataka, National, Economy, Science, Opinion),
Indian Express, PIB. Content written by Gemini in Kannada.

## One-time setup (~15 min)

1. **Create the channel** — Telegram → New Channel → make it **Public** with a
   username (e.g. `@yourchannelname`). Public username is required for the
   cross-link posts to work.
2. **Create the bot** — message `@BotFather` → `/newbot` → copy the token.
   Then open your channel → Edit → Administrators → Add Admin → select the
   bot (it only needs *Post Messages*).
3. **Gemini API key** — free at https://aistudio.google.com/apikey
4. **Push this folder to a private GitHub repo.**
5. **Add repo secrets** — Settings → Secrets and variables → Actions:
   - `TELEGRAM_KPSC_BOT_TOKEN` — from BotFather
   - `GEMINI_API_KEY_KPSC` — from AI Studio

   (`CHANNEL_ID`, `CHANNEL_USERNAME`, `CHANNEL_NAME` default to
   `@spardha_sandesha` / `Spardha Sandesha` in `src/config.py` — override
   with secrets only if you rename the channel.)
6. **Test** — Actions tab → "KPSC channel bot" → Run workflow → mode `quiz`.
   A quiz poll should land in your channel within a minute.

That's it — the schedule takes over from there.

## How it works

- `src/sources.py` — RSS feeds + article text extraction + notable-days table
- `src/generator.py` — Gemini prompts producing the exact post format (JSON)
- `src/screenshot.py` — Playwright screenshots the top of each source article
- `src/poster.py` — Telegram Bot API + post assembly
- `src/state.py` — `state/index.json` stores every post's message ID + topic
  tags (powers the cross-link posts); `state/seen.json` prevents reposting.
  The workflow commits these files back to the repo after every run.
- `.github/workflows/post.yml` — 13 cron slots; `github.event.schedule`
  selects the mode.

## Local testing

```bash
pip install -r requirements.txt
playwright install chromium
set TELEGRAM_KPSC_BOT_TOKEN=... & set GEMINI_API_KEY_KPSC=...
rem (or put both in a .env file — it's loaded automatically and gitignored)
python -m src.main quiz        # posts for real
set DRY_RUN=1 && python -m src.main deepdive   # prints instead of posting
```

## Costs & limits

- GitHub Actions: ~13 runs/day × ~4 min ≈ 1,500 min/month — inside the
  2,000 free private-repo minutes. Watch **Settings → Billing** the first month;
  drop a couple of cron lines if you get close.
- Gemini free tier: ~1,500 requests/day on flash models — we use ~30.
- Scheduled runs can start 5–15 min late (GitHub limitation); fine for posts.

## Tuning

- **Post volume**: comment out cron lines in `.github/workflows/post.yml`.
- **Sources**: edit `FEEDS` in `src/sources.py`.
- **Topics**: edit `NOTABLE_DAYS` in `src/sources.py`.
- **Style/language**: edit `STYLE` prompt in `src/generator.py`.
- **Model**: set repo variable `GEMINI_MODEL` (default `gemini-3.8-flash`).

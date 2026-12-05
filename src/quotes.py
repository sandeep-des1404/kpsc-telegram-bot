"""Daily artistic Kannada motivational quote card from verified famous quotes."""
import base64
import datetime
import html
import json
import os
import random
import urllib.request

from . import config, state

UA = {"User-Agent": "SpardhaSandeshaBot/1.0 (https://t.me/spardha_sandesha)"}

# Curated, verified quotes from famous Indian, Kannada, and world personalities.
QUOTES = [
    ("ಏಳಿ, ಎದ್ದೇಳಿ! ಗುರಿ ಮುಟ್ಟುವ ತನಕ ನಿಲ್ಲದಿರಿ.", "ಸ್ವಾಮಿ ವಿವೇಕಾನಂದ"),
    ("ನಿಮ್ಮ ಮೇಲೆ ನಿಮಗೆ ನಂಬಿಕೆ ಇರಲಿ; ಎಲ್ಲಾ ಶಕ್ತಿಯೂ ನಿಮ್ಮ ಒಳಗೇ ಇದೆ.", "ಸ್ವಾಮಿ ವಿವೇಕಾನಂದ"),
    ("ದೌರ್ಬಲ್ಯವೇ ಮೃತ್ಯು, ಶಕ್ತಿಯೇ ಜೀವನ.", "ಸ್ವಾಮಿ ವಿವೇಕಾನಂದ"),
    ("ಒಂದು ಆಲೋಚನೆಯನ್ನು ತೆಗೆದುಕೊಳ್ಳಿ, ಅದನ್ನೇ ನಿಮ್ಮ ಬದುಕಾಗಿಸಿಕೊಳ್ಳಿ.", "ಸ್ವಾಮಿ ವಿವೇಕಾನಂದ"),
    ("ನಿದ್ದೆಯಲ್ಲಿ ಕಾಣುವುದು ಕನಸಲ್ಲ; ನಿಮ್ಮನ್ನು ನಿದ್ದೆ ಮಾಡಲು ಬಿಡದಿರುವುದೇ ನಿಜವಾದ ಕನಸು.", "ಡಾ. ಎ.ಪಿ.ಜೆ. ಅಬ್ದುಲ್ ಕಲಾಂ"),
    ("ಕನಸುಗಳು ನನಸಾಗುವ ಮೊದಲು ನೀವು ಕನಸು ಕಾಣಬೇಕು.", "ಡಾ. ಎ.ಪಿ.ಜೆ. ಅಬ್ದುಲ್ ಕಲಾಂ"),
    ("ಶ್ರೇಷ್ಠತೆ ಎನ್ನುವುದು ನಿರಂತರ ಪ್ರಕ್ರಿಯೆ, ಆಕಸ್ಮಿಕವಲ್ಲ.", "ಡಾ. ಎ.ಪಿ.ಜೆ. ಅಬ್ದುಲ್ ಕಲಾಂ"),
    ("ಸೂರ್ಯನಂತೆ ಹೊಳೆಯಬೇಕಾದರೆ ಮೊದಲು ಸೂರ್ಯನಂತೆ ಉರಿಯಬೇಕು.", "ಡಾ. ಎ.ಪಿ.ಜೆ. ಅಬ್ದುಲ್ ಕಲಾಂ"),
    ("ಶಿಕ್ಷಣ ಪಡೆಯಿರಿ, ಸಂಘಟಿತರಾಗಿ, ಹೋರಾಡಿ.", "ಡಾ. ಬಿ.ಆರ್. ಅಂಬೇಡ್ಕರ್"),
    ("ಮನಸ್ಸಿನ ವಿಕಾಸವೇ ಮಾನವ ಅಸ್ತಿತ್ವದ ಅಂತಿಮ ಗುರಿ.", "ಡಾ. ಬಿ.ಆರ್. ಅಂಬೇಡ್ಕರ್"),
    ("ಬದುಕು ಉದ್ದವಾಗಿರುವುದಕ್ಕಿಂತ ಮಹತ್ತಾಗಿರಬೇಕು.", "ಡಾ. ಬಿ.ಆರ್. ಅಂಬೇಡ್ಕರ್"),
    ("ಜಗತ್ತಿನಲ್ಲಿ ನೀವು ಕಾಣಬಯಸುವ ಬದಲಾವಣೆ ಮೊದಲು ನಿಮ್ಮಿಂದಲೇ ಆರಂಭವಾಗಲಿ.", "ಮಹಾತ್ಮ ಗಾಂಧೀಜಿ"),
    ("ಭವಿಷ್ಯವು ಇಂದು ನೀವು ಏನು ಮಾಡುತ್ತೀರಿ ಎಂಬುದರ ಮೇಲೆ ಅವಲಂಬಿತವಾಗಿದೆ.", "ಮಹಾತ್ಮ ಗಾಂಧೀಜಿ"),
    ("ನಾಳೆ ಸಾಯುವಂತೆ ಬದುಕಿ; ಎಂದೆಂದಿಗೂ ಬದುಕುವಂತೆ ಕಲಿಯಿರಿ.", "ಮಹಾತ್ಮ ಗಾಂಧೀಜಿ"),
    ("ಕಾಯಕವೇ ಕೈಲಾಸ.", "ಜಗಜ್ಯೋತಿ ಬಸವಣ್ಣ"),
    ("ದಯವಿಲ್ಲದ ಧರ್ಮವದೇವುದಯ್ಯಾ? ದಯವೇ ಧರ್ಮದ ಮೂಲವಯ್ಯಾ.", "ಜಗಜ್ಯೋತಿ ಬಸವಣ್ಣ"),
    ("ಓ ನನ್ನ ಚೇತನ, ಆಗು ನೀ ಅನಿಕೇತನ.", "ರಾಷ್ಟ್ರಕವಿ ಕುವೆಂಪು"),
    ("ಹೊಸ ಚಿಗುರು ಹಳೆ ಬೇರು ಕೂಡಿರಲು ಮರ ಸೊಬಗು.", "ಡಿ.ವಿ. ಗುಂಡಪ್ಪ"),
    ("ಇರುವ ಭಾಗ್ಯವ ನೆನೆದು ಬಾರೆನೆಂಬುದನು ಬಿಡು; ಹರುಷಕ್ಕದೆ ದಾರಿ.", "ಡಿ.ವಿ. ಗುಂಡಪ್ಪ"),
    ("ಶಿಕ್ಷಣವೇ ಅತ್ಯುತ್ತಮ ಮಿತ್ರ; ವಿದ್ಯಾವಂತನಿಗೆ ಎಲ್ಲೆಡೆಯೂ ಗೌರವ.", "ಆಚಾರ್ಯ ಚಾಣಕ್ಯ"),
    ("ಕೇವಲ ನೀರನ್ನು ನೋಡುತ್ತಾ ನಿಂತರೆ ಸಮುದ್ರವನ್ನು ದಾಟಲಾಗದು.", "ರವೀಂದ್ರನಾಥ ಟ್ಯಾಗೋರ್"),
    ("ಬೆಳಕನ್ನು ಅನುಭವಿಸುವ ಪಕ್ಷಿಯು ಇನ್ನೂ ಕತ್ತಲಿದ್ದಾಗಲೇ ಹಾಡುತ್ತದೆ.", "ರವೀಂದ್ರನಾಥ ಟ್ಯಾಗೋರ್"),
    ("ಶಿಕ್ಷಣವು ಜಗತ್ತನ್ನು ಬದಲಾಯಿಸಬಲ್ಲ ಅತ್ಯಂತ ಶಕ್ತಿಶಾಲಿ ಅಸ್ತ್ರ.", "ನೆಲ್ಸನ್ ಮಂಡೇಲಾ"),
    ("ಒಂದು ಕೆಲಸ ಪೂರ್ಣಗೊಳ್ಳುವವರೆಗೂ ಅದು ಅಸಾಧ್ಯವೆಂದೇ ತೋರುತ್ತದೆ.", "ನೆಲ್ಸನ್ ಮಂಡೇಲಾ"),
    ("ಕಷ್ಟಗಳ ನಡುವೆಯೇ ಅವಕಾಶಗಳು ಅಡಗಿರುತ್ತವೆ.", "ಆಲ್ಬರ್ಟ್ ಐನ್‌ಸ್ಟೈನ್"),
    ("ಜ್ಞಾನಕ್ಕಿಂತ ಕಲ್ಪನಾಶಕ್ತಿ ಹೆಚ್ಚು ಮುಖ್ಯ.", "ಆಲ್ಬರ್ಟ್ ಐನ್‌ಸ್ಟೈನ್"),
    ("ನಾವು ಪದೇ ಪದೇ ಏನು ಮಾಡುತ್ತೇವೆಯೋ ಅದೇ ನಮ್ಮ ವ್ಯಕ್ತಿತ್ವ; ಶ್ರೇಷ್ಠತೆ ಒಂದು ಅಭ್ಯಾಸ.", "ಅರಿಸ್ಟಾಟಲ್"),
    ("ಭವಿಷ್ಯವನ್ನು ಊಹಿಸಲು ಇರುವ ಅತ್ಯುತ್ತಮ ಮಾರ್ಗವೆಂದರೆ ಅದನ್ನು ನಾವೇ ನಿರ್ಮಿಸುವುದು.", "ಅಬ್ರಹಾಂ ಲಿಂಕನ್"),
    ("ನಂಬಿಕೆ ಮತ್ತು ಶಕ್ತಿ ಎರಡೂ ಮಹಾನ್ ಕಾರ್ಯಗಳನ್ನು ಸಾಧಿಸಲು ಅತ್ಯಗತ್ಯ.", "ಸರ್ದಾರ್ ವಲ್ಲಭಭಾಯಿ ಪಟೇಲ್"),
    ("ಒಬ್ಬ ವ್ಯಕ್ತಿ ಒಂದು ಆದರ್ಶಕ್ಕಾಗಿ ಪ್ರಾಣ ನೀಡಬಹುದು; ಆದರೆ ಆ ಆದರ್ಶ ಸಾವಿರಾರು ಜೀವಗಳಲ್ಲಿ ಬದುಕುತ್ತದೆ.", "ನೇತಾಜಿ ಸುಭಾಷ್ ಚಂದ್ರ ಬೋಸ್"),
    ("ನಾವೇನು ಆಲೋಚಿಸುತ್ತೇವೆಯೋ ಅದೇ ಆಗುತ್ತೇವೆ.", "ಗೌತಮ ಬುದ್ಧ"),
    ("ನಿಮ್ಮ ದೀಪ ನೀವೇ ಆಗಿರಿ.", "ಗೌತಮ ಬುದ್ಧ"),
    ("ಜ್ಞಾನದಲ್ಲಿ ಮಾಡುವ ಹೂಡಿಕೆ ಯಾವಾಗಲೂ ಅತ್ಯುತ್ತಮ ಪ್ರತಿಫಲ ನೀಡುತ್ತದೆ.", "ಬೆಂಜಮಿನ್ ಫ್ರಾಂಕ್ಲಿನ್"),
    ("ಪ್ರತಿಭೆ ಎಂದರೆ ಶೇ. 1 ರಷ್ಟು ಸ್ಫೂರ್ತಿ ಮತ್ತು ಶೇ. 99 ರಷ್ಟು ಪರಿಶ್ರಮ.", "ಥಾಮಸ್ ಆಲ್ವಾ ಎಡಿಸನ್"),
    ("ನೀವು ಎಷ್ಟು ನಿಧಾನವಾಗಿ ನಡೆಯುತ್ತೀರಿ ಎಂಬುದು ಮುಖ್ಯವಲ್ಲ; ನಿಲ್ಲದೆ ನಡೆಯುತ್ತಿರುವುದೇ ಮುಖ್ಯ.", "ಕನ್‌ಫ್ಯೂಷಿಯಸ್"),
    ("ಪರೀಕ್ಷಿಸಲ್ಪಡದ ಬದುಕು ಬದುಕಲು ಯೋಗ್ಯವಲ್ಲ.", "ಸಾಕ್ರಟೀಸ್"),
    ("ಸಾವಿರ ಮೈಲಿಗಳ ಪಯಣವೂ ಒಂದೇ ಒಂದು ಹೆಜ್ಜೆಯಿಂದ ಆರಂಭವಾಗುತ್ತದೆ.", "ಲಾವೋ ತ್ಸು"),
    ("ಕಲಿಕೆಯೇ ಎಂದಿಗೂ ನಶಿಸದ ನಿಜವಾದ ಸಂಪತ್ತು.", "ತಿರುವಳ್ಳುವರ್"),
    ("ಪುಸ್ತಕಗಳು ಸಂಸ್ಕೃತಿಗಳ ನಡುವೆ ಸೇತುವೆಗಳನ್ನು ನಿರ್ಮಿಸುವ ಸಾಧನಗಳು.", "ಡಾ. ಎಸ್. ರಾಧಾಕೃಷ್ಣನ್"),
    ("ಪ್ರಶ್ನೆ ಕೇಳುವ ಕುತೂಹಲವೇ ವಿಜ್ಞಾನದ ನಿಜವಾದ ಮೂಲ.", "ಸರ್ ಸಿ.ವಿ. ರಾಮನ್"),
    ("ಬದುಕಿನಲ್ಲಿ ಯಾವುದಕ್ಕೂ ಭಯಪಡಬೇಕಿಲ್ಲ; ಎಲ್ಲವನ್ನೂ ಅರ್ಥಮಾಡಿಕೊಳ್ಳಬೇಕಷ್ಟೆ.", "ಮೇರಿ ಕ್ಯೂರಿ"),
    ("ಕತ್ತಲೆಯನ್ನು ಕತ್ತಲೆಯಿಂದ ಓಡಿಸಲಾಗದು; ಬೆಳಕು ಮಾತ್ರ ಅದನ್ನು ಮಾಡಬಲ್ಲದು.", "ಮಾರ್ಟಿನ್ ಲೂಥರ್ ಕಿಂಗ್ ಜೂ."),
    ("ಆಶಾವಾದವೇ ಸಾಧನೆಗೆ ದಾರಿ ತೋರುವ ನಂಬಿಕೆ.", "ಹೆಲೆನ್ ಕೆಲರ್"),
    ("ನಾವೆಲ್ಲರೂ ದೊಡ್ಡ ಕಾರ್ಯಗಳನ್ನು ಮಾಡಲಾಗದಿರಬಹುದು; ಆದರೆ ಸಣ್ಣ ಕಾರ್ಯಗಳನ್ನು ದೊಡ್ಡ ಪ್ರೀತಿಯಿಂದ ಮಾಡಬಹುದು.", "ಮದರ್ ತೆರೇಸಾ"),
    ("ನೀವು ಏನನ್ನು ಹುಡುಕುತ್ತಿದ್ದೀರೋ ಅದೇ ನಿಮ್ಮನ್ನು ಹುಡುಕುತ್ತಿದೆ.", "ರೂಮಿ"),
    ("ನಿಮ್ಮ ಬದುಕಿನ ಸಂತೋಷವು ನಿಮ್ಮ ಆಲೋಚನೆಗಳ ಗುಣಮಟ್ಟವನ್ನು ಅವಲಂಬಿಸಿದೆ.", "ಮಾರ್ಕಸ್ ಅರೇಲಿಯಸ್"),
    ("ಸಿದ್ಧತೆ ಮತ್ತು ಅವಕಾಶ ಸಂಧಿಸುವ ಕ್ಷಣವೇ ಅದೃಷ್ಟ.", "ಸೆನೆಕಾ"),
    ("ಶ್ರದ್ಧೆಯಿಂದ ಮಾಡುವ ಪ್ರತಿಯೊಂದು ಕೆಲಸವೂ ಮಹಾನ್ ಸಾಧನೆಗೆ ದಾರಿ ಮಾಡಿಕೊಡುತ್ತದೆ.", "ಸರ್ ಎಂ. ವಿಶ್ವೇಶ್ವರಯ್ಯ"),
]

WM_CATEGORIES = [
    "Featured_pictures_of_sunrises",
    "Featured_pictures_of_Karnataka",
    "Featured_pictures_of_India",
    "Featured_pictures_of_mountains",
    "Featured_pictures_of_forests",
    "Featured_pictures_of_sunsets",
    "Featured_pictures_of_waterfalls",
]

SUN_SVG = (
    '<svg width="26" height="26" viewBox="0 0 24 24" fill="none" '
    'stroke="#ffd400" stroke-width="2.2" stroke-linecap="round" '
    'stroke-linejoin="round"><path d="M12 2v3"/>'
    '<path d="m4.93 7.93 2.12 2.12"/><path d="m19.07 7.93-2.12 2.12"/>'
    '<path d="M2 16h20"/><path d="M6 16a6 6 0 0 1 12 0"/>'
    '<path d="M5 20h14"/></svg>'
)


def _quotes_state_path():
    return os.path.join(config.STATE_DIR, "quotes.json")


def _load_qstate():
    return state._load(_quotes_state_path(), {"used_quotes": [], "used_photos": []})


def _save_qstate(data):
    state._save(_quotes_state_path(), data)


def pick_quote():
    """Return (index, quote_text, author) that has not been posted recently."""
    qs = _load_qstate()
    used = set(qs.get("used_quotes", []))
    avail = [i for i in range(len(QUOTES)) if i not in used]
    if not avail:
        avail = list(range(len(QUOTES)))
        qs["used_quotes"] = []
        _save_qstate(qs)
    idx = random.choice(avail)
    return idx, QUOTES[idx][0], QUOTES[idx][1]


def fetch_daily_photo(used_photos):
    """Fetch a fresh scenic Featured Picture from Wikimedia Commons as base64."""
    cats = WM_CATEGORIES[:]
    random.shuffle(cats)
    used = set(used_photos)
    for cat in cats:
        api = (
            "https://commons.wikimedia.org/w/api.php?action=query"
            f"&generator=categorymembers&gcmtitle=Category:{cat}&gcmtype=file"
            "&gcmlimit=30&prop=imageinfo&iiprop=url|size&iiurlwidth=1280&format=json"
        )
        try:
            req = urllib.request.Request(api, headers=UA)
            j = json.loads(urllib.request.urlopen(req, timeout=15).read())
        except Exception as e:
            print(f"[quote] wikimedia list failed ({cat}): {e}")
            continue
        candidates = []
        for page in j.get("query", {}).get("pages", {}).values():
            ii = (page.get("imageinfo") or [{}])[0]
            url = ii.get("thumburl") or ""
            w, h = ii.get("width") or 0, ii.get("height") or 0
            if not url or url in used:
                continue
            low = url.lower()
            if ".jpg" not in low and ".jpeg" not in low:
                continue
            if w < 800 or h < 600 or not (0.6 <= w / h <= 2.2):
                continue
            candidates.append(url)
        random.shuffle(candidates)
        for url in candidates[:3]:
            try:
                raw = urllib.request.urlopen(
                    urllib.request.Request(url, headers=UA), timeout=20
                ).read()
                if len(raw) > 20_000:
                    return url, base64.b64encode(raw).decode()
            except Exception as e:
                print(f"[quote] photo download failed: {e}")
    return None, None


def _logo_b64():
    p = os.path.join(os.path.dirname(__file__), "..", "assets", "logo-v6-kn.png")
    if os.path.exists(p):
        with open(p, "rb") as f:
            return base64.b64encode(f.read()).decode()
    return ""


def render_quote_card(quote, author, date_str, bg_b64, out_path):
    """Render a 1080x1080 artistic Kannada motivational quote card PNG."""
    from playwright.sync_api import sync_playwright

    bg_css = (
        f'background-image: url("data:image/jpeg;base64,{bg_b64}");'
        if bg_b64
        else "background: linear-gradient(155deg, #09132b 0%, #102046 55%, #0a1530 100%);"
    )
    logo = _logo_b64()
    logo_tag = f'<img src="data:image/png;base64,{logo}" alt="logo">' if logo else ""
    channel_handle = f"t.me/{config.CHANNEL_USERNAME}"

    doc = f"""<!doctype html>
<html lang="kn">
<head>
<meta charset="utf-8">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Noto+Sans+Kannada:wght@500;700;800&family=Noto+Serif+Kannada:wght@600;700&family=Plus+Jakarta+Sans:wght@600;700&display=swap" rel="stylesheet">
<style>
  * {{ box-sizing: border-box; margin: 0; padding: 0; }}
  body {{
    width: 1080px; height: 1080px; overflow: hidden;
    font-family: "Noto Sans Kannada", "Plus Jakarta Sans", sans-serif;
    position: relative; color: #ffffff; background: #09132b;
  }}
  .bg {{
    position: absolute; inset: 0;
    {bg_css}
    background-size: cover; background-position: center;
    transform: scale(1.03);
  }}
  .scrim {{
    position: absolute; inset: 0;
    background:
      linear-gradient(180deg,
        rgba(8, 15, 34, 0.45) 0%,
        rgba(8, 15, 34, 0.30) 32%,
        rgba(8, 15, 34, 0.78) 65%,
        rgba(6, 12, 28, 0.94) 100%);
  }}
  .frame {{
    position: absolute; inset: 28px;
    border: 1.5px solid rgba(255, 212, 0, 0.35);
    border-radius: 26px; pointer-events: none;
  }}
  .top-stripe {{
    position: absolute; top: 0; left: 0; right: 0;
    display: flex; height: 10px; z-index: 3;
  }}
  .top-stripe .y {{ flex: 1; background: #ffd400; }}
  .top-stripe .r {{ flex: 1; background: #e31e24; }}
  .inner {{
    position: relative; z-index: 2;
    width: 100%; height: 100%;
    padding: 64px 72px 60px;
    display: flex; flex-direction: column; justify-content: space-between;
  }}
  .header {{ display: flex; align-items: center; justify-content: space-between; }}
  .pill {{
    display: inline-flex; align-items: center; gap: 12px;
    background: rgba(10, 18, 40, 0.58);
    backdrop-filter: blur(12px);
    border: 1.5px solid rgba(255, 212, 0, 0.55);
    color: #ffd400;
    padding: 11px 26px; border-radius: 999px;
    font-size: 25px; font-weight: 700;
  }}
  .date {{
    font-family: "Plus Jakarta Sans", sans-serif;
    font-size: 22px; font-weight: 700; color: rgba(255,255,255,0.9);
    background: rgba(10, 18, 40, 0.48);
    backdrop-filter: blur(10px);
    padding: 10px 20px; border-radius: 999px;
    letter-spacing: 1px;
  }}
  .bottom-block {{ display: flex; flex-direction: column; gap: 34px; }}
  .quote-card {{ padding: 8px 4px; }}
  .qmark {{
    font-family: Georgia, serif;
    font-size: 130px; line-height: 0.6;
    color: rgba(255, 212, 0, 0.65);
    margin-bottom: 14px;
  }}
  .quote {{
    font-family: "Noto Serif Kannada", "Noto Sans Kannada", serif;
    font-size: 48px; font-weight: 700; line-height: 1.55;
    color: #ffffff;
    text-shadow: 0 3px 20px rgba(0, 0, 0, 0.65);
  }}
  .author-row {{ display: flex; align-items: center; gap: 18px; margin-top: 28px; }}
  .accent {{
    width: 64px; height: 4px; border-radius: 4px;
    background: linear-gradient(90deg, #ffd400, #e31e24);
  }}
  .author {{
    font-size: 30px; font-weight: 700; color: #ffd400;
    text-shadow: 0 2px 12px rgba(0, 0, 0, 0.6);
  }}
  .footer {{
    display: flex; align-items: center; justify-content: space-between;
    background: rgba(9, 17, 38, 0.68);
    backdrop-filter: blur(14px);
    border: 1px solid rgba(255, 255, 255, 0.16);
    border-radius: 20px;
    padding: 18px 24px;
  }}
  .brand {{ display: flex; align-items: center; gap: 18px; }}
  .brand img {{
    width: 62px; height: 62px; border-radius: 50%;
    border: 2px solid #ffd400;
  }}
  .brand-name {{ font-size: 29px; font-weight: 800; color: #ffffff; }}
  .brand-sub {{
    font-family: "Plus Jakarta Sans", sans-serif;
    font-size: 18px; font-weight: 600; color: rgba(255,255,255,0.72);
    margin-top: 2px;
  }}
  .join {{
    font-family: "Plus Jakarta Sans", sans-serif;
    font-size: 22px; font-weight: 700;
    color: #0b1633; background: #ffd400;
    padding: 12px 24px; border-radius: 12px;
  }}
</style>
</head>
<body>
  <div class="bg"></div>
  <div class="scrim"></div>
  <div class="top-stripe"><div class="y"></div><div class="r"></div></div>
  <div class="frame"></div>
  <div class="inner">
    <div class="header">
      <div class="pill">{SUN_SVG}<span>ಶುಭೋದಯ • ದಿನದ ಸ್ಫೂರ್ತಿ</span></div>
      <div class="date">{html.escape(date_str)}</div>
    </div>
    <div class="bottom-block">
      <div class="quote-card">
        <div class="qmark">“</div>
        <div class="quote">{html.escape(quote)}</div>
        <div class="author-row">
          <div class="accent"></div>
          <div class="author">{html.escape(author)}</div>
        </div>
      </div>
      <div class="footer">
        <div class="brand">
          {logo_tag}
          <div>
            <div class="brand-name">ಸ್ಪರ್ಧಾ ಸಂದೇಶ</div>
            <div class="brand-sub">KPSC • KAS • PSI • FDA</div>
          </div>
        </div>
        <div class="join">{html.escape(channel_handle)}</div>
      </div>
    </div>
  </div>
</body>
</html>"""

    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    with sync_playwright() as p:
        browser = p.chromium.launch(
            args=["--disable-blink-features=AutomationControlled"]
        )
        page = browser.new_page(viewport={"width": 1080, "height": 1080})
        page.set_content(doc, wait_until="networkidle")
        page.evaluate("document.fonts.ready")
        page.wait_for_timeout(400)
        page.screenshot(path=out_path)
        browser.close()
    return out_path


def build_daily_card():
    """Generate today's artistic quote card and return (path, quote, author, idx, photo_url)."""
    ist = datetime.timezone(datetime.timedelta(hours=5, minutes=30))
    date_str = datetime.datetime.now(ist).strftime("%d %b %Y").upper()
    qs = _load_qstate()
    idx, quote, author = pick_quote()
    photo_url, bg_b64 = fetch_daily_photo(qs.get("used_photos", []))
    out_path = os.path.join(config.TMP_DIR, "quote.png")
    render_quote_card(quote, author, date_str, bg_b64, out_path)
    return out_path, quote, author, idx, photo_url


def mark_quote_used(idx, photo_url):
    qs = _load_qstate()
    used_q = qs.get("used_quotes", [])
    if idx not in used_q:
        used_q.append(idx)
    used_p = qs.get("used_photos", [])
    if photo_url:
        used_p.append(photo_url)
    _save_qstate({"used_quotes": used_q, "used_photos": used_p[-400:]})

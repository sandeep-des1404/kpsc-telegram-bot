"""Article header screenshot via headless Chromium (Playwright)."""
import base64
import html
import os
import urllib.request
from urllib.parse import urlparse

from . import config

# hide ads, consent popups, cookie bars, and Taboola/GPT interstitial overlays before capturing
HIDE_CSS = """
[class*='advert']:not(html):not(body), [id*='advert']:not(html):not(body),
.ad-container, .ad-slot, .adunit, .adsbygoogle, [class*='ad-wrapper'],
[id*='google_ads'], [id^='div-gpt-ad'], iframe[src*='ads'],
[class*='tbl-']:not(html):not(body), [class*='taboola']:not(html):not(body),
.trc_related_container, [class*='vignette']:not(html):not(body),
[class*='interstitial']:not(html):not(body), [class*='backdrop']:not(html):not(body),
[id*='onetrust'], [class*='consent']:not(html):not(body),
[class*='cookie']:not(html):not(body), [role='dialog'], .modal,
[class*='paywall']:not(html):not(body), [class*='subscribe-banner'],
[class*='epaper-banner'], [class*='ad-label'], [class*='sponsor']:not(html):not(body)
{ display: none !important; }
"""

REMOVE_OVERLAYS_JS = """() => {
  const vw = window.innerWidth, vh = window.innerHeight;
  for (const el of document.querySelectorAll('*')) {
    if (el === document.body || el === document.documentElement) continue;
    const cs = getComputedStyle(el);
    const r = el.getBoundingClientRect();
    const covers = r.width > vw * 0.5 && r.height > vh * 0.4;
    if (cs.position === 'fixed' && covers && !el.querySelector('h1, article')) {
      el.remove();
    } else if (cs.backdropFilter && cs.backdropFilter !== 'none' && covers && !el.querySelector('h1, article')) {
      el.remove();
    }
  }
}"""

UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36")

# govt/news CDNs serve these when they dislike datacenter traffic
BLOCK_MARKERS = ("access denied", "don't have permission",
                 "you don't have permission", "request blocked",
                 "403 forbidden", "error 403", "attention required",
                 "are you a robot", "cf-error", "reference #",
                 "performing security verification", "verify you are human",
                 "just a moment", "checking your browser",
                 "protect against malicious bots",
                 "enable javascript and cookies")

CARD_HTML = """<!doctype html><html><head><meta charset="utf-8">
<link href="https://fonts.googleapis.com/css2?family=Noto+Sans+Kannada:wght@700;800&display=swap" rel="stylesheet">
</head><body style="margin:0">
<div style="width:980px;height:560px;background:#0d1b3e;box-sizing:border-box;
font-family:'Noto Sans Kannada','Segoe UI',Arial,sans-serif;display:flex;flex-direction:column;
justify-content:center;padding:64px;border-bottom:14px solid #ff0000;
border-top:14px solid #ffd400">
<div style="font-size:16px;letter-spacing:3px;color:#ffd400;opacity:.85">{source}</div>
<div style="font-size:42px;font-weight:800;line-height:1.3;color:#ffffff;margin-top:20px">{headline}</div>
<div style="margin-top:48px;font-size:22px;color:#ffd400;font-weight:700">ಸ್ಪರ್ಧಾ ಸಂದೇಶ</div>
</div></body></html>"""

PHOTO_CARD_HTML = """<!doctype html><html><head><meta charset="utf-8">
<link href="https://fonts.googleapis.com/css2?family=Noto+Sans+Kannada:wght@700;800&display=swap" rel="stylesheet">
</head><body style="margin:0;background:#ffffff;font-family:'Noto Sans Kannada','Segoe UI',Arial,sans-serif">
<div style="width:980px;box-sizing:border-box;border-top:10px solid #ffd400;border-bottom:10px solid #e31e24;padding:34px 40px 36px">
  <div style="display:flex;align-items:center;justify-content:space-between;margin-bottom:16px">
    <span style="font-size:16px;font-weight:800;letter-spacing:2px;color:#0d1b3e;background:#ffd400;padding:6px 14px;border-radius:6px">{source}</span>
    <span style="font-size:18px;font-weight:700;color:#64748b">ಸ್ಪರ್ಧಾ ಸಂದೇಶ</span>
  </div>
  <div style="font-size:34px;font-weight:800;line-height:1.32;color:#0f172a;margin-bottom:24px">{headline}</div>
  <img src="data:{mime};base64,{img_b64}" style="width:100%;max-height:540px;object-fit:cover;border-radius:10px;display:block">
</div></body></html>"""


def _new_page(p):
    browser = p.chromium.launch(
        args=["--disable-blink-features=AutomationControlled"])
    ctx = browser.new_context(user_agent=UA, locale="en-IN",
                              viewport={"width": 1000, "height": 1200},
                              device_scale_factor=1.4)
    return browser, ctx.new_page()


def _blocked(page):
    try:
        if page.query_selector("iframe[src*='challenges.cloudflare.com'], #challenge-running, .cf-turnstile"):
            return True
        hay = (page.title() or "").lower()
        hay += page.evaluate(
            "document.body ? document.body.innerText.slice(0, 1500) : ''").lower()
    except Exception:
        return True
    return any(m in hay for m in BLOCK_MARKERS)


def _fetch_image_b64(image_url):
    if not image_url:
        return None, None
    try:
        req = urllib.request.Request(image_url, headers={"User-Agent": UA})
        with urllib.request.urlopen(req, timeout=15) as r:
            ctype = (r.headers.get("Content-Type") or "image/jpeg").split(";")[0].strip()
            raw = r.read()
        if len(raw) > 5000 and ctype.startswith("image/"):
            return ctype, base64.b64encode(raw).decode()
    except Exception as e:
        print(f"[screenshot] fallback image fetch failed: {e}")
    return None, None


def _snap_card(page, headline, url, path, image_url=None):
    """Fallback branded card when the site blocks the headless browser."""
    host = (urlparse(url).hostname or "News").replace("www.", "")
    mime, img_b64 = _fetch_image_b64(image_url)
    if img_b64:
        page.set_viewport_size({"width": 980, "height": 900})
        page.set_content(
            PHOTO_CARD_HTML.format(source=html.escape(host.upper()),
                                   headline=html.escape(headline),
                                   mime=mime, img_b64=img_b64),
            wait_until="networkidle",
        )
        page.evaluate("document.fonts.ready")
        page.wait_for_timeout(300)
        box = page.locator("body > div").bounding_box()
        clip = {"x": 0, "y": 0, "width": 980, "height": min(1100, int(box["height"]))} if box else None
        page.screenshot(path=path, clip=clip)
        return path
    page.set_viewport_size({"width": 980, "height": 560})
    page.set_content(CARD_HTML.format(source=html.escape(host.upper()),
                                      headline=html.escape(headline)),
                     wait_until="networkidle")
    page.evaluate("document.fonts.ready")
    page.wait_for_timeout(300)
    page.screenshot(path=path)
    return path


def snap_article(url, headline=None, image_url=None):
    """Screenshot headline + hero image of an article. Returns path or None."""
    try:
        from playwright.sync_api import sync_playwright
    except ImportError:
        return None
    os.makedirs(config.TMP_DIR, exist_ok=True)
    path = os.path.join(config.TMP_DIR, "shot.png")
    try:
        with sync_playwright() as p:
            browser, page = _new_page(p)
            try:
                page.goto(url, wait_until="domcontentloaded", timeout=30000)
            except Exception as e:
                print(f"[screenshot] goto failed {url}: {e}")
                _snap_card(page, headline or url, url, path, image_url=image_url)
                browser.close()
                return path
            page.wait_for_timeout(2500)

            if _blocked(page):
                print(f"[screenshot] blocked by {url} - branded card instead")
                _snap_card(page, headline or url, url, path, image_url=image_url)
                browser.close()
                return path

            try:
                page.add_style_tag(content=HIDE_CSS)
            except Exception:
                pass
            # scroll to trigger lazy-loaded images, then back to top
            page.evaluate("window.scrollBy(0, 1600)")
            page.wait_for_timeout(1500)
            page.evaluate("window.scrollTo(0, 0)")
            page.wait_for_timeout(500)
            try:
                page.evaluate(REMOVE_OVERLAYS_JS)
            except Exception:
                pass

            clip = None
            h1 = page.query_selector("h1")
            # largest in-article image = hero, not avatar/sidebar thumbs
            hero = None
            for sel in ("article figure", "article img", "figure", "main img"):
                best_area = 0
                for el in page.query_selector_all(sel):
                    b = el.bounding_box()
                    if b and b["width"] > 350 and b["height"] > 180:
                        area = b["width"] * b["height"]
                        if area > best_area:
                            best_area, hero = area, b
                if hero:
                    break
            if h1:
                hb = h1.bounding_box()
                if hb:
                    top = max(0, hb["y"] - 10)
                    bottom = top + 850  # fallback: headline + dek + hero
                    right = hb["x"] + hb["width"] + 12
                    if hero and hero["y"] > top:
                        bottom = hero["y"] + hero["height"] + 10
                        right = max(right, hero["x"] + hero["width"] + 12)
                    clip = {"x": 0, "y": top,
                            "width": min(1000, max(640, right)),
                            "height": min(1100, max(320, bottom - top))}
            page.screenshot(path=path, clip=clip)
            browser.close()
        return path
    except Exception as e:
        print(f"[screenshot] failed {url}: {e}")
        return None

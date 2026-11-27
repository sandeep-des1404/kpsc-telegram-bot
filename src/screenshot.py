"""Article header screenshot via headless Chromium (Playwright)."""
import os

from . import config

# hide ads, consent popups, cookie bars before capturing
HIDE_CSS = """
[class*='advert'], [id*='advert'], .ad-container, .ad-slot, .adunit,
.adsbygoogle, [class*='ad-wrapper'], [id*='google_ads'], iframe[src*='ads'],
[id*='onetrust'], [class*='consent'], [class*='cookie'], [role='dialog'],
.modal, [class*='paywall'], [class*='subscribe-banner'], [class*='epaper-banner'],
[class*='ad-label'], [class*='sponsor']
{ display: none !important; }
"""


def snap_article(url):
    """Screenshot headline + hero image of an article. Returns path or None."""
    try:
        from playwright.sync_api import sync_playwright
    except ImportError:
        return None
    os.makedirs(config.TMP_DIR, exist_ok=True)
    path = os.path.join(config.TMP_DIR, "shot.png")
    try:
        with sync_playwright() as p:
            browser = p.chromium.launch()
            page = browser.new_page(viewport={"width": 1000, "height": 1200},
                                    device_scale_factor=1.4)
            page.goto(url, wait_until="domcontentloaded", timeout=30000)
            page.wait_for_timeout(2500)
            try:
                page.add_style_tag(content=HIDE_CSS)
            except Exception:
                pass
            # scroll to trigger lazy-loaded images, then back to top
            page.evaluate("window.scrollBy(0, 1600)")
            page.wait_for_timeout(1500)
            page.evaluate("window.scrollTo(0, 0)")
            page.wait_for_timeout(500)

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
                    if hero and hero["y"] > top:
                        bottom = hero["y"] + hero["height"] + 10
                    clip = {"x": 0, "y": top, "width": 1000,
                            "height": min(1100, max(320, bottom - top))}
            page.screenshot(path=path, clip=clip)
            browser.close()
        return path
    except Exception as e:
        print(f"[screenshot] failed {url}: {e}")
        return None

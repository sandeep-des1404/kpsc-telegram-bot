"""Article header screenshot via headless Chromium (Playwright)."""
import os

from . import config


def snap_article(url):
    """Screenshot the top of an article page. Returns path or None."""
    try:
        from playwright.sync_api import sync_playwright
    except ImportError:
        return None
    os.makedirs(config.TMP_DIR, exist_ok=True)
    path = os.path.join(config.TMP_DIR, "shot.png")
    try:
        with sync_playwright() as p:
            browser = p.chromium.launch()
            page = browser.new_page(viewport={"width": 1000, "height": 780},
                                    device_scale_factor=1.4)
            page.goto(url, wait_until="domcontentloaded", timeout=30000)
            page.wait_for_timeout(2500)
            # try to capture the article element; fall back to viewport top
            clip = None
            for sel in ("article", "[role='main']", "main"):
                el = page.query_selector(sel)
                if el:
                    box = el.bounding_box()
                    if box and box["height"] > 200:
                        clip = {"x": 0, "y": max(0, box["y"] - 10),
                                "width": 1000, "height": min(780, box["height"])}
                        break
            page.screenshot(path=path, clip=clip)
            browser.close()
        return path
    except Exception as e:
        print(f"[screenshot] failed {url}: {e}")
        return None

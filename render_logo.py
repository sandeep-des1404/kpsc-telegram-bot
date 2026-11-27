"""Render an SVG logo to PNG via headless Chromium. Usage: py render_logo.py in.svg out.png"""
import os
import sys

from playwright.sync_api import sync_playwright

src, dst = sys.argv[1], sys.argv[2]
with sync_playwright() as p:
    b = p.chromium.launch()
    pg = b.new_page(viewport={"width": 512, "height": 512})
    pg.goto("file:///" + os.path.abspath(src).replace("\\", "/"))
    pg.wait_for_timeout(500)
    pg.screenshot(path=dst, omit_background=False)
    b.close()
print("saved", dst)

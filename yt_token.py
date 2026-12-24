"""One-time helper: mint a YouTube refresh token (Desktop OAuth client).

1) Put YT_CLIENT_ID and YT_CLIENT_SECRET in .env (from Google Cloud:
   APIs & Services -> Credentials -> OAuth client ID -> Desktop app).
2) Run `py yt_token.py` — it opens a Google consent URL in your browser
   and listens on http://localhost:8080 for the redirect automatically.
3) Approve -> the script writes YT_REFRESH_TOKEN into .env.
"""
import os
import sys
import urllib.parse
import webbrowser
from http.server import BaseHTTPRequestHandler, HTTPServer

import requests

SCOPE = ("https://www.googleapis.com/auth/youtube.upload "
         "https://www.googleapis.com/auth/youtube.readonly")
ENV = os.path.join(os.path.dirname(__file__), ".env")


def _env_get(key):
    for line in open(ENV, encoding="utf-8"):
        if line.startswith(key + "="):
            return line.split("=", 1)[1].strip()
    return ""


def _env_set(key, value):
    lines = open(ENV, encoding="utf-8").read().splitlines()
    for i, line in enumerate(lines):
        if line.startswith(key + "="):
            lines[i] = f"{key}={value}"
            break
    else:
        lines.append(f"{key}={value}")
    with open(ENV, "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")
    print(f"[env] {key} written")


class _Catch(BaseHTTPRequestHandler):
    code = None

    def do_GET(self):
        q = urllib.parse.parse_qs(urllib.parse.urlparse(self.path).query)
        _Catch.code = (q.get("code") or [None])[0]
        self.send_response(200)
        self.end_headers()
        self.wfile.write(b"Done - you can close this tab.")

    def log_message(self, *a):
        pass


def main():
    cid, secret = _env_get("YT_CLIENT_ID"), _env_get("YT_CLIENT_SECRET")
    if not cid or not secret:
        sys.exit("put YT_CLIENT_ID and YT_CLIENT_SECRET in .env first")

    url = ("https://accounts.google.com/o/oauth2/v2/auth?"
           + urllib.parse.urlencode({
               "client_id": cid, "redirect_uri": "http://localhost:8080",
               "response_type": "code", "scope": SCOPE,
               "access_type": "offline", "prompt": "consent"}))
    print("opening browser ->", url[:80], "...")
    webbrowser.open(url)

    server = HTTPServer(("localhost", 8080), _Catch)
    server.handle_request()
    code = _Catch.code
    if not code:
        sys.exit("no code received - did the page say access blocked?")

    r = requests.post("https://oauth2.googleapis.com/token", data={
        "client_id": cid, "client_secret": secret, "code": code,
        "grant_type": "authorization_code",
        "redirect_uri": "http://localhost:8080"}, timeout=30)
    print("exchange:", {k: v for k, v in r.json().items() if k != "access_token"})
    tok = r.json().get("refresh_token")
    if not tok:
        sys.exit("no refresh_token returned - rerun (prompt=consent forces one)")
    _env_set("YT_REFRESH_TOKEN", tok)
    print("done - run: py -m src.broadcast --check")


if __name__ == "__main__":
    main()

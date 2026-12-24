"""One-time helper: discover the IG business account id.

After the Unified Login token is in .env as IG_ACCESS_TOKEN (generated in
the app dashboard: Use cases -> Instagram API -> 'Generate access tokens'),
run `py meta_token.py` — it lists the Pages the token can see and writes
IG_BUSINESS_ACCOUNT_ID into .env, then pings the account to confirm.
"""
import os
import sys

import requests

from src import config

G = "https://graph.facebook.com/v21.0"
ENV = os.path.join(os.path.dirname(__file__), ".env")


def _set_env(key, value):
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


def main():
    if not config.IG_ACCESS_TOKEN:
        sys.exit("put the token from 'Generate access tokens' into "
                 ".env as IG_ACCESS_TOKEN first")

    r = requests.get(f"{G}/me/accounts", params={
        "fields": "name,instagram_business_account{id,username}",
        "access_token": config.IG_ACCESS_TOKEN}, timeout=30)
    print("pages:", r.text[:800])
    pages = r.json().get("data", [])
    for page in pages:
        ig = page.get("instagram_business_account") or {}
        if ig.get("id"):
            _set_env("IG_BUSINESS_ACCOUNT_ID", ig["id"])
            print(f"linked IG: @{ig.get('username')} (via page {page.get('name')})")
            return
    if pages:
        print("-> pages found but none shows an instagram_business_account;")
        print("   is spardha_sandesha linked to a page this token can see?")
    else:
        print("-> /me/accounts is empty. If so, get the IG user id from the")
        print("   'Generate access tokens' panel in the app dashboard instead")
        print("   and paste it into .env as IG_BUSINESS_ACCOUNT_ID")


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""
Diagnostic script to check granted token permissions and linked Instagram Business accounts.
"""

import os
import sys
import requests

GRAPH_API_VERSION = "v20.0"
BASE_URL = f"https://graph.facebook.com/{GRAPH_API_VERSION}"
TOKEN = os.getenv("FB_PAGE_ACCESS_TOKEN")

def main():
    if not TOKEN:
        print("[ERROR] FB_PAGE_ACCESS_TOKEN is not set.")
        sys.exit(1)

    # 1. Check granted permissions
    perm_resp = requests.get(
        f"{BASE_URL}/me/permissions",
        params={"access_token": TOKEN},
        timeout=15,
    )
    if perm_resp.status_code == 200:
        perms = perm_resp.json().get("data", [])
        granted = [p["permission"] for p in perms if p.get("status") == "granted"]
        declined = [p["permission"] for p in perms if p.get("status") != "granted"]
        print(f"[PERMISSIONS] Granted: {granted}")
        if declined:
            print(f"[PERMISSIONS] Declined: {declined}")
    else:
        print(f"[PERMISSIONS] Could not fetch /me/permissions: {perm_resp.status_code} {perm_resp.text}")

    # 2. Check Pages and linked Instagram Business Accounts
    acc_resp = requests.get(
        f"{BASE_URL}/me/accounts",
        params={
            "access_token": TOKEN,
            "fields": "id,name,instagram_business_account{id,username,name}",
        },
        timeout=15,
    )
    if acc_resp.status_code == 200:
        pages = acc_resp.json().get("data", [])
        print(f"[PAGES] Found {len(pages)} Page(s):")
        for p in pages:
            ig = p.get("instagram_business_account")
            if ig:
                print(f"  - Page '{p.get('name')}' ({p.get('id')}) -> Linked IG: @{ig.get('username')} (ID: {ig.get('id')}, Name: {ig.get('name')})")
            else:
                print(f"  - Page '{p.get('name')}' ({p.get('id')}) -> No linked Instagram Business account visible")
    else:
        print(f"[PAGES] Could not fetch /me/accounts: {acc_resp.status_code} {acc_resp.text}")

if __name__ == "__main__":
    main()

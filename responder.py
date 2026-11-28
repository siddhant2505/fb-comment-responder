#!/usr/bin/env python3
"""
Facebook Page Automated Comment Responder.
Runs via GitHub Actions on a schedule (e.g., every 10-15 minutes).
Features:
- Rotates 25+ human variations
- Personalizes with commenter's first name
- Skips emoji-only comments
- Never replies to page's own comments (prevents infinite loops)
- Introduces human-like randomized delays (30-90s)
- Promotes link in ~1 in 3 comments (or when requested)
- Caps replies per run to protect page health
- Maintains persistent state in state.json
"""

import os
import sys
import json
import time
import random
import re
from datetime import datetime, timezone, timedelta
import requests

from templates import GENERAL_REPLIES_NO_LINK, REPLIES_WITH_LINK, KEYWORD_TRIGGERS

GRAPH_API_VERSION = "v20.0"
BASE_URL = f"https://graph.facebook.com/{GRAPH_API_VERSION}"
STATE_FILE = "state.json"

# Configuration from Environment Variables / GitHub Secrets
PAGE_ACCESS_TOKEN = os.getenv("FB_PAGE_ACCESS_TOKEN")
PAGE_ID = os.getenv("FB_PAGE_ID")
TARGET_LINK = os.getenv("TARGET_LINK", "")
MAX_REPLIES_PER_RUN = int(os.getenv("MAX_REPLIES_PER_RUN", "5"))
MIN_DELAY_SECONDS = int(os.getenv("MIN_DELAY_SECONDS", "30"))
MAX_DELAY_SECONDS = int(os.getenv("MAX_DELAY_SECONDS", "90"))
REPLY_PROBABILITY = float(os.getenv("REPLY_PROBABILITY", "0.65"))  # Reply to ~65% of regular comments
LINK_RATIO = float(os.getenv("LINK_RATIO", "0.33"))  # ~1 in 3 replies include the link
DRY_RUN = os.getenv("DRY_RUN", "false").lower() in ("true", "1", "yes")

# Regex to detect emoji-only or non-text comments
EMOJI_PATTERN = re.compile(
    "["
    "\U0001F600-\U0001F64F"  # emoticons
    "\U0001F300-\U0001F5FF"  # symbols & pictographs
    "\U0001F680-\U0001F6FF"  # transport & map symbols
    "\U0001F1E0-\U0001F1FF"  # flags (iOS)
    "\U00002702-\U000027B0"
    "\U000024C2-\U0001F251"
    "\U0001F900-\U0001F9FF"  # supplemental symbols
    "\U0001FA70-\U0001FAFF"
    "\U00002600-\U000026FF"
    "]+",
    flags=re.UNICODE
)

def load_state():
    """Load previously processed comment IDs."""
    if os.path.exists(STATE_FILE):
        try:
            with open(STATE_FILE, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception as e:
            print(f"[WARN] Failed to read {STATE_FILE}, initializing fresh: {e}")
    return {"last_run": None, "processed_ids": []}

def save_state(state):
    """Save processed comments back to state file, retaining last 2000 IDs."""
    if len(state["processed_ids"]) > 2000:
        state["processed_ids"] = state["processed_ids"][-2000:]
    state["last_run"] = datetime.now(timezone.utc).isoformat()
    with open(STATE_FILE, "w", encoding="utf-8") as f:
        json.dump(state, f, indent=2)

def is_emoji_only(text):
    """Check if comment contains only emojis, spaces, and punctuation."""
    cleaned = EMOJI_PATTERN.sub("", text)
    cleaned = re.sub(r"[\s\.,!?:;\-_+='\"()/#*~]+", "", cleaned)
    return len(cleaned) == 0

def get_first_name(user_data):
    """Extract first name from Facebook user profile or comment 'from' field."""
    if not user_data:
        return "there"
    name = user_data.get("name", "").strip()
    if not name:
        return "there"
    parts = name.split()
    return parts[0] if parts else "there"

def matches_keyword(message):
    """Determine if comment contains inquiry keywords."""
    msg_lower = message.lower()
    return any(re.search(rf"\b{re.escape(kw)}\b", msg_lower) for kw in KEYWORD_TRIGGERS) or "?" in msg_lower

def choose_reply(comment_text, first_name):
    """Select appropriate reply template respecting link ratio and keywords."""
    wants_info = matches_keyword(comment_text)
    
    # If commenter asked for link/info or random ratio falls within LINK_RATIO (and link is set)
    include_link = TARGET_LINK and (wants_info or (random.random() < LINK_RATIO))
    
    if include_link:
        template = random.choice(REPLIES_WITH_LINK)
        reply = template.format(name=first_name, link=TARGET_LINK)
    else:
        template = random.choice(GENERAL_REPLIES_NO_LINK)
        reply = template.format(name=first_name)

    if first_name == "there":
        reply = reply.replace(", there!", "!").replace(", there,", ",").replace("you there!", "you!")
    return reply

def get_page_info():
    """Verify access token and fetch page ID/name. Supports both Page tokens and User tokens."""
    global PAGE_ACCESS_TOKEN

    # Check if this is a User/System User token with access to /me/accounts
    accounts_url = f"{BASE_URL}/me/accounts"
    acc_resp = requests.get(
        accounts_url,
        params={"access_token": PAGE_ACCESS_TOKEN, "fields": "id,name,access_token"},
        timeout=15,
    )
    if acc_resp.status_code == 200:
        pages = acc_resp.json().get("data", [])
        if pages:
            target = next((p for p in pages if PAGE_ID and p.get("id") == PAGE_ID), pages[0])
            if target.get("access_token"):
                PAGE_ACCESS_TOKEN = target["access_token"]
            print(f"[INFO] Resolved Page from /me/accounts: '{target.get('name')}' (ID: {target.get('id')})")
            return {"id": target.get("id"), "name": target.get("name")}

    # Otherwise treat as a direct Page Access Token
    url = f"{BASE_URL}/me"
    params = {"access_token": PAGE_ACCESS_TOKEN, "fields": "id,name"}
    resp = requests.get(url, params=params, timeout=15)
    if resp.status_code != 200:
        print(f"[ERROR] Failed to fetch Page details: {resp.status_code} {resp.text}")
        return None
    return resp.json()

def fetch_recent_posts(page_id):
    """Fetch recent feed posts along with top comments."""
    url = f"{BASE_URL}/{page_id}/feed"
    params = {
        "access_token": PAGE_ACCESS_TOKEN,
        "fields": "id,created_time,message,comments.limit(30){id,created_time,message,from,comment_count}",
        "limit": 10
    }
    resp = requests.get(url, params=params, timeout=20)
    if resp.status_code != 200:
        print(f"[ERROR] Failed to fetch feed posts: {resp.status_code} {resp.text}")
        return []
    data = resp.json()
    return data.get("data", [])

def post_reply(comment_id, message):
    """Post comment reply using Graph API."""
    if DRY_RUN:
        print(f"[DRY-RUN] Would post reply to {comment_id}: \"{message}\"")
        return True

    url = f"{BASE_URL}/{comment_id}/comments"
    data = {
        "message": message,
        "access_token": PAGE_ACCESS_TOKEN
    }
    resp = requests.post(url, data=data, timeout=20)
    if resp.status_code == 200:
        print(f"[SUCCESS] Replied to comment {comment_id}")
        return True
    else:
        print(f"[ERROR] Reply failed on {comment_id}: {resp.status_code} {resp.text}")
        return False

def main():
    print(f"--- Facebook Page Auto-Responder Started at {datetime.now(timezone.utc).isoformat()} ---")
    
    if not PAGE_ACCESS_TOKEN:
        print("[CRITICAL] FB_PAGE_ACCESS_TOKEN secret is not set! Exiting.")
        sys.exit(1)

    page_info = get_page_info()
    if not page_info:
        print("[CRITICAL] Unable to validate Page credentials. Check FB_PAGE_ACCESS_TOKEN.")
        sys.exit(1)

    resolved_page_id = PAGE_ID or page_info.get("id")
    page_name = page_info.get("name", "Unknown Page")
    print(f"[INFO] Operating on Page: '{page_name}' (ID: {resolved_page_id})")

    state = load_state()
    processed_set = set(state.get("processed_ids", []))
    is_initial_run = len(processed_set) == 0

    posts = fetch_recent_posts(resolved_page_id)
    if not posts:
        print("[INFO] No recent posts found on Page feed.")
        save_state(state)
        return

    # Collect eligible comments
    unprocessed_comments = []
    
    for post in posts:
        comments_obj = post.get("comments", {})
        comments_list = comments_obj.get("data", [])
        
        for c in comments_list:
            cid = c.get("id")
            if not cid or cid in processed_set:
                continue

            # Check author - Never reply to our own page!
            author = c.get("from", {})
            author_id = author.get("id")
            if author_id and author_id == resolved_page_id:
                # Mark as processed so we don't look at our own remarks again
                processed_set.add(cid)
                continue

            msg = c.get("message", "").strip()
            if not msg:
                processed_set.add(cid)
                continue

            unprocessed_comments.append((post.get("id"), c))

    print(f"[INFO] Discovered {len(unprocessed_comments)} new comments.")

    # Guard against initial run flooding: if state is empty, initialize without spamming old posts
    if is_initial_run and len(unprocessed_comments) > 5:
        print(f"[INFO] Initial run detected with {len(unprocessed_comments)} historical comments.")
        print("[INFO] Seeding state with existing comments to prevent spamming past history. Only the 2 most recent comments will be replied to.")
        # Mark all except the 2 newest as processed
        for _, c in unprocessed_comments[:-2]:
            processed_set.add(c.get("id"))
        unprocessed_comments = unprocessed_comments[-2:]

    replies_count = 0

    for post_id, c in unprocessed_comments:
        if replies_count >= MAX_REPLIES_PER_RUN:
            print(f"[INFO] Reached cap of {MAX_REPLIES_PER_RUN} replies for this run. Remaining comments will be handled on next schedule.")
            break

        cid = c.get("id")
        msg = c.get("message", "")
        author = c.get("from", {})
        first_name = get_first_name(author)

        # Rule 1: Skip emoji-only comments
        if is_emoji_only(msg):
            print(f"[SKIP] Comment {cid} is emoji-only ('{msg}'). Skipping.")
            processed_set.add(cid)
            continue

        # Rule 2: Non-keyword probability filter (don't reply to literally every comment)
        has_keywords = matches_keyword(msg)
        if not has_keywords and random.random() > REPLY_PROBABILITY:
            print(f"[SKIP] Comment {cid} skipped by random probability gate (~{int(REPLY_PROBABILITY*100)}% target).")
            processed_set.add(cid)
            continue

        # Pick reply text
        reply_body = choose_reply(msg, first_name)
        print(f"[REPLYING] To {first_name} on comment {cid}: '{reply_body}'")

        # Post the reply
        success = post_reply(cid, reply_body)
        if success:
            processed_set.add(cid)
            replies_count += 1

            # Rule 3: Human-like delay between replies (30-90s)
            if replies_count < MAX_REPLIES_PER_RUN and replies_count < len(unprocessed_comments):
                delay = random.randint(MIN_DELAY_SECONDS, MAX_DELAY_SECONDS)
                if DRY_RUN:
                    print(f"[DRY-RUN] Would delay {delay}s before next reply.")
                else:
                    print(f"[DELAY] Waiting {delay}s before next reply to maintain natural cadence...")
                    time.sleep(delay)
        else:
            # If posting failed, mark as processed to prevent getting stuck in error loop
            processed_set.add(cid)

    # Save state
    state["processed_ids"] = list(processed_set)
    save_state(state)
    print(f"[COMPLETE] Run finished. Replied to {replies_count} comments. State saved.")

if __name__ == "__main__":
    main()

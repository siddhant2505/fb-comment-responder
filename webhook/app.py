"""
Optional Webhook Server for Real-Time Event Processing (FastAPI).
Can be deployed to Render, Railway, Vercel, or Fly.io.
"""

import os
import random
from fastapi import FastAPI, Request, Response, HTTPException
import requests
from templates import GENERAL_REPLIES_NO_LINK, REPLIES_WITH_LINK, KEYWORD_TRIGGERS
from responder import is_emoji_only, get_first_name, choose_reply

app = FastAPI(title="Facebook Webhook Auto Responder")

VERIFY_TOKEN = os.getenv("FB_VERIFY_TOKEN", "my_secure_verify_token")
PAGE_ACCESS_TOKEN = os.getenv("FB_PAGE_ACCESS_TOKEN")
PAGE_ID = os.getenv("FB_PAGE_ID")
TARGET_LINK = os.getenv("TARGET_LINK", "")

@app.get("/webhook")
async def verify_webhook(request: Request):
    """Meta Webhook verification handshake."""
    params = request.query_params
    mode = params.get("hub.mode")
    token = params.get("hub.verify_token")
    challenge = params.get("hub.challenge")

    if mode == "subscribe" and token == VERIFY_TOKEN:
        print("[INFO] Webhook subscription verified successfully.")
        return Response(content=challenge, media_type="text/plain")
    raise HTTPException(status_code=403, detail="Verification token mismatch")

@app.post("/webhook")
async def handle_event(request: Request):
    """Receives real-time comment webhooks from Facebook."""
    payload = await request.json()
    
    if payload.get("object") != "page":
        return {"status": "ignored"}

    for entry in payload.get("entry", []):
        for change in entry.get("changes", []):
            field = change.get("field")
            value = change.get("value", {})
            
            # We are interested in comment additions
            if field == "feed" and value.get("item") == "comment" and value.get("verb") == "add":
                comment_id = value.get("comment_id")
                sender_id = value.get("from", {}).get("id")
                sender_name = value.get("from", {}).get("name", "there")
                message = value.get("message", "")

                # Never reply to our own comments
                if sender_id and sender_id == PAGE_ID:
                    continue

                if is_emoji_only(message):
                    continue

                first_name = sender_name.split()[0] if sender_name else "there"
                reply_body = choose_reply(message, first_name)

                # Post reply
                url = f"https://graph.facebook.com/v20.0/{comment_id}/comments"
                requests.post(url, data={"message": reply_body, "access_token": PAGE_ACCESS_TOKEN}, timeout=10)

    return {"status": "processed"}

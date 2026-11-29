#!/usr/bin/env python3
"""Upload epNN/video.mp4 to YouTube (Shorts) via YouTube Data API v3, resumable upload.
Usage: post_youtube.py epNN  (epNN/youtube.txt: line 1 = title, rest = description;
       first line "DRYRUN" = only verify credentials)
Env: YT_CLIENT_ID, YT_CLIENT_SECRET, YT_REFRESH_TOKEN"""
import os, sys, json, urllib.request, urllib.parse, urllib.error

ep = sys.argv[1]
secrets = [os.environ.get(k, "") for k in ("YT_CLIENT_ID", "YT_CLIENT_SECRET", "YT_REFRESH_TOKEN")]
def red(s):
    for v in secrets:
        if v: s = s.replace(v, "***")
    return s
def call(req):
    try:
        with urllib.request.urlopen(req, timeout=600) as r:
            return r.status, dict(r.headers), r.read()
    except urllib.error.HTTPError as e:
        print("HTTP", e.code, red(e.read().decode()[:600])); sys.exit(1)

cid, csec, rt = secrets
print("client_id len", len(cid), "starts", repr(cid[:14]), "ends", repr(cid[-24:]), "secret len", len(csec), "refresh len", len(rt))
if not all(secrets): print("Missing YT_* secrets"); sys.exit(1)
_, _, b = call(urllib.request.Request("https://oauth2.googleapis.com/token", data=urllib.parse.urlencode(
    {"client_id": cid, "client_secret": csec, "refresh_token": rt, "grant_type": "refresh_token"}).encode()))
tok = json.loads(b)["access_token"]
print("Got access token.")

lines = open(f"{ep}/youtube.txt", encoding="utf-8").read().strip().split("\n")
title = lines[0].strip()
if title.startswith("DRYRUN"):
    print("DRY RUN OK: YouTube credentials work; nothing uploaded."); sys.exit(0)
desc = "\n".join(lines[1:]).strip()
meta = {"snippet": {"title": title[:100], "description": desc, "categoryId": "19"},
        "status": {"privacyStatus": "public", "selfDeclaredMadeForKids": False}}
data = open(f"{ep}/video.mp4", "rb").read()
_, h, _ = call(urllib.request.Request(
    "https://www.googleapis.com/upload/youtube/v3/videos?uploadType=resumable&part=snippet,status",
    data=json.dumps(meta).encode(), headers={"Authorization": "Bearer " + tok,
    "Content-Type": "application/json", "X-Upload-Content-Type": "video/mp4",
    "X-Upload-Content-Length": str(len(data))}))
loc = h.get("Location") or h.get("location")
_, _, b = call(urllib.request.Request(loc, data=data, method="PUT",
    headers={"Authorization": "Bearer " + tok, "Content-Type": "video/mp4"}))
j = json.loads(b)
print("YouTube video uploaded, id:", j["id"], "privacy:", j.get("status", {}).get("privacyStatus"))

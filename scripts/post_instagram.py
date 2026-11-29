#!/usr/bin/env python3
"""Publish epNN/video.mp4 as an Instagram Reel via the Instagram Graph API.
Usage: post_instagram.py epNN   (caption in epNN/instagram.txt)
Env: FB_PAGE_TOKEN (system-user token with instagram_basic + instagram_content_publish)
     IG_USER_ID (optional, defaults to @world.without.passport)"""
import os, sys, time, json, urllib.request, urllib.parse, urllib.error

GRAPH = os.environ.get("GRAPH_VERSION", "v27.0")
IG_ID = os.environ.get("IG_USER_ID") or "17841440598264366"
REPO = "ajistan00008-ux/wwp-daily-video"; BRANCH = "main"
TOKEN = os.environ["FB_PAGE_TOKEN"]

def call(path, params=None, method="POST"):
    params = dict(params or {}); params["access_token"] = TOKEN
    data = urllib.parse.urlencode(params).encode()
    url = f"https://graph.facebook.com/{GRAPH}/{path}"
    req = urllib.request.Request(url + ("?" + data.decode() if method == "GET" else ""),
                                 data=None if method == "GET" else data, method=method)
    try:
        with urllib.request.urlopen(req, timeout=120) as r:
            return json.load(r)
    except urllib.error.HTTPError as e:
        body = e.read().decode().replace(TOKEN, "***")
        sys.exit(f"Graph error {e.code}: {body[:600]}")

ep = sys.argv[1]
cap_file = f"{ep}/instagram.txt"
if not os.path.exists(cap_file):
    print("no instagram.txt, skipping"); sys.exit(0)
caption = open(cap_file, encoding="utf-8").read().strip()
DRY = caption.startswith("DRYRUN")
base = f"https://raw.githubusercontent.com/{REPO}/{BRANCH}/{ep}"
params = {"media_type": "REELS", "video_url": f"{base}/video.mp4",
          "caption": caption, "share_to_feed": "true"}
if os.path.exists(f"{ep}/thumb.png"):
    pass  # cover_url only accepts JPEG; skip PNG thumb
c = call(f"{IG_ID}/media", params)
cid = c["id"]; print("container", cid)
for i in range(60):
    time.sleep(10)
    s = call(cid, {"fields": "status_code,status"}, "GET")
    print("status:", s.get("status_code"), s.get("status", ""))
    if s.get("status_code") == "FINISHED": break
    if s.get("status_code") in ("ERROR", "EXPIRED"): sys.exit("container failed: " + json.dumps(s))
else:
    sys.exit("timed out waiting for container")
if DRY:
    print("DRY RUN OK: Instagram accepted the video; not published."); sys.exit(0)
p = call(f"{IG_ID}/media_publish", {"creation_id": cid})
print("published media id", p.get("id"))
print("Instagram Reel is live.")

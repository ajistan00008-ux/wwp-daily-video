#!/usr/bin/env python3
"""Publish an episode as a Facebook Page Reel through Meta's Graph API (free).

Usage: post_facebook.py epNN
Reads epNN/facebook.txt (the caption). Skips quietly if that file is missing, so
the daily run controls whether Facebook is posted here or elsewhere (no duplicates).
Secrets (GitHub Actions): FB_PAGE_ID, FB_PAGE_TOKEN. Never printed.
"""
import json, os, sys, time, urllib.parse, urllib.request, urllib.error

GRAPH = os.environ.get("GRAPH_VERSION", "v27.0")
REPO = os.environ.get("GITHUB_REPOSITORY", "ajistan00008-ux/wwp-daily-video")
BRANCH = os.environ.get("GITHUB_REF_NAME", "main")


def call(url, data=None, headers=None, method="POST"):
    body = urllib.parse.urlencode(data).encode() if data is not None else None
    req = urllib.request.Request(url, data=body, headers=headers or {}, method=method)
    try:
        with urllib.request.urlopen(req, timeout=120) as r:
            return json.loads(r.read().decode() or "{}")
    except urllib.error.HTTPError as e:
        msg = e.read().decode(errors="replace")
        for k in ("FB_PAGE_TOKEN", "_PAGE_ACCESS"):
            t = os.environ.get(k, "")
            if t:
                msg = msg.replace(t, "***")
        sys.exit(f"Graph API error {e.code}: {msg}")


def main():
    if len(sys.argv) != 2:
        sys.exit("usage: post_facebook.py epNN")
    ep = sys.argv[1].strip("/")
    cap_file = os.path.join(ep, "facebook.txt")
    if not os.path.exists(cap_file):
        print(f"{cap_file} not found - Facebook is handled elsewhere for {ep}; nothing to do.")
        return
    caption = open(cap_file, encoding="utf-8").read().strip()
    page_id = os.environ["FB_PAGE_ID"]
    token = os.environ["FB_PAGE_TOKEN"]
    # FB_PAGE_TOKEN may be a system-user token; exchange it for the Page's own token.
    try:
        pg = call(f"https://graph.facebook.com/{GRAPH}/{page_id}?fields=access_token&access_token="
                  + urllib.parse.quote(token), None, None, "GET")
        if pg.get("access_token"):
            token = pg["access_token"]
            os.environ["_PAGE_ACCESS"] = token
            print("using Page access token derived from FB_PAGE_TOKEN")
    except SystemExit as e:
        print("page-token exchange failed, using FB_PAGE_TOKEN directly:", str(e)[:200])
    video_url = f"https://raw.githubusercontent.com/{REPO}/{BRANCH}/{ep}/video.mp4"

    # 1) start an upload session
    start = call(f"https://graph.facebook.com/{GRAPH}/{page_id}/video_reels",
                 {"upload_phase": "start", "access_token": token})
    video_id, upload_url = start["video_id"], start["upload_url"]
    print("upload session started, video_id", video_id)

    # 2) tell Facebook to fetch the hosted file
    up = call(upload_url, None,
              {"Authorization": f"OAuth {token}", "file_url": video_url})
    print("upload response:", up)

    # 3) finish and publish
    fin = call(f"https://graph.facebook.com/{GRAPH}/{page_id}/video_reels",
               {"upload_phase": "finish", "video_id": video_id,
                "video_state": "PUBLISHED", "description": caption,
                "access_token": token})
    print("finish response:", fin)

    # 4) poll status
    for _ in range(30):
        st = call(f"https://graph.facebook.com/{GRAPH}/{video_id}?fields=status&access_token="
                  + urllib.parse.quote(token), None, None, "GET")
        phase = st.get("status", {}).get("video_status")
        print("status:", phase)
        if phase in ("ready", "published"):
            print("Facebook Reel is live.")
            return
        if phase in ("error", "expired"):
            sys.exit(f"Facebook processing failed: {st}")
        time.sleep(20)
    sys.exit("Timed out waiting for Facebook to process the Reel.")


if __name__ == "__main__":
    main()

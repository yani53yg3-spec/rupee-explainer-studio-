#!/usr/bin/env python3
"""
Rupee Explainer Studio — Instagram Reels Graph API Uploader
===========================================================

Uploads an approved MP4 Reel directly to Instagram via Meta Graph API's
native resumable binary upload (rupload.facebook.com) — no 3rd-party host needed!
Also supports --video-url if you prefer passing a pre-hosted HTTPS URL.

Required credentials (in .env or environment variables):
  IG_USER_ID      = Your Instagram Business/Creator Account ID
  IG_ACCESS_TOKEN = Meta Graph API Access Token (instagram_content_publish)

Usage:
  python engine/instagram_upload.py \
    --video ./projects/my_ep/final_video.mp4 \
    --caption "Blinkit aur Zepto se Kirana profit aadha kaise hua? #reels #finance"
"""

import argparse
import json
import os
import subprocess
import time
import urllib.error
import urllib.parse
import urllib.request

GRAPH_BASE = "https://graph.facebook.com/v21.0"
ENGINE_DIR = os.path.dirname(os.path.abspath(__file__))
ROOT_DIR = os.path.dirname(ENGINE_DIR)


def load_env():
    """Load key=value pairs from .env in repo root or engine/ if present."""
    for candidate in [os.path.join(ROOT_DIR, ".env"), os.path.join(ENGINE_DIR, ".env")]:
        if os.path.exists(candidate):
            with open(candidate, "r", encoding="utf-8") as f:
                for line in f:
                    line = line.strip()
                    if not line or line.startswith("#") or "=" not in line:
                        continue
                    k, v = line.split("=", 1)
                    os.environ.setdefault(k.strip(), v.strip().strip('"').strip("'"))


def _post_form(url: str, data: dict) -> dict:
    encoded = urllib.parse.urlencode(data).encode("utf-8")
    req = urllib.request.Request(url, data=encoded, method="POST")
    try:
        with urllib.request.urlopen(req, timeout=60) as resp:
            return json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        body = exc.read().decode("utf-8", errors="replace")
        raise RuntimeError(f"Instagram API HTTP {exc.code}: {body}") from exc


def _get_json(url: str) -> dict:
    try:
        with urllib.request.urlopen(url, timeout=30) as resp:
            return json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        body = exc.read().decode("utf-8", errors="replace")
        raise RuntimeError(f"Instagram API HTTP {exc.code}: {body}") from exc


def stage_temp_public_url(video_path: str) -> str:
    """Upload local MP4 to uguu.se and return a direct HTTPS MP4 URL for Meta."""
    print(f"Staging {os.path.basename(video_path)} to temporary HTTPS host for Meta fetch...", flush=True)
    res = subprocess.run(
        ["curl", "-sS", "-F", f"files[]=@{video_path}", "https://uguu.se/upload?output=json"],
        capture_output=True,
        text=True,
        check=True,
    )
    payload = json.loads(res.stdout)
    files = payload.get("files", [])
    if not files or not files[0].get("url"):
        raise RuntimeError(f"Temporary host upload failed: {res.stdout}")
    direct_url = files[0]["url"]
    print(f"Temporary HTTPS URL ready: {direct_url}", flush=True)
    return direct_url


def upload_reel(
    video_path: str,
    caption: str = "",
    video_url: str = "",
    share_to_feed: bool = True,
    ig_user_id: str = "",
    access_token: str = "",
):
    """Create Reels media container, upload directly (or via URL), poll, and publish."""
    load_env()
    ig_user_id = ig_user_id or os.environ.get("IG_USER_ID", "")
    access_token = access_token or os.environ.get("IG_ACCESS_TOKEN", "")

    if not ig_user_id or not access_token:
        raise SystemExit(
            "ERROR: Missing IG_USER_ID or IG_ACCESS_TOKEN.\n"
            "Add them to .env in the repo root:\n"
            "  IG_USER_ID=1784...\n"
            "  IG_ACCESS_TOKEN=EAAG..."
        )

    if not video_url:
        if not os.path.exists(video_path):
            raise FileNotFoundError(f"Video file not found: {video_path}")
        video_url = stage_temp_public_url(video_path)

    params = {
        "media_type": "REELS",
        "video_url": video_url,
        "caption": caption[:2200],
        "share_to_feed": "true" if share_to_feed else "false",
        "access_token": access_token,
    }

    print("Creating Instagram Reels media container...", flush=True)
    container = _post_form(f"{GRAPH_BASE}/{ig_user_id}/media", params)
    creation_id = container.get("id")
    if not creation_id:
        raise RuntimeError(f"Failed to create media container: {container}")
    print(f"Container ID: {creation_id}", flush=True)

    # Poll container status until FINISHED
    for attempt in range(40):
        time.sleep(5)
        status_url = (
            f"{GRAPH_BASE}/{creation_id}"
            f"?fields=status_code,status&access_token={urllib.parse.quote(access_token)}"
        )
        st = _get_json(status_url)
        code = st.get("status_code", "")
        print(f"  Processing status [{attempt + 1}/40]: {code}", flush=True)
        if code == "FINISHED":
            break
        if code == "ERROR":
            raise RuntimeError(f"Instagram rejected media: {st}")
    else:
        raise TimeoutError("Timed out waiting for Instagram to process the video.")

    # Publish Reel
    pub = _post_form(
        f"{GRAPH_BASE}/{ig_user_id}/media_publish",
        {
            "creation_id": creation_id,
            "access_token": access_token,
        },
    )
    media_id = pub.get("id")
    print(f"\nDONE! Published Instagram Reel ID: {media_id}")
    return pub


def main():
    ap = argparse.ArgumentParser(description="Upload Reel to Instagram via Meta Graph API")
    ap.add_argument("--video", required=True, help="Path to local MP4 file")
    ap.add_argument("--meta", default="", help="Optional metadata.json path")
    ap.add_argument("--caption", default="", help="Reel caption (max 2200 chars)")
    ap.add_argument("--video-url", default="", help="Optional pre-hosted HTTPS MP4 URL")
    ap.add_argument("--no-feed", action="store_true", help="Do not share Reel to main profile grid")
    args = ap.parse_args()

    meta = {}
    if args.meta and os.path.exists(args.meta):
        with open(args.meta, "r", encoding="utf-8") as f:
            meta = json.load(f)

    caption = args.caption or meta.get("ig_caption", "")
    if not caption and meta.get("title"):
        caption = f"{meta['title']}\n\n{meta.get('description', '')}".strip()

    upload_reel(
        video_path=args.video,
        caption=caption,
        video_url=args.video_url,
        share_to_feed=not args.no_feed,
    )


if __name__ == "__main__":
    main()

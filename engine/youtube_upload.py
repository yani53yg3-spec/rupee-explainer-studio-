#!/usr/bin/env python3
"""
Rupee Explainer Studio — YouTube Data API v3 Uploader & Scheduler
=================================================================

Uploads an approved MP4 video (or YouTube Short) with title, description, tags,
and optional scheduled publish time.

Usage:
  python engine/youtube_upload.py \
    --video ./projects/my_ep/final_video.mp4 \
    --title "Blinkit vs Kirana: Profit Aadha Kaise Hua? #Shorts" \
    --description "..." \
    --tags "finance,business,kirana,blinkit,shorts" \
    --schedule "2026-11-30T18:00:00+05:30"
"""

import argparse
import json
import os
import sys

from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build
from googleapiclient.http import MediaFileUpload

SCOPES = ["https://www.googleapis.com/auth/youtube.upload"]
ENGINE_DIR = os.path.dirname(os.path.abspath(__file__))


def get_authenticated_service(client_secret_path: str, token_path: str):
    """Authenticate via OAuth2 and cache refreshable credentials in token.json."""
    creds = None
    if os.path.exists(token_path):
        creds = Credentials.from_authorized_user_file(token_path, SCOPES)

    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            creds.refresh(Request())
        else:
            if not os.path.exists(client_secret_path):
                raise FileNotFoundError(
                    f"Missing OAuth client secret at: {client_secret_path}\n"
                    "Download client_secret.json from Google Cloud Console (YouTube Data API v3) "
                    "and place it in engine/client_secret.json."
                )
            flow = InstalledAppFlow.from_client_secrets_file(client_secret_path, SCOPES)
            creds = flow.run_local_server(port=0)
        with open(token_path, "w", encoding="utf-8") as token_file:
            token_file.write(creds.to_json())

    return build("youtube", "v3", credentials=creds)


def upload_video(
    video_path: str,
    title: str,
    description: str = "",
    tags: list[str] | None = None,
    category_id: str = "27",
    privacy: str = "private",
    schedule: str = "",
    made_for_kids: bool = False,
    client_secret_path: str = "",
    token_path: str = "",
):
    """Upload MP4 to YouTube with resumable chunks and optional publishAt schedule."""
    if not os.path.exists(video_path):
        raise FileNotFoundError(f"Video file not found: {video_path}")

    client_secret_path = client_secret_path or os.path.join(ENGINE_DIR, "client_secret.json")
    token_path = token_path or os.path.join(ENGINE_DIR, "token.json")

    youtube = get_authenticated_service(client_secret_path, token_path)

    status_body = {
        "selfDeclaredMadeForKids": made_for_kids,
    }
    if schedule:
        # YouTube requires privacyStatus="private" when setting publishAt
        status_body["privacyStatus"] = "private"
        status_body["publishAt"] = schedule
    else:
        status_body["privacyStatus"] = privacy

    body = {
        "snippet": {
            "title": title[:100],
            "description": description[:5000],
            "tags": tags or [],
            "categoryId": category_id,
        },
        "status": status_body,
    }

    media = MediaFileUpload(video_path, chunksize=1024 * 1024, resumable=True, mimetype="video/mp4")
    request = youtube.videos().insert(part="snippet,status", body=body, media_body=media)

    print(f"Uploading: {video_path}")
    print(f"Title    : {body['snippet']['title']}")
    print(f"Status   : {status_body}")

    response = None
    while response is None:
        status, response = request.next_chunk()
        if status:
            print(f"  Upload progress: {int(status.progress() * 100)}%", flush=True)

    video_id = response.get("id")
    print(f"\nDONE! Uploaded YouTube Video ID: {video_id}")
    print(f"URL: https://youtube.com/shorts/{video_id}")
    return response


def main():
    ap = argparse.ArgumentParser(description="Upload & schedule video to YouTube via Data API v3")
    ap.add_argument("--video", required=True, help="Path to MP4 file")
    ap.add_argument("--meta", default="", help="Optional metadata.json path")
    ap.add_argument("--title", default="", help="Video title (max 100 chars)")
    ap.add_argument("--description", default="", help="Video description")
    ap.add_argument("--tags", default="", help="Comma-separated tags")
    ap.add_argument("--category", default="27", help="YouTube category ID (27=Education)")
    ap.add_argument("--privacy", choices=["private", "unlisted", "public"], default="private")
    ap.add_argument("--schedule", default="", help="ISO-8601 publishAt timestamp, e.g. 2026-11-30T18:00:00+05:30")
    ap.add_argument("--client-secret", default="", help="Path to client_secret.json")
    ap.add_argument("--token", default="", help="Path to token.json")
    args = ap.parse_args()

    meta = {}
    if args.meta and os.path.exists(args.meta):
        with open(args.meta, "r", encoding="utf-8") as f:
            meta = json.load(f)

    title = args.title or meta.get("title", "")
    if not title:
        raise SystemExit("ERROR: --title is required (or provide it in metadata.json)")

    description = args.description or meta.get("description", "")
    raw_tags = args.tags or meta.get("tags", [])
    if isinstance(raw_tags, str):
        tags = [t.strip() for t in raw_tags.split(",") if t.strip()]
    else:
        tags = [str(t).strip() for t in raw_tags if str(t).strip()]

    privacy = meta.get("privacy", args.privacy) if not args.privacy else args.privacy
    schedule = args.schedule or meta.get("schedule", "")

    upload_video(
        video_path=args.video,
        title=title,
        description=description,
        tags=tags,
        category_id=args.category or meta.get("category", "27"),
        privacy=privacy,
        schedule=schedule,
        client_secret_path=args.client_secret,
        token_path=args.token,
    )


if __name__ == "__main__":
    main()

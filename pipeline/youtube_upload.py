"""Upload an approved video to YouTube, scheduled to go public at the next publish time (config.json, IST).

    python pipeline/youtube_upload.py <video.mp4> <content.json>

Needs env YT_CLIENT_ID, YT_CLIENT_SECRET, YT_REFRESH_TOKEN (GitHub secrets). Prints the video URL.
"""
import json
import os
import subprocess
import sys
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path

from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build
from googleapiclient.http import MediaFileUpload

ROOT = Path(__file__).resolve().parents[1]
IST = timezone(timedelta(hours=5, minutes=30))


def next_publish_time(now: datetime, hhmm: str) -> datetime:
    """Today at hh:mm IST if that is still 20+ minutes away, else tomorrow."""
    h, m = map(int, hhmm.split(":"))
    t = now.astimezone(IST).replace(hour=h, minute=m, second=0, microsecond=0)
    return t if t - now > timedelta(minutes=20) else t + timedelta(days=1)


def youtube():
    creds = Credentials(None, refresh_token=os.environ["YT_REFRESH_TOKEN"], token_uri="https://oauth2.googleapis.com/token",
                        client_id=os.environ["YT_CLIENT_ID"], client_secret=os.environ["YT_CLIENT_SECRET"])
    return build("youtube", "v3", credentials=creds, cache_discovery=False)


def set_cover(api, video_id: str, cover: str) -> None:
    api.thumbnails().set(videoId=video_id, media_body=MediaFileUpload(cover, mimetype="image/jpeg")).execute(num_retries=3)


def set_short_cover(api, video_id: str, cover: str, tries: int = 60, pause: float = 15) -> None:
    """YouTube ignores a Short's cover until it has finished processing the video, so wait for that (up to 15 minutes)."""
    for _ in range(tries):
        items = api.videos().list(part="processingDetails", id=video_id).execute(num_retries=3)["items"]
        if items and items[0]["processingDetails"]["processingStatus"] == "succeeded":
            break
        time.sleep(pause)
    set_cover(api, video_id, cover)
    print(f"cover set: {video_id}")


def main(video: str, content_path: str) -> None:
    content = json.loads(Path(content_path).read_text(encoding="utf-8"))
    cfg = json.loads((ROOT / "config.json").read_text(encoding="utf-8"))
    yt = content["youtube"]
    when = next_publish_time(datetime.now(timezone.utc), cfg["publish_time_ist"])
    api = youtube()
    body = {
        "snippet": {"title": yt["title"], "description": yt["description"], "tags": yt["tags"], "categoryId": "27",
                    "defaultLanguage": content["lang"], "defaultAudioLanguage": content["lang"]},
        # private + publishAt = YouTube makes it public by itself at that time
        "status": {"privacyStatus": "private", "publishAt": when.astimezone(timezone.utc).isoformat().replace("+00:00", "Z"),
                   "selfDeclaredMadeForKids": False},
    }
    req = api.videos().insert(part="snippet,status", body=body, media_body=MediaFileUpload(video, mimetype="video/mp4", resumable=True, chunksize=8 << 20))
    resp = None
    while resp is None:
        _, resp = req.next_chunk()
    cover = Path(video).with_suffix(".jpg")
    if cover.exists():
        try:
            if content.get("format") == "long":
                set_cover(api, resp["id"], str(cover))
            else:
                # In the background, so the caller records the upload at once: a job killed while waiting would upload it twice.
                # shortcut: a job that ends right after this loses the cover (GitHub `ok` replies); wait here if that is used again
                with open(cover.with_suffix(".cover.log"), "w") as log:
                    subprocess.Popen([sys.executable, __file__, "--cover", resp["id"], str(cover)],
                                     stdin=subprocess.DEVNULL, stdout=log, stderr=log, start_new_session=True)
        except Exception as e:  # the video is up; a missing cover isn't worth failing for
            print(f"cover not set: {e}", file=sys.stderr)
    print(f"https://www.youtube.com/{'watch?v=' if content.get('format') == 'long' else 'shorts/'}{resp['id']}")
    print(f"goes public {when:%d %b %Y %H:%M} IST", file=sys.stderr)


if __name__ == "__main__":
    now = datetime(2026, 12, 4, 4, 0, tzinfo=timezone.utc)  # 09:30 IST -> same day 11:00
    assert next_publish_time(now, "11:00").hour == 11 and next_publish_time(now, "11:00").day == 4
    assert next_publish_time(now.replace(hour=6), "11:00").day == 5  # 11:30 IST -> tomorrow
    if sys.argv[1] == "--cover":
        set_short_cover(youtube(), sys.argv[2], sys.argv[3])
    else:
        main(sys.argv[1], sys.argv[2])

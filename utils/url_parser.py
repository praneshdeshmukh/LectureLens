from urllib.parse import urlparse, parse_qs
import re


def extract_video_id(url):

    parsed = urlparse(url.strip())
    video_id = None

    # Handle standard YouTube URLs
    if parsed.hostname in ["www.youtube.com", "youtube.com", "m.youtube.com"]:

        if parsed.path == "/watch":
            params = parse_qs(parsed.query)
            video_id = params.get("v", [None])[0]

        # Handle Shorts and embedded videos
        elif parsed.path.startswith(("/shorts/", "/embed/")):
            video_id = parsed.path.split("/")[2]

    # Handle shortened YouTube URLs
    elif parsed.hostname == "youtu.be":
        video_id = parsed.path[1:].rstrip("/")

    # Handle invalid URLs and video IDs
    if parsed.scheme not in ("http", "https") or not video_id:
        raise ValueError("Invalid YouTube URL.")

    if not re.fullmatch(r"[A-Za-z0-9_-]{11}", video_id):
        raise ValueError("Invalid YouTube video ID.")

    # Return video ID
    return video_id
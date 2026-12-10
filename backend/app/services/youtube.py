import re
from urllib.parse import parse_qs, urlparse

import httpx
from youtube_transcript_api import YouTubeTranscriptApi
from youtube_transcript_api._errors import (
    NoTranscriptFound,
    TranscriptsDisabled,
    VideoUnavailable,
)

from app.config import get_settings

YOUTUBE_ID_RE = re.compile(r"^[A-Za-z0-9_-]{11}$")
ALLOWED_HOSTS = {
    "youtube.com",
    "www.youtube.com",
    "m.youtube.com",
    "music.youtube.com",
    "youtu.be",
    "www.youtu.be",
}


def extract_video_id(url: str) -> str:
    """Validate a YouTube URL and extract its 11-character video ID."""
    raw = url.strip()
    if not raw:
        raise ValueError("Please provide a YouTube URL.")

    if not raw.startswith(("http://", "https://")):
        raw = f"https://{raw}"

    parsed = urlparse(raw)
    host = (parsed.hostname or "").lower()
    if host not in ALLOWED_HOSTS:
        raise ValueError("URL must be a valid YouTube link (youtube.com or youtu.be).")

    video_id: str | None = None

    if host in {"youtu.be", "www.youtu.be"}:
        parts = [p for p in parsed.path.split("/") if p]
        if parts:
            video_id = parts[0]
    else:
        if parsed.path == "/watch":
            qs = parse_qs(parsed.query)
            video_id = qs.get("v", [None])[0]
        else:
            parts = [p for p in parsed.path.split("/") if p]
            if len(parts) >= 2 and parts[0] in {"shorts", "embed", "live", "v"}:
                video_id = parts[1]

    if not video_id or not YOUTUBE_ID_RE.match(video_id):
        raise ValueError("Could not extract a valid 11-character YouTube video ID from the URL.")

    return video_id


def fetch_video_metadata(video_id: str) -> dict:
    """Fetch video title, channel name, thumbnail URL, and optional duration."""
    settings = get_settings()
    canonical_url = f"https://www.youtube.com/watch?v={video_id}"
    default_thumb = f"https://i.ytimg.com/vi/{video_id}/hqdefault.jpg"

    # Prefer YouTube Data API v3 when an API key is configured
    if settings.youtube_api_key:
        try:
            resp = httpx.get(
                "https://www.googleapis.com/youtube/v3/videos",
                params={
                    "part": "snippet,contentDetails",
                    "id": video_id,
                    "key": settings.youtube_api_key,
                },
                timeout=10.0,
            )
            if resp.status_code == 200:
                items = resp.json().get("items", [])
                if items:
                    snippet = items[0].get("snippet", {})
                    thumbs = snippet.get("thumbnails", {})
                    thumb_url = (
                        thumbs.get("high", {}).get("url")
                        or thumbs.get("medium", {}).get("url")
                        or default_thumb
                    )
                    duration_iso = items[0].get("contentDetails", {}).get("duration", "")
                    return {
                        "title": snippet.get("title", f"YouTube Video ({video_id})"),
                        "channel_name": snippet.get("channelTitle", "Unknown Channel"),
                        "thumbnail_url": thumb_url,
                        "duration_seconds": _parse_iso8601_duration(duration_iso),
                    }
        except Exception:
            pass

    # Fallback to YouTube's public oEmbed endpoint (no API key required)
    try:
        resp = httpx.get(
            "https://www.youtube.com/oembed",
            params={"url": canonical_url, "format": "json"},
            timeout=10.0,
        )
        if resp.status_code == 200:
            data = resp.json()
            return {
                "title": data.get("title", f"YouTube Video ({video_id})"),
                "channel_name": data.get("author_name", "Unknown Channel"),
                "thumbnail_url": data.get("thumbnail_url", default_thumb),
                "duration_seconds": None,
            }
    except Exception:
        pass

    return {
        "title": f"YouTube Video ({video_id})",
        "channel_name": "Unknown Channel",
        "thumbnail_url": default_thumb,
        "duration_seconds": None,
    }


def _parse_iso8601_duration(duration: str) -> int | None:
    if not duration:
        return None
    match = re.match(r"^PT(?:(\d+)H)?(?:(\d+)M)?(?:(\d+)S)?$", duration)
    if not match:
        return None
    hours = int(match.group(1) or 0)
    minutes = int(match.group(2) or 0)
    seconds = int(match.group(3) or 0)
    return hours * 3600 + minutes * 60 + seconds


def fetch_transcript_if_available(
    video_id: str,
    preferred_language: str = "en",
) -> tuple[list[dict], str, str] | None:
    """
    Check if YouTube captions/transcripts are available and retrieve them.
    Returns (segments, full_text, language_code) or None if unavailable.
    """
    languages = [preferred_language] if preferred_language == "en" else [preferred_language, "en"]

    try:
        api = YouTubeTranscriptApi()
        transcript_list = api.list(video_id)

        transcript = None
        try:
            transcript = transcript_list.find_transcript(languages)
        except NoTranscriptFound:
            # Fall back to any available transcript (preferring English translation if needed)
            available = list(transcript_list)
            if available:
                first = available[0]
                if preferred_language != first.language_code and first.is_translatable:
                    try:
                        transcript = first.translate(preferred_language)
                    except Exception:
                        transcript = first
                else:
                    transcript = first

        if transcript is None:
            return None

        fetched = transcript.fetch()
        segments: list[dict] = []
        for item in fetched:
            text = getattr(item, "text", None) if not isinstance(item, dict) else item.get("text")
            start = getattr(item, "start", None) if not isinstance(item, dict) else item.get("start")
            duration = getattr(item, "duration", 0.0) if not isinstance(item, dict) else item.get("duration", 0.0)
            cleaned = (text or "").replace("\n", " ").strip()
            if cleaned:
                segments.append(
                    {
                        "text": cleaned,
                        "start": round(float(start or 0.0), 2),
                        "duration": round(float(duration or 0.0), 2),
                    }
                )

        if not segments:
            return None

        full_text = " ".join(seg["text"] for seg in segments)
        lang_code = getattr(transcript, "language_code", preferred_language)
        return segments, full_text, lang_code

    except (TranscriptsDisabled, NoTranscriptFound, VideoUnavailable):
        return None
    except Exception:
        return None

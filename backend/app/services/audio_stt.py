import shutil
from pathlib import Path
from openai import OpenAI
import yt_dlp

from app.config import get_settings


def _format_audio_output(temp_dir: Path, video_id: str) -> str:
    return str(temp_dir / f"{video_id}.%(ext)s")


def download_audio(video_id: str) -> Path:
    """
    Download audio for a YouTube video using yt-dlp.
    Uses FFmpeg to convert to mp3 when ffmpeg is available on PATH.
    """
    settings = get_settings()
    temp_dir = Path(settings.temp_audio_dir)
    temp_dir.mkdir(parents=True, exist_ok=True)

    has_ffmpeg = shutil.which("ffmpeg") is not None
    ydl_opts: dict = {
        "format": "bestaudio/best",
        "outtmpl": _format_audio_output(temp_dir, video_id),
        "quiet": True,
        "no_warnings": True,
        "noplaylist": True,
    }

    if has_ffmpeg:
        ydl_opts["postprocessors"] = [
            {
                "key": "FFmpegExtractAudio",
                "preferredcodec": "mp3",
                "preferredquality": "128",
            }
        ]

    url = f"https://www.youtube.com/watch?v={video_id}"
    with yt_dlp.YoutubeDL(ydl_opts) as ydl:
        info = ydl.extract_info(url, download=True)
        downloaded_path = Path(ydl.prepare_filename(info))
        if has_ffmpeg:
            mp3_path = downloaded_path.with_suffix(".mp3")
            if mp3_path.exists():
                return mp3_path
        if downloaded_path.exists():
            return downloaded_path

    # Fallback scan for any file matching video_id.*
    matches = list(temp_dir.glob(f"{video_id}.*"))
    if not matches:
        raise RuntimeError(f"Failed to download audio for video {video_id}.")
    return matches[0]


def transcribe_audio_with_whisper(
    video_id: str,
    preferred_language: str = "en",
) -> tuple[list[dict], str, str]:
    """
    Download video audio and transcribe it via OpenAI Whisper.
    Returns (segments, full_text, language_code).
    """
    settings = get_settings()
    if not settings.openai_api_key:
        raise RuntimeError(
            "Captions are unavailable for this video, and OPENAI_API_KEY is not configured "
            "for Whisper speech-to-text transcription."
        )

    audio_path: Path | None = None
    try:
        audio_path = download_audio(video_id)
        client = OpenAI(api_key=settings.openai_api_key)

        with open(audio_path, "rb") as audio_file:
            response = client.audio.transcriptions.create(
                model=settings.openai_whisper_model,
                file=audio_file,
                language=preferred_language or None,
                response_format="verbose_json",
                timestamp_granularities=["segment"],
            )

        raw_segments = getattr(response, "segments", None) or []
        segments: list[dict] = []
        for seg in raw_segments:
            text = (getattr(seg, "text", None) or "").strip()
            start = float(getattr(seg, "start", 0.0) or 0.0)
            end = float(getattr(seg, "end", start) or start)
            if text:
                segments.append(
                    {
                        "text": text,
                        "start": round(start, 2),
                        "duration": round(max(0.0, end - start), 2),
                    }
                )

        full_text = (getattr(response, "text", None) or "").strip()
        if not full_text and segments:
            full_text = " ".join(s["text"] for s in segments)

        detected_lang = getattr(response, "language", None) or preferred_language or "en"
        return segments, full_text, detected_lang
    finally:
        if audio_path and audio_path.exists():
            try:
                audio_path.unlink()
            except OSError:
                pass

from datetime import datetime, timezone
from sqlalchemy import JSON, DateTime, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base


class VideoNote(Base):
    """Stores processed YouTube videos, transcripts, structured AI notes, and PDF paths."""

    __tablename__ = "video_notes"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    video_id: Mapped[str] = mapped_column(String(32), index=True, nullable=False)
    youtube_url: Mapped[str] = mapped_column(String(512), nullable=False)
    title: Mapped[str] = mapped_column(String(512), nullable=False)
    channel_name: Mapped[str] = mapped_column(String(256), default="Unknown Channel")
    thumbnail_url: Mapped[str] = mapped_column(String(512), default="")
    duration_seconds: Mapped[int | None] = mapped_column(Integer, nullable=True)

    # 'captions' | 'whisper_stt'
    transcript_source: Mapped[str] = mapped_column(String(32), default="captions")
    language: Mapped[str] = mapped_column(String(16), default="en")

    # Raw transcript segments: [{"text": ..., "start": ..., "duration": ...}]
    transcript_segments: Mapped[list] = mapped_column(JSON, default=list)
    transcript_text: Mapped[str] = mapped_column(Text, default="")

    # Structured AI notes JSON:
    # {
    #   "summary": str,
    #   "key_timestamps": [{"time": str, "seconds": int, "title": str, "description": str}],
    #   "topics": [{"name": str, "explanation": str}],
    #   "study_notes": [str],
    #   "key_takeaways": [str],
    #   "generation_mode": "openai" | "extractive_fallback"
    # }
    structured_notes: Mapped[dict] = mapped_column(JSON, default=dict)
    pdf_path: Mapped[str] = mapped_column(String(512), default="")

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
    )

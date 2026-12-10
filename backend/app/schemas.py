from datetime import datetime
from pydantic import BaseModel, Field


class GenerateNotesRequest(BaseModel):
    url: str = Field(..., description="YouTube video URL")
    preferred_language: str = Field(default="en", description="Preferred caption/transcript language code")
    force_refresh: bool = Field(default=False, description="Reprocess even if cached in database")


class TranscriptSegment(BaseModel):
    text: str
    start: float
    duration: float = 0.0


class KeyTimestamp(BaseModel):
    time: str
    seconds: int = 0
    title: str
    description: str = ""


class TopicItem(BaseModel):
    name: str
    explanation: str


class StructuredNotes(BaseModel):
    summary: str
    key_timestamps: list[KeyTimestamp] = Field(default_factory=list)
    topics: list[TopicItem] = Field(default_factory=list)
    study_notes: list[str] = Field(default_factory=list)
    key_takeaways: list[str] = Field(default_factory=list)
    generation_mode: str = "openai"


class VideoNoteResponse(BaseModel):
    id: int
    video_id: str
    youtube_url: str
    title: str
    channel_name: str
    thumbnail_url: str
    duration_seconds: int | None = None
    transcript_source: str
    language: str
    transcript_segments: list[TranscriptSegment]
    transcript_text: str
    structured_notes: StructuredNotes
    pdf_available: bool
    created_at: datetime

    model_config = {"from_attributes": True}


class VideoNoteSummaryItem(BaseModel):
    id: int
    video_id: str
    youtube_url: str
    title: str
    channel_name: str
    thumbnail_url: str
    transcript_source: str
    summary_preview: str
    created_at: datetime


class SemanticSearchRequest(BaseModel):
    query: str = Field(..., min_length=2, description="Natural language search query across saved notes")
    limit: int = Field(default=5, ge=1, le=20)


class SemanticSearchHit(BaseModel):
    note_id: int
    video_id: str
    title: str
    matched_snippet: str
    score: float


class SemanticSearchResponse(BaseModel):
    query: str
    results: list[SemanticSearchHit]

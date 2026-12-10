from pathlib import Path
from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.responses import FileResponse
from sqlalchemy import desc
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import VideoNote
from app.schemas import (
    GenerateNotesRequest,
    SemanticSearchHit,
    SemanticSearchRequest,
    SemanticSearchResponse,
    VideoNoteResponse,
    VideoNoteSummaryItem,
)
from app.services.audio_stt import transcribe_audio_with_whisper
from app.services.llm_notes import generate_structured_notes
from app.services.pdf_generator import generate_notes_pdf
from app.services.vector_store import delete_note_vectors, index_video_note, search_notes
from app.services.youtube import (
    extract_video_id,
    fetch_transcript_if_available,
    fetch_video_metadata,
)

router = APIRouter(prefix="/api/notes", tags=["notes"])


def _to_response(note: VideoNote) -> VideoNoteResponse:
    pdf_exists = bool(note.pdf_path and Path(note.pdf_path).exists())
    return VideoNoteResponse(
        id=note.id,
        video_id=note.video_id,
        youtube_url=note.youtube_url,
        title=note.title,
        channel_name=note.channel_name,
        thumbnail_url=note.thumbnail_url,
        duration_seconds=note.duration_seconds,
        transcript_source=note.transcript_source,
        language=note.language,
        transcript_segments=note.transcript_segments or [],
        transcript_text=note.transcript_text,
        structured_notes=note.structured_notes,
        pdf_available=pdf_exists,
        created_at=note.created_at,
    )


@router.post("/generate", response_model=VideoNoteResponse, status_code=status.HTTP_201_CREATED)
def generate_notes(payload: GenerateNotesRequest, db: Session = Depends(get_db)):
    # 1 & 2. Validate URL and extract video ID
    try:
        video_id = extract_video_id(payload.url)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc))

    # Return cached note if already processed (unless force_refresh=True)
    if not payload.force_refresh:
        existing = (
            db.query(VideoNote)
            .filter(VideoNote.video_id == video_id)
            .order_by(desc(VideoNote.created_at))
            .first()
        )
        if existing:
            return _to_response(existing)

    canonical_url = f"https://www.youtube.com/watch?v={video_id}"
    metadata = fetch_video_metadata(video_id)

    # 3 & 4. Check captions first; fall back to audio extraction + Whisper STT
    transcript_result = fetch_transcript_if_available(
        video_id=video_id,
        preferred_language=payload.preferred_language,
    )
    if transcript_result is not None:
        segments, full_text, language = transcript_result
        transcript_source = "captions"
    else:
        try:
            segments, full_text, language = transcribe_audio_with_whisper(
                video_id=video_id,
                preferred_language=payload.preferred_language,
            )
            transcript_source = "whisper_stt"
        except Exception as exc:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail=f"Could not retrieve captions or transcribe audio: {exc}",
            )

    if not full_text.strip():
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Retrieved transcript was empty.",
        )

    # 5 & 6. Generate structured notes with LLM
    try:
        structured = generate_structured_notes(
            title=metadata["title"],
            channel_name=metadata["channel_name"],
            segments=segments,
            full_text=full_text,
        )
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=f"Failed to generate AI notes: {exc}",
        )

    # Persist note in database
    note = VideoNote(
        video_id=video_id,
        youtube_url=canonical_url,
        title=metadata["title"],
        channel_name=metadata["channel_name"],
        thumbnail_url=metadata["thumbnail_url"],
        duration_seconds=metadata.get("duration_seconds"),
        transcript_source=transcript_source,
        language=language,
        transcript_segments=segments,
        transcript_text=full_text,
        structured_notes=structured,
    )
    db.add(note)
    db.commit()
    db.refresh(note)

    # 7. Generate formatted PDF via ReportLab
    pdf_path = generate_notes_pdf(
        note_id=note.id,
        video_id=note.video_id,
        youtube_url=note.youtube_url,
        title=note.title,
        channel_name=note.channel_name,
        transcript_source=note.transcript_source,
        structured_notes=structured,
    )
    note.pdf_path = pdf_path
    db.commit()
    db.refresh(note)

    # Index in ChromaDB for semantic search
    index_video_note(
        note_id=note.id,
        video_id=note.video_id,
        title=note.title,
        structured_notes=structured,
    )

    return _to_response(note)


@router.get("", response_model=list[VideoNoteSummaryItem])
def list_notes(db: Session = Depends(get_db)):
    notes = db.query(VideoNote).order_by(desc(VideoNote.created_at)).limit(50).all()
    items: list[VideoNoteSummaryItem] = []
    for n in notes:
        summary = (n.structured_notes or {}).get("summary", "")
        items.append(
            VideoNoteSummaryItem(
                id=n.id,
                video_id=n.video_id,
                youtube_url=n.youtube_url,
                title=n.title,
                channel_name=n.channel_name,
                thumbnail_url=n.thumbnail_url,
                transcript_source=n.transcript_source,
                summary_preview=summary[:160] + ("..." if len(summary) > 160 else ""),
                created_at=n.created_at,
            )
        )
    return items


@router.post("/search", response_model=SemanticSearchResponse)
def semantic_search(payload: SemanticSearchRequest, db: Session = Depends(get_db)):
    hits = search_notes(query=payload.query, limit=payload.limit)

    # Fallback to case-insensitive SQL search if ChromaDB has no indexed items
    if not hits:
        pattern = f"%{payload.query}%"
        matched = (
            db.query(VideoNote)
            .filter(
                (VideoNote.title.ilike(pattern))
                | (VideoNote.transcript_text.ilike(pattern))
            )
            .order_by(desc(VideoNote.created_at))
            .limit(payload.limit)
            .all()
        )
        hits = [
            {
                "note_id": n.id,
                "video_id": n.video_id,
                "title": n.title,
                "matched_snippet": (n.structured_notes or {}).get("summary", n.transcript_text[:220]),
                "score": 0.5,
            }
            for n in matched
        ]

    return SemanticSearchResponse(
        query=payload.query,
        results=[SemanticSearchHit(**h) for h in hits],
    )


@router.get("/{note_id}", response_model=VideoNoteResponse)
def get_note(note_id: int, db: Session = Depends(get_db)):
    note = db.query(VideoNote).filter(VideoNote.id == note_id).first()
    if not note:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Note not found.")
    return _to_response(note)


@router.get("/{note_id}/pdf")
def download_note_pdf(note_id: int, db: Session = Depends(get_db)):
    note = db.query(VideoNote).filter(VideoNote.id == note_id).first()
    if not note:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Note not found.")

    pdf_file = Path(note.pdf_path) if note.pdf_path else None
    if not pdf_file or not pdf_file.exists():
        regenerated_path = generate_notes_pdf(
            note_id=note.id,
            video_id=note.video_id,
            youtube_url=note.youtube_url,
            title=note.title,
            channel_name=note.channel_name,
            transcript_source=note.transcript_source,
            structured_notes=note.structured_notes or {},
        )
        note.pdf_path = regenerated_path
        db.commit()
        pdf_file = Path(regenerated_path)

    safe_title = "".join(c if c.isalnum() or c in " -_" else "_" for c in note.title).strip()[:60]
    filename = f"{safe_title or note.video_id}_notes.pdf"

    return FileResponse(
        path=str(pdf_file),
        media_type="application/pdf",
        filename=filename,
    )


@router.delete("/{note_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_note(note_id: int, db: Session = Depends(get_db)):
    note = db.query(VideoNote).filter(VideoNote.id == note_id).first()
    if not note:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Note not found.")

    if note.pdf_path:
        pdf_file = Path(note.pdf_path)
        if pdf_file.exists():
            try:
                pdf_file.unlink()
            except OSError:
                pass

    delete_note_vectors(note.id)
    db.delete(note)
    db.commit()

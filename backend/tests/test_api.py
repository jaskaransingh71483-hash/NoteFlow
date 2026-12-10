from pathlib import Path
from unittest.mock import patch

import pytest
from fastapi.testclient import TestClient

from app.config import get_settings
from app.database import Base, engine
from app.main import app
from app.services.youtube import extract_video_id


@pytest.fixture(autouse=True)
def setup_db(monkeypatch):
    monkeypatch.setenv("OPENAI_API_KEY", "")
    get_settings.cache_clear()
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    yield
    get_settings.cache_clear()


def test_extract_video_id_variants():
    assert extract_video_id("https://www.youtube.com/watch?v=dQw4w9WgXcQ") == "dQw4w9WgXcQ"
    assert extract_video_id("https://youtu.be/dQw4w9WgXcQ?t=42") == "dQw4w9WgXcQ"
    assert extract_video_id("https://www.youtube.com/shorts/dQw4w9WgXcQ") == "dQw4w9WgXcQ"
    assert extract_video_id("https://www.youtube.com/embed/dQw4w9WgXcQ") == "dQw4w9WgXcQ"

    with pytest.raises(ValueError):
        extract_video_id("https://vimeo.com/123456")

    with pytest.raises(ValueError):
        extract_video_id("https://www.youtube.com/watch?v=short")


def test_health_endpoint():
    with TestClient(app) as client:
        resp = client.get("/api/health")
        assert resp.status_code == 200
        data = resp.json()
        assert data["status"] == "ok"


def test_end_to_end_caption_pipeline_and_pdf_download():
    mock_meta = {
        "title": "Quantum Physics for Beginners",
        "channel_name": "Science Explained",
        "thumbnail_url": "https://i.ytimg.com/vi/dQw4w9WgXcQ/hqdefault.jpg",
        "duration_seconds": 600,
    }
    mock_segments = [
        {"text": "Welcome to quantum mechanics for beginners.", "start": 0.0, "duration": 4.0},
        {"text": "Wave particle duality means light behaves as both wave and particle.", "start": 45.0, "duration": 6.0},
        {"text": "Schrodinger's equation describes how quantum states evolve over time.", "start": 120.0, "duration": 5.5},
    ]
    mock_text = " ".join(s["text"] for s in mock_segments)

    with (
        patch("app.routers.notes.fetch_video_metadata", return_value=mock_meta),
        patch("app.routers.notes.fetch_transcript_if_available", return_value=(mock_segments, mock_text, "en")),
        patch("app.routers.notes.index_video_note") as mock_index,
        TestClient(app) as client,
    ):
        # 1. Generate notes
        resp = client.post(
            "/api/notes/generate",
            json={"url": "https://www.youtube.com/watch?v=dQw4w9WgXcQ"},
        )
        assert resp.status_code == 201
        note = resp.json()
        assert note["video_id"] == "dQw4w9WgXcQ"
        assert note["transcript_source"] == "captions"
        assert note["pdf_available"] is True
        assert len(note["structured_notes"]["key_timestamps"]) > 0
        mock_index.assert_called_once()

        note_id = note["id"]

        # 2. List history
        list_resp = client.get("/api/notes")
        assert list_resp.status_code == 200
        assert len(list_resp.json()) == 1

        # 3. Download PDF
        pdf_resp = client.get(f"/api/notes/{note_id}/pdf")
        assert pdf_resp.status_code == 200
        assert pdf_resp.headers["content-type"] == "application/pdf"
        assert pdf_resp.content.startswith(b"%PDF")

        # 4. Search fallback
        search_resp = client.post("/api/notes/search", json={"query": "Quantum", "limit": 5})
        assert search_resp.status_code == 200
        assert len(search_resp.json()["results"]) >= 1

        # 5. Delete note
        del_resp = client.delete(f"/api/notes/{note_id}")
        assert del_resp.status_code == 204
        assert client.get(f"/api/notes/{note_id}").status_code == 404


def test_whisper_fallback_when_captions_unavailable():
    mock_meta = {
        "title": "No Captions Lecture",
        "channel_name": "Lecture Hall",
        "thumbnail_url": "https://i.ytimg.com/vi/abcDEF12345/hqdefault.jpg",
        "duration_seconds": 300,
    }
    mock_segments = [
        {"text": "Transcribed via Whisper speech to text model.", "start": 0.0, "duration": 5.0},
    ]

    with (
        patch("app.routers.notes.fetch_video_metadata", return_value=mock_meta),
        patch("app.routers.notes.fetch_transcript_if_available", return_value=None),
        patch(
            "app.routers.notes.transcribe_audio_with_whisper",
            return_value=(mock_segments, mock_segments[0]["text"], "en"),
        ) as mock_whisper,
        patch("app.routers.notes.index_video_note"),
        TestClient(app) as client,
    ):
        resp = client.post(
            "/api/notes/generate",
            json={"url": "https://youtu.be/abcDEF12345"},
        )
        assert resp.status_code == 201
        data = resp.json()
        assert data["transcript_source"] == "whisper_stt"
        mock_whisper.assert_called_once()

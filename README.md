# NoteFlow — YouTube AI Notes Generator

Turn any YouTube video into structured study notes, timestamped breakdowns, semantic search entries, and a formatted downloadable PDF.

## How It Works

1. **URL Validation** — Paste any YouTube link (`youtube.com/watch`, `youtu.be`, `shorts`, `embed`, `live`). The backend validates the URL and extracts the 11-character video ID.
2. **Captions-First Retrieval** — Checks whether YouTube captions/transcripts are available via `youtube-transcript-api`. Using existing transcripts avoids unnecessary audio downloads and STT costs.
3. **Audio & Whisper STT Fallback** — When captions are unavailable, `yt-dlp` downloads the audio stream (converted via `FFmpeg` when installed) and transcribes it using OpenAI Whisper (`whisper-1`).
4. **LLM Note Generation** — Sends the timestamped transcript to OpenAI (`gpt-4o-mini` by default) to generate:
   - Executive Summary
   - Key Timestamps (clickable links jumping directly to the video timestamp)
   - Core Topics & Concepts
   - Structured Study Notes
   - Key Takeaways
5. **PDF Generation** — ReportLab renders the structured notes into a formatted, multi-section PDF ready for download.
6. **Persistence & Semantic Search** — Notes are saved in PostgreSQL (or SQLite for local dev) and indexed in ChromaDB so you can search across all saved videos by concept.

---

## Tech Stack

| Component | Technology | Purpose |
| :--- | :--- | :--- |
| **Frontend** | React + Vite + Tailwind CSS | User interface, history sidebar, transcript viewer, search modal |
| **Backend** | Python + FastAPI | REST API and orchestration pipeline |
| **Video & Captions** | `youtube-transcript-api` + YouTube Data API / oEmbed | Metadata and caption retrieval |
| **Audio Processing** | `yt-dlp` + FFmpeg | Audio extraction and conversion |
| **Speech-to-Text** | OpenAI Whisper (`whisper-1`) | Fallback transcription when captions are unavailable |
| **LLM** | OpenAI API (`gpt-4o-mini`) | Structured note generation |
| **Database** | PostgreSQL (SQLite in local dev) | Videos, transcripts, notes, and history |
| **Vector Database** | ChromaDB | Semantic search across saved notes |
| **PDF Generation** | ReportLab | Formatted downloadable PDFs |
| **Deployment** | Docker + Docker Compose + Nginx | Containerized production setup |

---

## Project Structure

```text
.
├── backend/
│   ├── app/
│   │   ├── main.py                 # FastAPI app & lifespan
│   │   ├── config.py               # Environment settings
│   │   ├── database.py             # SQLAlchemy engine & session
│   │   ├── models.py               # VideoNote ORM model
│   │   ├── schemas.py              # Pydantic request/response schemas
│   │   ├── routers/
│   │   │   ├── health.py           # GET /api/health
│   │   │   └── notes.py            # Notes CRUD, PDF download, semantic search
│   │   └── services/
│   │       ├── youtube.py          # URL validation, metadata, caption retrieval
│   │       ├── audio_stt.py        # yt-dlp + FFmpeg + Whisper STT fallback
│   │       ├── llm_notes.py        # OpenAI structured notes (+ extractive fallback)
│   │       ├── pdf_generator.py    # ReportLab PDF builder
│   │       └── vector_store.py     # ChromaDB indexing & semantic search
│   ├── tests/
│   │   └── test_api.py             # Pytest suite
│   ├── Dockerfile
│   └── requirements.txt
├── frontend/
│   ├── src/
│   │   ├── api/client.js           # Backend API client
│   │   ├── components/             # Header, HeroInput, PipelineStatus, NotesViewer, etc.
│   │   └── App.jsx
│   ├── Dockerfile
│   ├── nginx.conf
│   └── package.json
├── docker-compose.yml
├── .env.example
└── README.md
```

---

## API Endpoints

| Method | Endpoint | Description |
| :--- | :--- | :--- |
| `GET` | `/api/health` | Health check and OpenAI/DB status |
| `POST` | `/api/notes/generate` | Run full pipeline for a YouTube URL |
| `GET` | `/api/notes` | List saved notes history |
| `GET` | `/api/notes/{note_id}` | Fetch full note details & transcript |
| `GET` | `/api/notes/{note_id}/pdf` | Download generated ReportLab PDF |
| `POST` | `/api/notes/search` | Semantic search across saved notes |
| `DELETE` | `/api/notes/{note_id}` | Delete note, PDF, and vector entries |

---

## Local Development

### Prerequisites
- Python 3.11+
- Node.js 20+
- Optional: `ffmpeg` (for audio conversion when Whisper fallback is used)

### 1. Backend Setup
```bash
cp .env.example backend/.env
# Edit backend/.env and add your OPENAI_API_KEY

cd backend
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
.venv/bin/uvicorn app.main:app --reload --port 8000
```

Run backend tests:
```bash
cd backend
.venv/bin/pytest -v
```

### 2. Frontend Setup
```bash
cd frontend
npm install
npm run dev
```
Open `http://localhost:5173`.

---

## Docker Deployment

```bash
cp .env.example .env
# Edit .env and add your OPENAI_API_KEY

docker compose up --build -d
```
- **Frontend**: `http://localhost:3000`
- **Backend API Docs**: `http://localhost:8000/docs`

import logging
from typing import Any

from app.config import get_settings

logger = logging.getLogger(__name__)

_chroma_client: Any = None
_chroma_collection: Any = None


def _get_collection():
    """Lazily initialize ChromaDB PersistentClient and collection."""
    global _chroma_client, _chroma_collection
    if _chroma_collection is not None:
        return _chroma_collection

    try:
        import chromadb

        settings = get_settings()
        _chroma_client = chromadb.PersistentClient(path=settings.chroma_persist_dir)
        _chroma_collection = _chroma_client.get_or_create_collection(
            name=settings.chroma_collection_name,
            metadata={"hnsw:space": "cosine"},
        )
        return _chroma_collection
    except Exception as exc:
        logger.warning("ChromaDB unavailable, semantic indexing skipped: %s", exc)
        return None


def index_video_note(
    note_id: int,
    video_id: str,
    title: str,
    structured_notes: dict,
) -> None:
    """Index structured note sections into ChromaDB for semantic search."""
    collection = _get_collection()
    if collection is None:
        return

    docs: list[str] = []
    metadatas: list[dict] = []
    ids: list[str] = []

    summary = structured_notes.get("summary", "")
    if summary:
        docs.append(f"{title}\nSummary: {summary}")
        metadatas.append({"note_id": note_id, "video_id": video_id, "title": title, "section": "summary"})
        ids.append(f"note_{note_id}_summary")

    for idx, topic in enumerate(structured_notes.get("topics", [])):
        text = f"{title} — {topic.get('name', '')}: {topic.get('explanation', '')}"
        docs.append(text)
        metadatas.append({"note_id": note_id, "video_id": video_id, "title": title, "section": "topic"})
        ids.append(f"note_{note_id}_topic_{idx}")

    study_notes = structured_notes.get("study_notes", [])
    if study_notes:
        docs.append(f"{title}\nStudy Notes:\n" + "\n".join(study_notes))
        metadatas.append({"note_id": note_id, "video_id": video_id, "title": title, "section": "study_notes"})
        ids.append(f"note_{note_id}_study_notes")

    takeaways = structured_notes.get("key_takeaways", [])
    if takeaways:
        docs.append(f"{title}\nKey Takeaways:\n" + "\n".join(takeaways))
        metadatas.append({"note_id": note_id, "video_id": video_id, "title": title, "section": "takeaways"})
        ids.append(f"note_{note_id}_takeaways")

    if not docs:
        return

    try:
        collection.upsert(documents=docs, metadatas=metadatas, ids=ids)
    except Exception as exc:
        logger.warning("Failed to index note %s in ChromaDB: %s", note_id, exc)


def search_notes(query: str, limit: int = 5) -> list[dict]:
    """Query ChromaDB for semantically similar note sections."""
    collection = _get_collection()
    if collection is None:
        return []

    try:
        count = collection.count()
        if count == 0:
            return []

        results = collection.query(
            query_texts=[query],
            n_results=min(limit * 2, count),
        )
    except Exception as exc:
        logger.warning("ChromaDB query failed: %s", exc)
        return []

    documents = (results.get("documents") or [[]])[0]
    metadatas = (results.get("metadatas") or [[]])[0]
    distances = (results.get("distances") or [[]])[0]

    seen_notes: dict[int, dict] = {}
    for doc, meta, dist in zip(documents, metadatas, distances):
        note_id = int(meta.get("note_id", 0))
        score = round(max(0.0, 1.0 - float(dist)), 4)
        if note_id not in seen_notes or score > seen_notes[note_id]["score"]:
            seen_notes[note_id] = {
                "note_id": note_id,
                "video_id": meta.get("video_id", ""),
                "title": meta.get("title", "Untitled"),
                "matched_snippet": doc[:280] + ("..." if len(doc) > 280 else ""),
                "score": score,
            }

    ranked = sorted(seen_notes.values(), key=lambda x: x["score"], reverse=True)
    return ranked[:limit]


def delete_note_vectors(note_id: int) -> None:
    """Remove all indexed chunks for a deleted note."""
    collection = _get_collection()
    if collection is None:
        return
    try:
        collection.delete(where={"note_id": note_id})
    except Exception as exc:
        logger.warning("Failed to delete ChromaDB vectors for note %s: %s", note_id, exc)

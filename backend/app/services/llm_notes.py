import json
from openai import OpenAI

from app.config import get_settings


def _format_mmss(seconds: float) -> str:
    total = max(0, int(seconds))
    hrs, rem = divmod(total, 3600)
    mins, secs = divmod(rem, 60)
    if hrs > 0:
        return f"{hrs}:{mins:02d}:{secs:02d}"
    return f"{mins}:{secs:02d}"


def _build_timestamped_transcript(segments: list[dict], max_chars: int = 24000) -> str:
    lines: list[str] = []
    total_len = 0
    for seg in segments:
        line = f"[{_format_mmss(seg.get('start', 0))}] {seg.get('text', '')}"
        if total_len + len(line) + 1 > max_chars:
            lines.append("... [transcript truncated for context length]")
            break
        lines.append(line)
        total_len += len(line) + 1
    return "\n".join(lines)


def _extractive_fallback_notes(
    title: str,
    segments: list[dict],
    full_text: str,
) -> dict:
    """
    Deterministic fallback when OPENAI_API_KEY is not configured.
    Produces structured notes directly from the transcript so the pipeline
    remains testable end-to-end without an API key.
    """
    sentences = [s.strip() for s in full_text.replace("?", ".").replace("!", ".").split(".") if len(s.strip()) > 25]
    summary_sentences = sentences[:4] if sentences else [full_text[:400]]
    summary = ". ".join(summary_sentences).strip()
    if summary and not summary.endswith("."):
        summary += "."

    # Sample up to 6 evenly spaced timestamps
    key_timestamps: list[dict] = []
    if segments:
        step = max(1, len(segments) // 6)
        for seg in segments[::step][:6]:
            secs = int(seg.get("start", 0))
            snippet = seg.get("text", "").strip()
            key_timestamps.append(
                {
                    "time": _format_mmss(secs),
                    "seconds": secs,
                    "title": snippet[:60] + ("..." if len(snippet) > 60 else ""),
                    "description": snippet,
                }
            )

    study_notes = sentences[:8] if sentences else [full_text[:250]]
    key_takeaways = sentences[8:13] if len(sentences) > 8 else study_notes[:4]

    return {
        "summary": summary or f"Transcript extracted for '{title}'.",
        "key_timestamps": key_timestamps,
        "topics": [
            {
                "name": "Core Video Content (Extractive Mode)",
                "explanation": "Add an OPENAI_API_KEY in .env to enable full LLM synthesis, topic clustering, and deeper explanations.",
            }
        ],
        "study_notes": study_notes,
        "key_takeaways": key_takeaways,
        "generation_mode": "extractive_fallback",
    }


def generate_structured_notes(
    title: str,
    channel_name: str,
    segments: list[dict],
    full_text: str,
) -> dict:
    """
    Send the video transcript to OpenAI and generate structured study notes.
    Falls back to extractive notes if OPENAI_API_KEY is not set.
    """
    settings = get_settings()
    if not settings.openai_api_key or settings.openai_api_key.startswith("sk-your-"):
        return _extractive_fallback_notes(title, segments, full_text)

    timestamped_transcript = _build_timestamped_transcript(segments) if segments else full_text[:24000]

    system_prompt = (
        "You are an expert academic note-taker and educator. "
        "Given a YouTube video's title, channel, and timestamped transcript, produce clear, "
        "well-organized, accurate study notes in valid JSON format."
    )

    user_prompt = f"""Analyze the following YouTube video and generate structured notes.

Video Title: {title}
Channel: {channel_name}

Timestamped Transcript:
{timestamped_transcript}

Return a JSON object with this exact schema:
{{
  "summary": "A concise 3-5 sentence executive summary of the video.",
  "key_timestamps": [
    {{
      "time": "MM:SS",
      "seconds": 0,
      "title": "Short section title",
      "description": "1-2 sentence explanation of what is covered here"
    }}
  ],
  "topics": [
    {{
      "name": "Concept or Topic Name",
      "explanation": "Clear explanation of the concept as taught in the video"
    }}
  ],
  "study_notes": [
    "Detailed, well-structured bullet point capturing key facts, formulas, or arguments"
  ],
  "key_takeaways": [
    "Actionable or memorable takeaway from the video"
  ]
}}

Guidelines:
- Include 4 to 8 key_timestamps ordered chronologically.
- Include 3 to 6 topics.
- Include 6 to 12 study_notes.
- Include 3 to 5 key_takeaways.
- Base all content strictly on the transcript provided."""

    client = OpenAI(api_key=settings.openai_api_key)
    completion = client.chat.completions.create(
        model=settings.openai_model,
        temperature=0.3,
        response_format={"type": "json_object"},
        messages=[
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ],
    )

    raw_content = completion.choices[0].message.content or "{}"
    parsed = json.loads(raw_content)

    return {
        "summary": parsed.get("summary", ""),
        "key_timestamps": parsed.get("key_timestamps", []),
        "topics": parsed.get("topics", []),
        "study_notes": parsed.get("study_notes", []),
        "key_takeaways": parsed.get("key_takeaways", []),
        "generation_mode": "openai",
    }

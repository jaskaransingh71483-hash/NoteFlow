import { useMemo, useState } from "react";
import {
  BookOpen,
  Clock,
  ExternalLink,
  FileDown,
  FileText,
  Lightbulb,
  Search,
  Trash2,
} from "lucide-react";
import { api } from "../api/client";

function formatTime(seconds) {
  const s = Math.max(0, Math.floor(seconds || 0));
  const hrs = Math.floor(s / 3600);
  const mins = Math.floor((s % 3600) / 60);
  const secs = s % 60;
  if (hrs > 0) {
    return `${hrs}:${String(mins).padStart(2, "0")}:${String(secs).padStart(2, "0")}`;
  }
  return `${mins}:${String(secs).padStart(2, "0")}`;
}

export default function NotesViewer({ note, onDelete }) {
  const [activeTab, setActiveTab] = useState("notes");
  const [transcriptFilter, setTranscriptFilter] = useState("");

  const structured = note?.structured_notes || {};
  const filteredSegments = useMemo(() => {
    const segs = note?.transcript_segments || [];
    if (!transcriptFilter.trim()) return segs;
    const q = transcriptFilter.toLowerCase();
    return segs.filter((s) => s.text.toLowerCase().includes(q));
  }, [note, transcriptFilter]);

  if (!note) return null;

  const pdfUrl = api.getPdfDownloadUrl(note.id);

  return (
    <div className="space-y-6">
      {/* Video Header & Actions */}
      <div className="flex flex-col gap-5 rounded-2xl border border-[#D4C5AF] bg-[#F7F1E7] p-5 shadow-sm sm:flex-row sm:items-center sm:justify-between">
        <div className="flex items-start gap-4">
          {note.thumbnail_url && (
            <img
              src={note.thumbnail_url}
              alt={note.title}
              className="hidden h-24 w-40 shrink-0 rounded-xl border border-[#D4C5AF] object-cover sm:block"
            />
          )}
          <div className="space-y-1.5">
            <div className="flex flex-wrap items-center gap-2">
              <span className="rounded-full bg-[#697665] px-2.5 py-0.5 text-[11px] font-medium text-[#EDE0CD]">
                {note.transcript_source === "captions"
                  ? "YouTube Captions"
                  : "Whisper Speech-to-Text"}
              </span>
              <span className="rounded-full border border-[#D4C5AF] bg-[#EDE0CD] px-2.5 py-0.5 text-[11px] font-medium text-[#393A34]">
                {structured.generation_mode === "openai"
                  ? "OpenAI Notes"
                  : "Extractive Fallback"}
              </span>
              <span className="text-xs text-[#393A34]">Lang: {note.language}</span>
            </div>
            <h2 className="text-xl font-bold text-[#181A18]">{note.title}</h2>
            <p className="text-sm text-[#393A34]">
              Channel: <span className="font-medium text-[#181A18]">{note.channel_name}</span>
            </p>
          </div>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          <a
            href={note.youtube_url}
            target="_blank"
            rel="noreferrer"
            className="inline-flex items-center gap-1.5 rounded-xl border border-[#D4C5AF] bg-[#EDE0CD]/60 px-3.5 py-2.5 text-xs font-medium text-[#181A18] transition hover:bg-[#EDE0CD]"
          >
            <ExternalLink className="h-3.5 w-3.5" />
            Watch Video
          </a>

          <a
            href={pdfUrl}
            download
            className="inline-flex items-center gap-2 rounded-xl bg-[#697665] px-4 py-2.5 text-xs font-medium text-[#EDE0CD] transition hover:bg-[#393A34]"
          >
            <FileDown className="h-4 w-4" />
            Download PDF
          </a>

          <button
            type="button"
            onClick={() => onDelete(note.id)}
            title="Delete note"
            className="inline-flex items-center justify-center rounded-xl border border-[#D4C5AF] bg-[#EDE0CD]/60 p-2.5 text-[#393A34] transition hover:bg-[#393A34] hover:text-[#EDE0CD]"
          >
            <Trash2 className="h-4 w-4" />
          </button>
        </div>
      </div>

      {/* View Switcher */}
      <div className="flex gap-2 border-b border-[#D4C5AF] pb-2">
        <button
          type="button"
          onClick={() => setActiveTab("notes")}
          className={`inline-flex items-center gap-2 rounded-lg px-4 py-2 text-sm font-medium transition ${
            activeTab === "notes"
              ? "bg-[#181A18] text-[#EDE0CD]"
              : "text-[#393A34] hover:bg-[#D4C5AF]/40 hover:text-[#181A18]"
          }`}
        >
          <BookOpen className="h-4 w-4" />
          Structured Notes
        </button>
        <button
          type="button"
          onClick={() => setActiveTab("transcript")}
          className={`inline-flex items-center gap-2 rounded-lg px-4 py-2 text-sm font-medium transition ${
            activeTab === "transcript"
              ? "bg-[#181A18] text-[#EDE0CD]"
              : "text-[#393A34] hover:bg-[#D4C5AF]/40 hover:text-[#181A18]"
          }`}
        >
          <FileText className="h-4 w-4" />
          Transcript ({note.transcript_segments?.length || 0})
        </button>
      </div>

      {activeTab === "notes" ? (
        <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
          {/* Summary */}
          <div className="rounded-2xl border border-[#D4C5AF] bg-[#F7F1E7] p-6 shadow-sm">
            <div className="mb-3 flex items-center gap-2 text-base font-semibold text-[#181A18]">
              <FileText className="h-4 w-4 text-[#697665]" />
              Summary
            </div>
            <p className="text-sm leading-relaxed text-[#393A34]">
              {structured.summary || "No summary available."}
            </p>
          </div>

          {/* Key Timestamps */}
          <div className="rounded-2xl border border-[#D4C5AF] bg-[#F7F1E7] p-6 shadow-sm">
            <div className="mb-3 flex items-center gap-2 text-base font-semibold text-[#181A18]">
              <Clock className="h-4 w-4 text-[#697665]" />
              Key Timestamps
            </div>
            <div className="space-y-2.5">
              {(structured.key_timestamps || []).length === 0 ? (
                <p className="text-sm text-[#393A34]/70">No timestamps extracted.</p>
              ) : (
                structured.key_timestamps.map((ts, idx) => (
                  <a
                    key={idx}
                    href={`${note.youtube_url}&t=${ts.seconds || 0}s`}
                    target="_blank"
                    rel="noreferrer"
                    className="flex items-start gap-3 rounded-xl border border-[#D4C5AF] bg-[#EDE0CD]/50 p-3 transition hover:border-[#697665] hover:bg-[#EDE0CD]"
                  >
                    <span className="shrink-0 rounded-md bg-[#697665] px-2 py-0.5 font-mono text-xs font-medium text-[#EDE0CD]">
                      {ts.time}
                    </span>
                    <div>
                      <div className="text-sm font-medium text-[#181A18]">{ts.title}</div>
                      {ts.description && (
                        <p className="mt-0.5 text-xs text-[#393A34]">{ts.description}</p>
                      )}
                    </div>
                  </a>
                ))
              )}
            </div>
          </div>

          {/* Core Topics & Concepts */}
          <div className="rounded-2xl border border-[#D4C5AF] bg-[#F7F1E7] p-6 shadow-sm">
            <div className="mb-3 flex items-center gap-2 text-base font-semibold text-[#181A18]">
              <BookOpen className="h-4 w-4 text-[#697665]" />
              Core Topics &amp; Concepts
            </div>
            <div className="space-y-3">
              {(structured.topics || []).map((topic, idx) => (
                <div
                  key={idx}
                  className="rounded-xl border border-[#D4C5AF] bg-[#EDE0CD]/45 p-3.5"
                >
                  <h4 className="text-sm font-semibold text-[#181A18]">{topic.name}</h4>
                  <p className="mt-1 text-xs leading-relaxed text-[#393A34]">
                    {topic.explanation}
                  </p>
                </div>
              ))}
            </div>
          </div>

          {/* Study Notes & Takeaways */}
          <div className="space-y-6">
            <div className="rounded-2xl border border-[#D4C5AF] bg-[#F7F1E7] p-6 shadow-sm">
              <div className="mb-3 flex items-center gap-2 text-base font-semibold text-[#181A18]">
                <FileText className="h-4 w-4 text-[#697665]" />
                Study Notes
              </div>
              <ul className="space-y-2 text-sm text-[#393A34]">
                {(structured.study_notes || []).map((item, idx) => (
                  <li key={idx} className="flex items-start gap-2.5">
                    <span className="mt-2 h-1.5 w-1.5 shrink-0 rounded-full bg-[#697665]" />
                    <span className="leading-relaxed">{item}</span>
                  </li>
                ))}
              </ul>
            </div>

            {(structured.key_takeaways || []).length > 0 && (
              <div className="rounded-2xl border border-[#697665]/40 bg-[#697665]/15 p-6 shadow-sm">
                <div className="mb-3 flex items-center gap-2 text-base font-semibold text-[#181A18]">
                  <Lightbulb className="h-4 w-4 text-[#697665]" />
                  Key Takeaways
                </div>
                <ul className="space-y-2 text-sm text-[#181A18]">
                  {structured.key_takeaways.map((item, idx) => (
                    <li key={idx} className="flex items-start gap-2.5">
                      <span className="mt-2 h-1.5 w-1.5 shrink-0 rounded-full bg-[#393A34]" />
                      <span className="leading-relaxed">{item}</span>
                    </li>
                  ))}
                </ul>
              </div>
            )}
          </div>
        </div>
      ) : (
        <div className="rounded-2xl border border-[#D4C5AF] bg-[#F7F1E7] p-5 shadow-sm">
          <div className="mb-4 flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
            <h3 className="text-base font-semibold text-[#181A18]">Full Timestamped Transcript</h3>
            <div className="relative w-full sm:w-72">
              <Search className="pointer-events-none absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-[#697665]" />
              <input
                type="text"
                value={transcriptFilter}
                onChange={(e) => setTranscriptFilter(e.target.value)}
                placeholder="Filter transcript..."
                className="w-full rounded-lg border border-[#D4C5AF] bg-[#EDE0CD]/50 py-2 pl-9 pr-3 text-xs text-[#181A18] placeholder-[#393A34]/50 outline-none focus:border-[#697665]"
              />
            </div>
          </div>

          <div className="max-h-[32rem] space-y-2 overflow-y-auto pr-2">
            {filteredSegments.map((seg, idx) => (
              <div
                key={idx}
                className="flex items-start gap-3 rounded-lg border border-[#D4C5AF] bg-[#EDE0CD]/45 px-3 py-2 text-sm"
              >
                <a
                  href={`${note.youtube_url}&t=${Math.floor(seg.start)}s`}
                  target="_blank"
                  rel="noreferrer"
                  className="shrink-0 font-mono text-xs font-medium text-[#697665] underline-offset-2 hover:underline"
                >
                  {formatTime(seg.start)}
                </a>
                <p className="text-[#393A34]">{seg.text}</p>
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  );
}

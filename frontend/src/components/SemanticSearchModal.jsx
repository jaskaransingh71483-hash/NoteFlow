import { useState } from "react";
import { Loader2, Search, X } from "lucide-react";
import { api } from "../api/client";

export default function SemanticSearchModal({ isOpen, onClose, onSelectNote }) {
  const [query, setQuery] = useState("");
  const [results, setResults] = useState([]);
  const [loading, setLoading] = useState(false);
  const [searched, setSearched] = useState(false);
  const [error, setError] = useState("");

  if (!isOpen) return null;

  const handleSearch = async (e) => {
    e.preventDefault();
    if (query.trim().length < 2) return;
    setLoading(true);
    setError("");
    setSearched(true);
    try {
      const data = await api.searchNotes(query.trim(), 6);
      setResults(data.results || []);
    } catch (err) {
      setError(err.message || "Search failed");
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-[#181A18]/50 p-4 backdrop-blur-xs">
      <div className="w-full max-w-2xl rounded-2xl border border-[#D4C5AF] bg-[#F7F1E7] p-6 shadow-xl">
        <div className="mb-4 flex items-center justify-between">
          <div className="flex items-center gap-2 text-base font-semibold text-[#181A18]">
            <Search className="h-4 w-4 text-[#697665]" />
            Search Saved Notes
          </div>
          <button
            type="button"
            onClick={onClose}
            className="rounded-lg p-1.5 text-[#393A34] hover:bg-[#EDE0CD] hover:text-[#181A18]"
          >
            <X className="h-4 w-4" />
          </button>
        </div>

        <form onSubmit={handleSearch} className="flex gap-2">
          <div className="relative flex-1">
            <Search className="pointer-events-none absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-[#697665]" />
            <input
              type="text"
              autoFocus
              value={query}
              onChange={(e) => setQuery(e.target.value)}
              placeholder="Search concepts, topics, or phrases across your videos..."
              className="w-full rounded-xl border border-[#D4C5AF] bg-[#EDE0CD]/50 py-2.5 pl-9 pr-3 text-sm text-[#181A18] placeholder-[#393A34]/50 outline-none focus:border-[#697665]"
            />
          </div>
          <button
            type="submit"
            disabled={loading || query.trim().length < 2}
            className="inline-flex items-center gap-2 rounded-xl bg-[#181A18] px-4 py-2.5 text-sm font-medium text-[#EDE0CD] hover:bg-[#393A34] disabled:opacity-50"
          >
            {loading ? <Loader2 className="h-4 w-4 animate-spin" /> : "Search"}
          </button>
        </form>

        {error && (
          <p className="mt-3 rounded-lg border border-[#393A34]/30 bg-[#EDE0CD] p-3 text-xs text-[#181A18]">
            {error}
          </p>
        )}

        <div className="mt-4 max-h-80 space-y-2.5 overflow-y-auto">
          {searched && !loading && results.length === 0 && !error && (
            <p className="py-6 text-center text-sm text-[#393A34]/75">
              No matching notes found for "{query}".
            </p>
          )}

          {results.map((hit) => (
            <button
              key={`${hit.note_id}-${hit.video_id}`}
              type="button"
              onClick={() => {
                onSelectNote(hit.note_id);
                onClose();
              }}
              className="w-full rounded-xl border border-[#D4C5AF] bg-[#EDE0CD]/55 p-3.5 text-left transition hover:border-[#697665] hover:bg-[#EDE0CD]"
            >
              <div className="flex items-center justify-between gap-2">
                <span className="text-sm font-semibold text-[#181A18]">
                  {hit.title}
                </span>
                <span className="rounded-full bg-[#697665] px-2 py-0.5 text-[11px] text-[#EDE0CD]">
                  {(hit.score * 100).toFixed(0)}% match
                </span>
              </div>
              <p className="mt-1.5 line-clamp-2 text-xs text-[#393A34]">
                {hit.matched_snippet}
              </p>
            </button>
          ))}
        </div>
      </div>
    </div>
  );
}

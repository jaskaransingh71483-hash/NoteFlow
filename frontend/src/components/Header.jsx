import { FileText, History, Search } from "lucide-react";

export default function Header({
  health,
  onOpenSearch,
  onToggleHistory,
  historyCount,
  showHistory,
}) {
  return (
    <header className="sticky top-0 z-30 border-b border-[#393A34] bg-[#181A18] text-[#EDE0CD]">
      <div className="mx-auto flex max-w-7xl items-center justify-between px-4 py-3.5 sm:px-6 lg:px-8">
        <div className="flex items-center gap-3">
          <div className="flex h-9 w-9 items-center justify-center rounded-lg bg-[#697665] text-[#EDE0CD]">
            <FileText className="h-4 w-4" />
          </div>
          <div>
            <span className="text-base font-semibold tracking-tight text-[#EDE0CD]">
              NoteFlow
            </span>
            <p className="text-xs text-[#EDE0CD]/70">
              YouTube Video to Structured Notes &amp; PDF
            </p>
          </div>
        </div>

        <div className="flex items-center gap-2">
          {health && (
            <div
              title={
                health.openai_configured
                  ? "OpenAI API Key configured"
                  : "Running in extractive fallback mode (no OpenAI key)"
              }
              className="hidden items-center gap-1.5 rounded-full border border-[#697665]/60 bg-[#393A34] px-2.5 py-1 text-xs font-medium text-[#EDE0CD] md:inline-flex"
            >
              <span
                className={`h-1.5 w-1.5 rounded-full ${
                  health.openai_configured ? "bg-[#EDE0CD]" : "bg-[#EDE0CD]/50"
                }`}
              />
              {health.openai_configured ? "OpenAI Connected" : "Fallback Mode"}
            </div>
          )}

          <button
            type="button"
            onClick={onOpenSearch}
            className="inline-flex items-center gap-2 rounded-lg border border-[#393A34] bg-[#393A34]/70 px-3 py-2 text-xs font-medium text-[#EDE0CD] transition hover:bg-[#393A34]"
          >
            <Search className="h-3.5 w-3.5 text-[#EDE0CD]/80" />
            <span className="hidden sm:inline">Search Notes</span>
          </button>

          <button
            type="button"
            onClick={onToggleHistory}
            className={`inline-flex items-center gap-2 rounded-lg border px-3 py-2 text-xs font-medium transition ${
              showHistory
                ? "border-[#697665] bg-[#697665] text-[#EDE0CD]"
                : "border-[#393A34] bg-[#393A34]/70 text-[#EDE0CD] hover:bg-[#393A34]"
            }`}
          >
            <History className="h-3.5 w-3.5" />
            <span>History</span>
            {historyCount > 0 && (
              <span className="rounded-full bg-[#181A18]/50 px-1.5 py-0.5 text-[10px] text-[#EDE0CD]">
                {historyCount}
              </span>
            )}
          </button>
        </div>
      </div>
    </header>
  );
}

import { Clock, Trash2, X } from "lucide-react";

export default function HistorySidebar({
  items,
  selectedId,
  onSelect,
  onDelete,
  onClose,
}) {
  return (
    <aside className="rounded-2xl border border-[#D4C5AF] bg-[#F7F1E7] p-4 shadow-sm">
      <div className="mb-3 flex items-center justify-between border-b border-[#D4C5AF] pb-3">
        <div className="flex items-center gap-2 text-sm font-semibold text-[#181A18]">
          <Clock className="h-4 w-4 text-[#697665]" />
          Saved Notes History
        </div>
        <button
          type="button"
          onClick={onClose}
          className="rounded-lg p-1 text-[#393A34] hover:bg-[#EDE0CD] hover:text-[#181A18] lg:hidden"
        >
          <X className="h-4 w-4" />
        </button>
      </div>

      {items.length === 0 ? (
        <p className="py-6 text-center text-xs text-[#393A34]/75">
          No notes generated yet. Paste a YouTube URL to begin.
        </p>
      ) : (
        <div className="max-h-[42rem] space-y-2 overflow-y-auto pr-1">
          {items.map((item) => {
            const active = item.id === selectedId;
            return (
              <div
                key={item.id}
                className={`group flex items-start justify-between gap-2 rounded-xl border p-3 transition ${
                  active
                    ? "border-[#697665] bg-[#697665]/15"
                    : "border-[#D4C5AF] bg-[#EDE0CD]/45 hover:border-[#697665]/60 hover:bg-[#EDE0CD]/80"
                }`}
              >
                <button
                  type="button"
                  onClick={() => onSelect(item.id)}
                  className="flex-1 text-left"
                >
                  <div className="line-clamp-2 text-xs font-semibold text-[#181A18]">
                    {item.title}
                  </div>
                  <div className="mt-1 flex items-center gap-2 text-[11px] text-[#393A34]">
                    <span>{item.channel_name}</span>
                    <span>•</span>
                    <span>
                      {item.transcript_source === "captions" ? "Captions" : "Whisper"}
                    </span>
                  </div>
                </button>
                <button
                  type="button"
                  onClick={() => onDelete(item.id)}
                  title="Delete"
                  className="rounded-lg p-1.5 text-[#393A34]/70 opacity-70 transition hover:bg-[#393A34] hover:text-[#EDE0CD] group-hover:opacity-100"
                >
                  <Trash2 className="h-3.5 w-3.5" />
                </button>
              </div>
            );
          })}
        </div>
      )}
    </aside>
  );
}

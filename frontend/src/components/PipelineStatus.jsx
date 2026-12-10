import { CheckCircle2, Loader2 } from "lucide-react";

const STEPS = [
  "Validating YouTube URL & fetching metadata",
  "Checking captions (or running Whisper speech-to-text)",
  "Generating summary, timestamps & study notes",
  "Building PDF & indexing for search",
];

export default function PipelineStatus({ activeStep }) {
  return (
    <div className="rounded-2xl border border-[#D4C5AF] bg-[#F7F1E7] p-5 shadow-sm">
      <div className="mb-3 flex items-center gap-2 text-sm font-medium text-[#181A18]">
        <Loader2 className="h-4 w-4 animate-spin text-[#697665]" />
        Processing video...
      </div>
      <div className="grid grid-cols-1 gap-2.5 sm:grid-cols-2">
        {STEPS.map((label, idx) => {
          const done = idx < activeStep;
          const current = idx === activeStep;
          return (
            <div
              key={label}
              className={`flex items-center gap-2.5 rounded-xl border px-3.5 py-2.5 text-xs transition ${
                done
                  ? "border-[#697665]/50 bg-[#697665]/15 text-[#181A18] font-medium"
                  : current
                    ? "border-[#393A34]/40 bg-[#EDE0CD] text-[#181A18] font-medium"
                    : "border-[#D4C5AF] bg-[#EDE0CD]/40 text-[#393A34]/60"
              }`}
            >
              {done ? (
                <CheckCircle2 className="h-4 w-4 shrink-0 text-[#697665]" />
              ) : current ? (
                <Loader2 className="h-4 w-4 shrink-0 animate-spin text-[#393A34]" />
              ) : (
                <span className="h-2 w-2 shrink-0 rounded-full bg-[#D4C5AF]" />
              )}
              <span>{label}</span>
            </div>
          );
        })}
      </div>
    </div>
  );
}

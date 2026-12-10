import { useState } from "react";
import {
  AudioLines,
  BookOpenCheck,
  FileDown,
  FileText,
  Loader2,
  RefreshCw,
  Youtube,
} from "lucide-react";

const WORKFLOW_CARDS = [
  {
    icon: AudioLines,
    title: "Transcript or Audio",
    desc: "Uses YouTube captions when available; falls back to Whisper STT otherwise.",
  },
  {
    icon: FileText,
    title: "Structured Summary",
    desc: "Extracts key timestamps, core concepts, and organized bullet points.",
  },
  {
    icon: BookOpenCheck,
    title: "Study Notes",
    desc: "Clean, readable notes with key takeaways ready for review.",
  },
  {
    icon: FileDown,
    title: "PDF Export",
    desc: "Generates a formatted ReportLab PDF you can download in one click.",
  },
];

export default function HeroInput({ onGenerate, loading }) {
  const [url, setUrl] = useState("");
  const [language, setLanguage] = useState("en");
  const [forceRefresh, setForceRefresh] = useState(false);

  const handleSubmit = (e) => {
    e.preventDefault();
    if (!url.trim() || loading) return;
    onGenerate(url.trim(), language, forceRefresh);
  };

  return (
    <section className="rounded-2xl border border-[#D4C5AF] bg-[#F7F1E7] p-6 shadow-sm sm:p-8">
      <div className="mx-auto max-w-2xl text-center">
        <h1 className="text-2xl font-bold tracking-tight text-[#181A18] sm:text-3xl">
          Turn YouTube videos into clean study notes &amp; PDFs
        </h1>
        <p className="mt-2.5 text-sm text-[#393A34]">
          Paste a YouTube link below to extract the transcript, generate structured notes,
          and download a formatted PDF.
        </p>

        <form onSubmit={handleSubmit} className="mt-6 space-y-3">
          <div className="flex flex-col gap-2.5 sm:flex-row">
            <div className="relative flex-1">
              <Youtube className="pointer-events-none absolute left-3.5 top-1/2 h-4 w-4 -translate-y-1/2 text-[#697665]" />
              <input
                type="text"
                value={url}
                onChange={(e) => setUrl(e.target.value)}
                placeholder="https://www.youtube.com/watch?v=..."
                className="w-full rounded-xl border border-[#D4C5AF] bg-[#EDE0CD]/45 py-3 pl-10 pr-4 text-sm text-[#181A18] placeholder-[#393A34]/50 outline-none transition focus:border-[#697665] focus:ring-2 focus:ring-[#697665]/20"
                disabled={loading}
              />
            </div>

            <button
              type="submit"
              disabled={loading || !url.trim()}
              className="inline-flex items-center justify-center gap-2 rounded-xl bg-[#181A18] px-5 py-3 text-sm font-medium text-[#EDE0CD] transition hover:bg-[#393A34] disabled:cursor-not-allowed disabled:opacity-50"
            >
              {loading ? (
                <>
                  <Loader2 className="h-4 w-4 animate-spin" />
                  Processing...
                </>
              ) : (
                "Generate Notes"
              )}
            </button>
          </div>

          <div className="flex flex-wrap items-center justify-center gap-4 text-xs text-[#393A34]">
            <label className="flex items-center gap-2">
              <span>Language:</span>
              <select
                value={language}
                onChange={(e) => setLanguage(e.target.value)}
                disabled={loading}
                className="rounded-lg border border-[#D4C5AF] bg-[#EDE0CD]/60 px-2.5 py-1 text-[#181A18] outline-none focus:border-[#697665]"
              >
                <option value="en">English (en)</option>
                <option value="es">Spanish (es)</option>
                <option value="fr">French (fr)</option>
                <option value="de">German (de)</option>
                <option value="hi">Hindi (hi)</option>
                <option value="ja">Japanese (ja)</option>
              </select>
            </label>

            <label className="flex cursor-pointer items-center gap-1.5 select-none">
              <input
                type="checkbox"
                checked={forceRefresh}
                onChange={(e) => setForceRefresh(e.target.checked)}
                disabled={loading}
                className="h-3.5 w-3.5 rounded border-[#D4C5AF] accent-[#697665]"
              />
              <RefreshCw className="h-3 w-3 text-[#697665]" />
              <span>Reprocess if cached</span>
            </label>
          </div>
        </form>
      </div>

      <div className="mt-8 grid grid-cols-1 gap-3 sm:grid-cols-2 lg:grid-cols-4">
        {WORKFLOW_CARDS.map((card) => {
          const Icon = card.icon;
          return (
            <div
              key={card.title}
              className="rounded-xl border border-[#D4C5AF] bg-[#EDE0CD]/55 p-4"
            >
              <div className="mb-2.5 inline-flex h-8 w-8 items-center justify-center rounded-lg bg-[#697665] text-[#EDE0CD]">
                <Icon className="h-4 w-4" />
              </div>
              <h3 className="text-sm font-semibold text-[#181A18]">{card.title}</h3>
              <p className="mt-1 text-xs leading-relaxed text-[#393A34]">{card.desc}</p>
            </div>
          );
        })}
      </div>
    </section>
  );
}

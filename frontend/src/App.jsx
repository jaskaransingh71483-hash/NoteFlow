import { useEffect, useState } from "react";
import { AlertCircle } from "lucide-react";
import { api } from "./api/client";
import Header from "./components/Header";
import HeroInput from "./components/HeroInput";
import HistorySidebar from "./components/HistorySidebar";
import NotesViewer from "./components/NotesViewer";
import PipelineStatus from "./components/PipelineStatus";
import SemanticSearchModal from "./components/SemanticSearchModal";

export default function App() {
  const [health, setHealth] = useState(null);
  const [history, setHistory] = useState([]);
  const [currentNote, setCurrentNote] = useState(null);
  const [loading, setLoading] = useState(false);
  const [activeStep, setActiveStep] = useState(0);
  const [error, setError] = useState("");
  const [showHistory, setShowHistory] = useState(true);
  const [searchOpen, setSearchOpen] = useState(false);

  const refreshHistory = async () => {
    try {
      const items = await api.listNotes();
      setHistory(items);
    } catch {
      // ignore initial load errors if backend is still starting
    }
  };

  useEffect(() => {
    api.health().then(setHealth).catch(() => {});
    refreshHistory();
  }, []);

  useEffect(() => {
    if (!loading) {
      setActiveStep(0);
      return;
    }
    const timers = [
      setTimeout(() => setActiveStep(1), 700),
      setTimeout(() => setActiveStep(2), 1800),
      setTimeout(() => setActiveStep(3), 3500),
    ];
    return () => timers.forEach(clearTimeout);
  }, [loading]);

  const handleGenerate = async (url, language, forceRefresh) => {
    setLoading(true);
    setError("");
    setActiveStep(0);
    try {
      const note = await api.generateNotes(url, language, forceRefresh);
      setCurrentNote(note);
      await refreshHistory();
    } catch (err) {
      setError(err.message || "Failed to generate notes for this video.");
    } finally {
      setLoading(false);
    }
  };

  const handleSelectNote = async (id) => {
    setError("");
    try {
      const note = await api.getNote(id);
      setCurrentNote(note);
    } catch (err) {
      setError(err.message || "Failed to load note.");
    }
  };

  const handleDeleteNote = async (id) => {
    try {
      await api.deleteNote(id);
      if (currentNote?.id === id) {
        setCurrentNote(null);
      }
      await refreshHistory();
    } catch (err) {
      setError(err.message || "Failed to delete note.");
    }
  };

  return (
    <div className="min-h-screen bg-[#EDE0CD] text-[#181A18]">
      <Header
        health={health}
        onOpenSearch={() => setSearchOpen(true)}
        onToggleHistory={() => setShowHistory((v) => !v)}
        historyCount={history.length}
        showHistory={showHistory}
      />

      <main className="mx-auto max-w-7xl px-4 py-6 sm:px-6 lg:px-8">
        <div className="grid grid-cols-1 gap-6 lg:grid-cols-12">
          <div className={showHistory ? "space-y-6 lg:col-span-9" : "space-y-6 lg:col-span-12"}>
            <HeroInput onGenerate={handleGenerate} loading={loading} />

            {error && (
              <div className="flex items-start gap-3 rounded-xl border border-[#393A34]/30 bg-[#F7F1E7] p-4 text-sm text-[#181A18]">
                <AlertCircle className="mt-0.5 h-4 w-4 shrink-0 text-[#393A34]" />
                <span>{error}</span>
              </div>
            )}

            {loading && <PipelineStatus activeStep={activeStep} />}

            {!loading && currentNote && (
              <NotesViewer note={currentNote} onDelete={handleDeleteNote} />
            )}
          </div>

          {showHistory && (
            <div className="lg:col-span-3">
              <HistorySidebar
                items={history}
                selectedId={currentNote?.id}
                onSelect={handleSelectNote}
                onDelete={handleDeleteNote}
                onClose={() => setShowHistory(false)}
              />
            </div>
          )}
        </div>
      </main>

      <SemanticSearchModal
        isOpen={searchOpen}
        onClose={() => setSearchOpen(false)}
        onSelectNote={handleSelectNote}
      />
    </div>
  );
}

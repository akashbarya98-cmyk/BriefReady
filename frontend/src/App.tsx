import { useCallback, useEffect, useRef, useState } from "react";
import { BriefWorkspace } from "./components/BriefWorkspace";
import { Header, type BackendHealthState } from "./components/Header";
import { RequestIntake } from "./components/RequestIntake";
import { analyzeRequest, ApiError, checkHealth } from "./lib/api";
import { clearSession, loadSession, saveSession } from "./lib/storage";
import type { BriefDocument } from "./types/brief";

const MAX_HEALTH_RETRIES = 3;
const RETRY_DELAY_MS = 5000;

export function App() {
  const [initialSession] = useState(() => loadSession());
  const [draftInput, setDraftInput] = useState<string>(
    initialSession.draftInput
  );
  const [activeBrief, setActiveBrief] = useState<BriefDocument | null>(
    initialSession.activeBrief
  );
  const [validationWarnings, setValidationWarnings] = useState<string[]>(
    initialSession.validationWarnings
  );

  const [health, setHealth] = useState<BackendHealthState>({
    status: "checking",
    isSlow: false,
  });
  const [isAnalyzing, setIsAnalyzing] = useState(false);
  const [analyzeError, setAnalyzeError] = useState<string | null>(null);
  const retryTimerRef = useRef<number | null>(null);
  const analyzingLockRef = useRef(false);

  const clearRetryTimer = () => {
    if (retryTimerRef.current !== null) {
      window.clearTimeout(retryTimerRef.current);
      retryTimerRef.current = null;
    }
  };

  const refreshHealth = useCallback((attempt = 0) => {
    clearRetryTimer();
    setHealth({ status: "checking", isSlow: attempt > 0 });

    const slowTimer = window.setTimeout(() => {
      setHealth((prev) =>
        prev.status === "checking" ? { status: "checking", isSlow: true } : prev
      );
    }, 2500);

    void checkHealth(8000)
      .then((data) => {
        window.clearTimeout(slowTimer);
        setHealth({ status: "connected", data });
      })
      .catch((err) => {
        window.clearTimeout(slowTimer);
        if (attempt < MAX_HEALTH_RETRIES) {
          setHealth({ status: "checking", isSlow: true });
          retryTimerRef.current = window.setTimeout(() => {
            refreshHealth(attempt + 1);
          }, RETRY_DELAY_MS);
          return;
        }
        const message =
          err instanceof Error ? err.message : "Unable to reach backend API";
        setHealth({ status: "offline", message });
      });
  }, []);

  useEffect(() => {
    refreshHealth(0);
    return () => clearRetryTimer();
  }, [refreshHealth]);

  useEffect(() => {
    saveSession({
      draftInput,
      activeBrief,
      validationWarnings,
    });
  }, [draftInput, activeBrief, validationWarnings]);

  const handleAnalyze = async (
    originalRequest: string,
    aiConsentGranted: boolean
  ) => {
    if (analyzingLockRef.current) {
      return;
    }
    analyzingLockRef.current = true;
    setIsAnalyzing(true);
    setAnalyzeError(null);
    try {
      const response = await analyzeRequest({
        original_request: originalRequest,
        ai_consent_granted: aiConsentGranted,
      });
      setActiveBrief(response.brief);
      setValidationWarnings(response.validation_warnings);
    } catch (err) {
      if (err instanceof ApiError) {
        setAnalyzeError(err.message);
      } else if (err instanceof Error) {
        setAnalyzeError(err.message);
      } else {
        setAnalyzeError("An unexpected error occurred during analysis.");
      }
    } finally {
      analyzingLockRef.current = false;
      setIsAnalyzing(false);
    }
  };

  const handleResetBrief = () => {
    setActiveBrief(null);
    setValidationWarnings([]);
    setAnalyzeError(null);
    setDraftInput("");
    clearSession();
  };

  return (
    <div className="min-h-screen bg-slate-50 text-slate-900 flex flex-col">
      <Header
        health={health}
        hasActiveBrief={activeBrief !== null}
        onResetBrief={handleResetBrief}
        onRetryHealth={() => refreshHealth(0)}
      />

      <main className="flex-1">
        {activeBrief === null ? (
          <RequestIntake
            draftInput={draftInput}
            onDraftChange={setDraftInput}
            onAnalyze={handleAnalyze}
            isLoading={isAnalyzing}
            errorMessage={analyzeError}
          />
        ) : (
          <BriefWorkspace
            brief={activeBrief}
            validationWarnings={validationWarnings}
            onUpdateBrief={setActiveBrief}
          />
        )}
      </main>

      <footer className="border-t border-slate-200 bg-white py-3.5 px-4 text-center text-xs text-slate-500">
        BriefReady MVP · Local-first browser storage · AI analysis runs only
        after explicit consent · Backend provenance verification is
        authoritative.
      </footer>
    </div>
  );
}

export default App;

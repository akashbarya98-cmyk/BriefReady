import { useCallback, useEffect, useState } from "react";
import { BriefWorkspace } from "./components/BriefWorkspace";
import { Header, type BackendHealthState } from "./components/Header";
import { RequestIntake } from "./components/RequestIntake";
import { analyzeRequest, ApiError, checkHealth } from "./lib/api";
import { clearSession, loadSession, saveSession } from "./lib/storage";
import type { BriefDocument } from "./types/brief";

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

  const refreshHealth = useCallback(async () => {
    setHealth({ status: "checking", isSlow: false });
    const slowTimer = window.setTimeout(() => {
      setHealth((prev) =>
        prev.status === "checking" ? { status: "checking", isSlow: true } : prev
      );
    }, 2500);

    try {
      const data = await checkHealth(10000);
      setHealth({ status: "connected", data });
    } catch (err) {
      const message =
        err instanceof Error ? err.message : "Unable to reach backend API";
      setHealth({ status: "offline", message });
    } finally {
      window.clearTimeout(slowTimer);
    }
  }, []);

  useEffect(() => {
    void refreshHealth();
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
        onRetryHealth={() => void refreshHealth()}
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
    </div>
  );
}

export default App;

import { useEffect, useRef, useState } from "react";
import {
  AlertCircle,
  ArrowRight,
  ChevronDown,
  ChevronUp,
  Clock,
  Loader2,
  RefreshCw,
  ShieldCheck,
  Sparkles,
} from "lucide-react";
import { SAMPLE_REQUESTS } from "../data/sampleRequests";

const PROGRESS_STEPS = [
  "Validating input...",
  "Analyzing with Gemini...",
  "Running backend evidence verification...",
];

interface RequestIntakeProps {
  draftInput: string;
  onDraftChange: (value: string) => void;
  onAnalyze: (originalRequest: string, consentGranted: boolean) => Promise<void>;
  isLoading: boolean;
  errorMessage: string | null;
}

export function RequestIntake({
  draftInput,
  onDraftChange,
  onAnalyze,
  isLoading,
  errorMessage,
}: RequestIntakeProps) {
  const [consentGranted, setConsentGranted] = useState(false);
  const [privacyOpen, setPrivacyOpen] = useState(false);
  const [stepIndex, setStepIndex] = useState(0);
  const [showColdStartNote, setShowColdStartNote] = useState(false);
  const isSubmittingRef = useRef(false);

  useEffect(() => {
    if (!isLoading) {
      isSubmittingRef.current = false;
      setStepIndex(0);
      setShowColdStartNote(false);
      return;
    }

    const step1 = window.setTimeout(() => setStepIndex(1), 900);
    const step2 = window.setTimeout(() => setStepIndex(2), 2600);
    const slowTimer = window.setTimeout(() => setShowColdStartNote(true), 6000);

    return () => {
      window.clearTimeout(step1);
      window.clearTimeout(step2);
      window.clearTimeout(slowTimer);
    };
  }, [isLoading]);

  const trimmed = draftInput.trim();
  const charCount = draftInput.length;
  const trimmedLen = trimmed.length;
  const wordCount = trimmed ? trimmed.split(/\s+/).length : 0;
  const alphaCount = (trimmed.match(/[a-zA-Z]/g) ?? []).length;

  const isTooShort = trimmedLen > 0 && trimmedLen < 10;
  const isNearingLimit = charCount >= 9000 && charCount < 10000;
  const isAtLimit = charCount === 10000;
  const isTooLong = charCount > 10000 || trimmedLen > 10000;
  const needsAlpha = trimmedLen >= 10 && alphaCount < 3;
  const isInputValid =
    trimmedLen >= 10 && charCount <= 10000 && trimmedLen <= 10000 && alphaCount >= 3;
  const canSubmit = isInputValid && consentGranted && !isLoading;

  const triggerAnalyze = async () => {
    if (!canSubmit || isSubmittingRef.current) {
      return;
    }
    isSubmittingRef.current = true;
    try {
      await onAnalyze(draftInput, consentGranted);
    } finally {
      isSubmittingRef.current = false;
    }
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    await triggerAnalyze();
  };

  return (
    <div className="max-w-3xl mx-auto px-4 sm:px-6 py-10">
      <div className="mb-6">
        <h2 className="text-2xl font-bold tracking-tight text-slate-900">
          Turn vague client requests into clear, evidence-backed project briefs.
        </h2>
        <p className="mt-1.5 text-sm text-slate-600">
          BriefReady separates client-stated facts from ambiguous wording,
          missing decisions, and AI suggestions.
        </p>
      </div>

      <form
        onSubmit={(e) => void handleSubmit(e)}
        className="rounded-xl border border-slate-200 bg-white p-6 shadow-sm space-y-5"
      >
        <div>
          <div className="flex flex-wrap items-center justify-between gap-2 mb-2">
            <span className="text-xs font-semibold uppercase tracking-wider text-slate-500">
              Try a Sample Client Request
            </span>
          </div>
          <div className="flex flex-wrap gap-2">
            {SAMPLE_REQUESTS.map((preset) => (
              <button
                key={preset.id}
                type="button"
                disabled={isLoading}
                onClick={() => onDraftChange(preset.text)}
                className="inline-flex items-center gap-1.5 rounded-full border border-slate-200 bg-slate-50 px-3 py-1 text-xs font-medium text-slate-700 hover:border-blue-300 hover:bg-blue-50 hover:text-blue-700 transition-colors disabled:opacity-50"
              >
                <Sparkles className="h-3 w-3 text-blue-600" />
                {preset.label}
              </button>
            ))}
          </div>
        </div>

        <div>
          <div className="flex items-center justify-between mb-1.5">
            <label
              htmlFor="client-request-input"
              className="text-sm font-semibold text-slate-900"
            >
              Raw Client Request
            </label>
            <span
              className={`text-xs ${
                isTooLong
                  ? "text-rose-600 font-medium"
                  : isNearingLimit || isAtLimit
                    ? "text-amber-700 font-medium"
                    : "text-slate-500"
              }`}
            >
              {wordCount} {wordCount === 1 ? "word" : "words"} ·{" "}
              {charCount.toLocaleString()} / 10,000 chars
            </span>
          </div>

          <textarea
            id="client-request-input"
            rows={7}
            value={draftInput}
            disabled={isLoading}
            onChange={(e) => onDraftChange(e.target.value)}
            placeholder="Paste the exact email, WhatsApp message, or DM from your client..."
            className="w-full rounded-lg border border-slate-300 bg-white px-3.5 py-2.5 text-sm text-slate-900 placeholder:text-slate-400 focus:border-blue-600 focus:outline-none focus:ring-2 focus:ring-blue-600/20 disabled:bg-slate-50 disabled:text-slate-500"
          />

          <div className="mt-1.5 min-h-[18px]">
            {isTooShort && (
              <p className="text-xs text-amber-700">
                Please enter at least 10 characters so there is enough context to
                analyze.
              </p>
            )}
            {needsAlpha && (
              <p className="text-xs text-amber-700">
                Please include meaningful text (at least 3 letters).
              </p>
            )}
            {isNearingLimit && (
              <p className="text-xs text-amber-700">
                Approaching the 10,000 character MVP limit (
                {(10000 - charCount).toLocaleString()} characters remaining).
              </p>
            )}
            {isAtLimit && (
              <p className="text-xs text-amber-700">
                You have reached the 10,000 character MVP limit.
              </p>
            )}
            {isTooLong && (
              <p className="text-xs text-rose-600">
                Request exceeds the 10,000 character MVP limit.
              </p>
            )}
          </div>
        </div>

        <div className="rounded-lg border border-slate-200 bg-slate-50 p-4 space-y-2.5">
          <label className="flex items-start gap-3 cursor-pointer">
            <input
              type="checkbox"
              checked={consentGranted}
              disabled={isLoading}
              onChange={(e) => setConsentGranted(e.target.checked)}
              className="mt-0.5 h-4 w-4 rounded border-slate-300 text-blue-600 focus:ring-blue-600"
            />
            <span className="text-xs text-slate-700 leading-relaxed">
              <span className="inline-flex items-center gap-1 font-semibold text-slate-900 mr-1">
                <ShieldCheck className="h-3.5 w-3.5 text-blue-600" />
                AI Processing Consent:
              </span>
              Once checked, the original client request is sent to the
              BriefReady backend and Google Gemini API for structured analysis.
              Raw client text and your project brief are stored only in your
              browser&apos;s localStorage and are never written to a server
              database.
            </span>
          </label>

          <div className="pl-7">
            <button
              type="button"
              aria-expanded={privacyOpen}
              onClick={() => setPrivacyOpen((prev) => !prev)}
              className="inline-flex items-center gap-1 text-xs font-medium text-blue-700 hover:text-blue-800 transition-colors"
            >
              <span>How is my data handled?</span>
              {privacyOpen ? (
                <ChevronUp className="h-3.5 w-3.5" />
              ) : (
                <ChevronDown className="h-3.5 w-3.5" />
              )}
            </button>

            {privacyOpen && (
              <div className="mt-2 rounded-md border border-slate-200 bg-white p-3 text-xs text-slate-600 space-y-1.5 leading-relaxed">
                <p>
                  <strong className="text-slate-800">
                    1. What leaves the browser:
                  </strong>{" "}
                  Only the submitted request text (and later any attested client
                  answers) is sent over HTTPS to the FastAPI backend and Google
                  Gemini after you grant explicit consent.
                </p>
                <p>
                  <strong className="text-slate-800">
                    2. Where your project lives:
                  </strong>{" "}
                  Your active brief and edits are saved locally in browser{" "}
                  <code className="font-mono text-[11px] bg-slate-100 px-1 rounded">
                    localStorage
                  </code>{" "}
                  — there is no server-side database or user account in this
                  MVP.
                </p>
                <p>
                  <strong className="text-slate-800">
                    3. Where the Gemini API key lives:
                  </strong>{" "}
                  The Gemini API key is stored strictly server-side in backend
                  environment variables and is never exposed to the browser.
                </p>
              </div>
            )}
          </div>
        </div>

        {errorMessage && (
          <div className="rounded-lg border border-rose-200 bg-rose-50 p-4 flex items-start justify-between gap-3">
            <div className="flex items-start gap-2.5">
              <AlertCircle className="h-4 w-4 text-rose-600 shrink-0 mt-0.5" />
              <div className="text-xs text-rose-800 leading-relaxed">
                <p className="font-semibold">Analysis could not be completed</p>
                <p className="mt-0.5">{errorMessage}</p>
              </div>
            </div>
            <button
              type="button"
              onClick={() => void triggerAnalyze()}
              disabled={!canSubmit}
              className="inline-flex items-center gap-1 rounded-md border border-rose-300 bg-white px-2.5 py-1 text-xs font-medium text-rose-700 hover:bg-rose-50 shrink-0 disabled:opacity-50"
            >
              <RefreshCw className="h-3 w-3" />
              Retry
            </button>
          </div>
        )}

        {isLoading && (
          <div className="rounded-lg border border-blue-200 bg-blue-50 p-4 space-y-2">
            <div className="flex items-center gap-2 text-xs font-semibold text-blue-900">
              <Loader2 className="h-4 w-4 animate-spin text-blue-600" />
              <span>{PROGRESS_STEPS[stepIndex]}</span>
            </div>
            {showColdStartNote && (
              <div className="flex items-center gap-1.5 text-xs text-blue-800">
                <Clock className="h-3.5 w-3.5 shrink-0" />
                <span>
                  First request may take 20–40 seconds while the free backend
                  server wakes up...
                </span>
              </div>
            )}
          </div>
        )}

        <div className="flex items-center justify-between gap-4 pt-1">
          <p className="text-xs text-slate-500">
            Your original client wording is always preserved verbatim.
          </p>
          <button
            type="submit"
            disabled={!canSubmit}
            className="inline-flex items-center gap-2 rounded-lg bg-blue-600 px-4 py-2.5 text-sm font-semibold text-white shadow-sm hover:bg-blue-700 transition-colors disabled:bg-slate-300 disabled:cursor-not-allowed"
          >
            {isLoading ? (
              <>
                <Loader2 className="h-4 w-4 animate-spin" />
                Analyzing Request...
              </>
            ) : (
              <>
                Analyze Request
                <ArrowRight className="h-4 w-4" />
              </>
            )}
          </button>
        </div>
      </form>
    </div>
  );
}

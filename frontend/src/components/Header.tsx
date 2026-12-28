import { useState } from "react";
import {
  AlertTriangle,
  CheckCircle2,
  FileText,
  Loader2,
  Plus,
  WifiOff,
} from "lucide-react";
import type { HealthResponse } from "../types/brief";

export type BackendHealthState =
  | { status: "checking"; isSlow?: boolean }
  | { status: "connected"; data: HealthResponse }
  | { status: "offline"; message: string };

interface HeaderProps {
  health: BackendHealthState;
  hasActiveBrief: boolean;
  onResetBrief: () => void;
  onRetryHealth: () => void;
}

export function Header({
  health,
  hasActiveBrief,
  onResetBrief,
  onRetryHealth,
}: HeaderProps) {
  const [confirmingNew, setConfirmingNew] = useState(false);

  const handleConfirmReset = () => {
    setConfirmingNew(false);
    onResetBrief();
  };

  return (
    <header className="border-b border-slate-200 bg-white">
      <div className="max-w-7xl mx-auto px-4 sm:px-6 py-3.5 flex flex-wrap items-center justify-between gap-3">
        <div className="flex items-center gap-3">
          <div className="h-9 w-9 rounded-lg bg-slate-900 text-white flex items-center justify-center shadow-sm">
            <FileText className="h-5 w-5" />
          </div>
          <div>
            <h1 className="text-lg font-bold tracking-tight text-slate-900 leading-tight">
              BriefReady
            </h1>
            <p className="text-xs text-slate-500">
              Define the scope before you build.
            </p>
          </div>
        </div>

        <div className="flex flex-wrap items-center gap-2.5">
          {health.status === "checking" && (
            <span
              className={`inline-flex items-center gap-1.5 rounded-full border px-3 py-1 text-xs font-medium ${
                health.isSlow
                  ? "border-amber-200 bg-amber-50 text-amber-900"
                  : "border-slate-200 bg-slate-50 text-slate-600"
              }`}
            >
              <Loader2
                className={`h-3.5 w-3.5 animate-spin ${
                  health.isSlow ? "text-amber-600" : "text-slate-500"
                }`}
              />
              {health.isSlow ? "Waking up backend..." : "Checking backend..."}
            </span>
          )}

          {health.status === "connected" && (
            <>
              <span className="inline-flex items-center gap-1.5 rounded-full border border-emerald-200 bg-emerald-50 px-3 py-1 text-xs font-medium text-emerald-800">
                <CheckCircle2 className="h-3.5 w-3.5 text-emerald-600" />
                Connected
              </span>
              {!health.data.gemini_configured && (
                <span
                  title="Set GEMINI_API_KEY in backend/.env to run live analysis"
                  className="inline-flex items-center gap-1.5 rounded-full border border-amber-200 bg-amber-50 px-3 py-1 text-xs font-medium text-amber-900"
                >
                  <AlertTriangle className="h-3.5 w-3.5 text-amber-600" />
                  Gemini key missing
                </span>
              )}
            </>
          )}

          {health.status === "offline" && (
            <button
              type="button"
              onClick={onRetryHealth}
              title={health.message}
              className="inline-flex items-center gap-1.5 rounded-full border border-rose-200 bg-rose-50 px-3 py-1 text-xs font-medium text-rose-800 hover:bg-rose-100 transition-colors"
            >
              <WifiOff className="h-3.5 w-3.5 text-rose-600" />
              Backend Offline — Retry
            </button>
          )}

          {hasActiveBrief &&
            (confirmingNew ? (
              <div className="inline-flex items-center gap-1.5 rounded-lg border border-slate-200 bg-slate-50 px-2.5 py-1 text-xs">
                <span className="text-slate-700 font-medium">
                  Start new request?
                </span>
                <button
                  type="button"
                  onClick={handleConfirmReset}
                  className="rounded bg-blue-600 px-2 py-0.5 font-medium text-white hover:bg-blue-700 transition-colors"
                >
                  Confirm
                </button>
                <button
                  type="button"
                  onClick={() => setConfirmingNew(false)}
                  className="rounded px-1.5 py-0.5 font-medium text-slate-600 hover:bg-slate-200 transition-colors"
                >
                  Cancel
                </button>
              </div>
            ) : (
              <button
                type="button"
                onClick={() => setConfirmingNew(true)}
                className="inline-flex items-center gap-1.5 rounded-lg border border-slate-200 bg-white px-3 py-1.5 text-xs font-semibold text-slate-700 hover:bg-slate-50 transition-colors"
              >
                <Plus className="h-3.5 w-3.5" />
                New Request
              </button>
            ))}
        </div>
      </div>
    </header>
  );
}

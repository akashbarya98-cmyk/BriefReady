import { useEffect, useState } from "react";
import {
  AlertCircle,
  CheckCircle2,
  FileText,
  Loader2,
  RefreshCw,
  Sparkles,
} from "lucide-react";
import { checkHealth } from "./lib/api";
import type { HealthResponse } from "./types/brief";

type ConnectionState =
  | { status: "loading" }
  | { status: "connected"; data: HealthResponse }
  | { status: "error"; message: string };

export function App() {
  const [health, setHealth] = useState<ConnectionState>({ status: "loading" });

  const loadHealth = async () => {
    setHealth({ status: "loading" });
    try {
      const data = await checkHealth();
      setHealth({ status: "connected", data });
    } catch (err) {
      const message =
        err instanceof Error ? err.message : "Unable to reach backend API";
      setHealth({ status: "error", message });
    }
  };

  useEffect(() => {
    void loadHealth();
  }, []);

  return (
    <div className="min-h-screen bg-slate-50 text-slate-900 flex flex-col">
      <header className="border-b border-slate-200 bg-white">
        <div className="max-w-5xl mx-auto px-6 py-4 flex items-center justify-between gap-4">
          <div className="flex items-center gap-3">
            <div className="h-9 w-9 rounded-lg bg-slate-900 text-white flex items-center justify-center">
              <FileText className="h-5 w-5" />
            </div>
            <div>
              <h1 className="text-lg font-semibold tracking-tight text-slate-900">
                BriefReady
              </h1>
              <p className="text-xs text-slate-500">
                Define the scope before you build.
              </p>
            </div>
          </div>

          <button
            type="button"
            onClick={() => void loadHealth()}
            className="inline-flex items-center gap-1.5 rounded-md border border-slate-200 bg-white px-3 py-1.5 text-xs font-medium text-slate-700 hover:bg-slate-50 transition-colors"
          >
            <RefreshCw
              className={`h-3.5 w-3.5 ${
                health.status === "loading" ? "animate-spin" : ""
              }`}
            />
            Recheck
          </button>
        </div>
      </header>

      <main className="flex-1 max-w-5xl w-full mx-auto px-6 py-12">
        <div className="rounded-xl border border-slate-200 bg-white p-6 shadow-sm">
          <h2 className="text-sm font-semibold uppercase tracking-wider text-slate-500">
            System Status
          </h2>

          <div className="mt-4 grid gap-4 sm:grid-cols-2">
            <div className="rounded-lg border border-slate-200 p-4">
              <div className="text-xs font-medium text-slate-500">
                Backend API
              </div>
              <div className="mt-2 flex items-center gap-2">
                {health.status === "loading" && (
                  <>
                    <Loader2 className="h-4 w-4 animate-spin text-slate-500" />
                    <span className="text-sm font-medium text-slate-700">
                      Checking connection...
                    </span>
                  </>
                )}
                {health.status === "connected" && (
                  <>
                    <CheckCircle2 className="h-4 w-4 text-emerald-600" />
                    <span className="text-sm font-medium text-emerald-700">
                      Connected ({health.data.service})
                    </span>
                  </>
                )}
                {health.status === "error" && (
                  <>
                    <AlertCircle className="h-4 w-4 text-rose-600" />
                    <span className="text-sm font-medium text-rose-700">
                      Disconnected
                    </span>
                  </>
                )}
              </div>
              {health.status === "error" && (
                <p className="mt-1.5 text-xs text-rose-600">{health.message}</p>
              )}
            </div>

            <div className="rounded-lg border border-slate-200 p-4">
              <div className="text-xs font-medium text-slate-500">
                Gemini Configuration
              </div>
              <div className="mt-2 flex items-center gap-2">
                {health.status === "loading" && (
                  <>
                    <Loader2 className="h-4 w-4 animate-spin text-slate-500" />
                    <span className="text-sm font-medium text-slate-700">
                      Waiting for backend...
                    </span>
                  </>
                )}
                {health.status === "connected" &&
                  (health.data.gemini_configured ? (
                    <>
                      <Sparkles className="h-4 w-4 text-emerald-600" />
                      <span className="text-sm font-medium text-emerald-700">
                        Configured ({health.data.model})
                      </span>
                    </>
                  ) : (
                    <>
                      <AlertCircle className="h-4 w-4 text-amber-600" />
                      <span className="text-sm font-medium text-amber-700">
                        Missing Key (model: {health.data.model})
                      </span>
                    </>
                  ))}
                {health.status === "error" && (
                  <span className="text-sm text-slate-400">Unavailable</span>
                )}
              </div>
            </div>
          </div>
        </div>
      </main>
    </div>
  );
}

export default App;

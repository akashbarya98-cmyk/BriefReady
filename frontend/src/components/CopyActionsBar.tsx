import { useState } from "react";
import { Check, Copy, Eye, EyeOff } from "lucide-react";
import {
  copyToClipboard,
  formatClientQuestions,
  formatDeliverablesChecklist,
  formatFullBrief,
} from "../lib/formatters";
import type { BriefDocument } from "../types/brief";

type CopyKey = "full" | "deliverables" | "questions";

interface CopyActionsBarProps {
  brief: BriefDocument;
}

export function CopyActionsBar({ brief }: CopyActionsBarProps) {
  const [copiedKey, setCopiedKey] = useState<CopyKey | null>(null);
  const [previewOpen, setPreviewOpen] = useState(false);
  const [activeTab, setActiveTab] = useState<CopyKey>("full");

  const getTextForKey = (key: CopyKey): string => {
    switch (key) {
      case "full":
        return formatFullBrief(brief);
      case "deliverables":
        return formatDeliverablesChecklist(brief);
      case "questions":
        return formatClientQuestions(brief);
    }
  };

  const handleCopy = async (key: CopyKey) => {
    const ok = await copyToClipboard(getTextForKey(key));
    if (ok) {
      setCopiedKey(key);
      window.setTimeout(() => {
        setCopiedKey((prev) => (prev === key ? null : prev));
      }, 2000);
    }
  };

  return (
    <div className="rounded-xl border border-slate-200 bg-white p-4 shadow-sm space-y-3">
      <div className="flex flex-wrap items-center justify-between gap-2.5">
        <div className="flex flex-wrap items-center gap-2">
          <button
            type="button"
            onClick={() => void handleCopy("full")}
            className="inline-flex items-center gap-1.5 rounded-lg bg-blue-600 px-3.5 py-2 text-xs font-semibold text-white hover:bg-blue-700 transition-colors"
          >
            {copiedKey === "full" ? (
              <>
                <Check className="h-3.5 w-3.5" />
                Copied!
              </>
            ) : (
              <>
                <Copy className="h-3.5 w-3.5" />
                Copy Full Brief
              </>
            )}
          </button>

          <button
            type="button"
            onClick={() => void handleCopy("deliverables")}
            className="inline-flex items-center gap-1.5 rounded-lg border border-slate-200 bg-white px-3.5 py-2 text-xs font-semibold text-slate-700 hover:bg-slate-50 transition-colors"
          >
            {copiedKey === "deliverables" ? (
              <>
                <Check className="h-3.5 w-3.5 text-emerald-600" />
                <span className="text-emerald-700">Copied!</span>
              </>
            ) : (
              <>
                <Copy className="h-3.5 w-3.5 text-slate-500" />
                Copy Deliverables
              </>
            )}
          </button>

          <button
            type="button"
            onClick={() => void handleCopy("questions")}
            className="inline-flex items-center gap-1.5 rounded-lg border border-slate-200 bg-white px-3.5 py-2 text-xs font-semibold text-slate-700 hover:bg-slate-50 transition-colors"
          >
            {copiedKey === "questions" ? (
              <>
                <Check className="h-3.5 w-3.5 text-emerald-600" />
                <span className="text-emerald-700">Copied!</span>
              </>
            ) : (
              <>
                <Copy className="h-3.5 w-3.5 text-slate-500" />
                Copy Questions for Client
              </>
            )}
          </button>
        </div>

        <button
          type="button"
          onClick={() => setPreviewOpen((prev) => !prev)}
          className="inline-flex items-center gap-1.5 rounded-lg border border-slate-200 bg-slate-50 px-3 py-2 text-xs font-medium text-slate-700 hover:bg-slate-100 transition-colors"
        >
          {previewOpen ? (
            <>
              <EyeOff className="h-3.5 w-3.5" />
              Hide Export Preview
            </>
          ) : (
            <>
              <Eye className="h-3.5 w-3.5" />
              Preview Export
            </>
          )}
        </button>
      </div>

      {previewOpen && (
        <div className="rounded-lg border border-slate-200 bg-slate-50 p-3 space-y-2.5">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <div className="flex gap-1.5">
              {(
                [
                  { key: "full", label: "Full Brief" },
                  { key: "deliverables", label: "Deliverables" },
                  { key: "questions", label: "Client Questions" },
                ] as const
              ).map((tab) => (
                <button
                  key={tab.key}
                  type="button"
                  onClick={() => setActiveTab(tab.key)}
                  className={`rounded-md px-2.5 py-1 text-xs font-medium transition-colors ${
                    activeTab === tab.key
                      ? "bg-slate-900 text-white"
                      : "bg-white text-slate-700 border border-slate-200 hover:bg-slate-100"
                  }`}
                >
                  {tab.label}
                </button>
              ))}
            </div>

            <button
              type="button"
              onClick={() => void handleCopy(activeTab)}
              className="inline-flex items-center gap-1 rounded-md border border-slate-200 bg-white px-2.5 py-1 text-xs font-medium text-slate-700 hover:bg-slate-100"
            >
              {copiedKey === activeTab ? (
                <>
                  <Check className="h-3 w-3 text-emerald-600" />
                  Copied!
                </>
              ) : (
                <>
                  <Copy className="h-3 w-3" />
                  Copy
                </>
              )}
            </button>
          </div>

          <pre className="max-h-72 overflow-auto rounded-md border border-slate-200 bg-white p-3 text-xs text-slate-800 whitespace-pre-wrap font-mono leading-relaxed">
            {getTextForKey(activeTab)}
          </pre>
        </div>
      )}
    </div>
  );
}

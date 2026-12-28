import type { ReactNode } from "react";
import { AlertTriangle, Lock } from "lucide-react";
import type { BriefDocument } from "../types/brief";

interface OriginalRequestPanelProps {
  brief: BriefDocument;
  validationWarnings: string[];
  highlightedQuote: string | null;
}

function renderHighlightedText(
  sourceText: string,
  quote: string | null
): ReactNode {
  if (!quote || quote.trim().length < 2) {
    return sourceText;
  }

  let matchIndex = sourceText.indexOf(quote);
  let matchLength = quote.length;

  if (matchIndex === -1) {
    const trimmed = quote.trim();
    matchIndex = sourceText.toLowerCase().indexOf(trimmed.toLowerCase());
    matchLength = trimmed.length;
  }

  if (matchIndex === -1) {
    return sourceText;
  }

  const before = sourceText.slice(0, matchIndex);
  const matched = sourceText.slice(matchIndex, matchIndex + matchLength);
  const after = sourceText.slice(matchIndex + matchLength);

  return (
    <>
      {before}
      <mark className="bg-amber-200 text-slate-900 rounded px-0.5">
        {matched}
      </mark>
      {after}
    </>
  );
}

export function OriginalRequestPanel({
  brief,
  validationWarnings,
  highlightedQuote,
}: OriginalRequestPanelProps) {
  const clientStatedCount = brief.requirements.filter(
    (r) => r.provenance === "client_stated"
  ).length;
  const clientConfirmedCount = brief.requirements.filter(
    (r) => r.provenance === "client_confirmed"
  ).length;
  const tbcCount =
    brief.requirements.filter((r) => r.provenance === "to_be_confirmed").length +
    brief.missing_decisions.filter((d) => d.provenance === "to_be_confirmed")
      .length;
  const ambiguousCount = brief.ambiguous_phrases.filter(
    (a) => !a.resolved
  ).length;
  const openQuestionsCount = brief.questions.filter((q) => !q.answered).length;

  return (
    <div className="lg:sticky lg:top-6 space-y-4">
      <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <h2 className="text-sm font-semibold text-slate-900">
            Original Client Request — Preserved Verbatim
          </h2>
          <span className="inline-flex items-center gap-1 rounded-full border border-slate-200 bg-slate-100 px-2.5 py-0.5 text-[11px] font-medium text-slate-700">
            <Lock className="h-3 w-3 text-slate-500" />
            Immutable Source
          </span>
        </div>

        <blockquote className="mt-3 rounded-lg border border-slate-200 bg-slate-50 p-3.5 text-sm text-slate-800 whitespace-pre-wrap leading-relaxed font-normal">
          {renderHighlightedText(brief.original_request, highlightedQuote)}
        </blockquote>

        <p className="mt-2 text-[11px] text-slate-500">
          Hover or click any quoted requirement, ambiguous phrase, or deliverable
          on the right to highlight its source text. Substring matching is a
          baseline source check, not proof of semantic correctness.
        </p>

        <div className="mt-4 pt-4 border-t border-slate-100 grid grid-cols-2 gap-2.5 text-xs">
          <div className="rounded-lg bg-emerald-50/70 border border-emerald-100 px-3 py-2">
            <div className="text-emerald-700 font-medium">Client Stated</div>
            <div className="text-base font-bold text-emerald-900">
              {clientStatedCount}
            </div>
          </div>
          <div className="rounded-lg bg-blue-50/70 border border-blue-100 px-3 py-2">
            <div className="text-blue-700 font-medium">Client Confirmed</div>
            <div className="text-base font-bold text-blue-900">
              {clientConfirmedCount}
            </div>
          </div>
          <div className="rounded-lg bg-amber-50/70 border border-amber-100 px-3 py-2">
            <div className="text-amber-800 font-medium">To be confirmed</div>
            <div className="text-base font-bold text-amber-950">{tbcCount}</div>
          </div>
          <div className="rounded-lg bg-slate-50 border border-slate-200 px-3 py-2">
            <div className="text-slate-600 font-medium">
              Unclear / Questions
            </div>
            <div className="text-base font-bold text-slate-900">
              {ambiguousCount} / {openQuestionsCount}
            </div>
          </div>
        </div>

        {validationWarnings.length > 0 && (
          <div className="mt-4 rounded-lg border border-amber-200 bg-amber-50 p-3 space-y-1.5">
            <div className="flex items-center gap-1.5 text-xs font-semibold text-amber-900">
              <AlertTriangle className="h-3.5 w-3.5 text-amber-600" />
              Intake Warnings
            </div>
            <ul className="space-y-1 text-xs text-amber-900 list-disc list-inside">
              {validationWarnings.map((warning, idx) => (
                <li key={idx}>{warning}</li>
              ))}
            </ul>
          </div>
        )}
      </div>
    </div>
  );
}

import { useMemo, useState } from "react";
import {
  AlertTriangle,
  CheckCircle2,
  CheckSquare,
  HelpCircle,
  Info,
  MessageSquareText,
  Quote,
  ShieldAlert,
} from "lucide-react";
import type { BriefDocument, PriorityLevel } from "../types/brief";
import { OriginalRequestPanel } from "./OriginalRequestPanel";
import { ProvenanceBadge, ProvenanceLegend } from "./ProvenanceBadge";

type RequirementFilter =
  | "all"
  | "confirmed_stated"
  | "ai_suggestion"
  | "to_be_confirmed";

interface BriefWorkspaceProps {
  brief: BriefDocument;
  validationWarnings: string[];
}

function PriorityBadge({ priority }: { priority: PriorityLevel }) {
  const styles: Record<PriorityLevel, string> = {
    high: "bg-rose-50 text-rose-800 border-rose-200",
    medium: "bg-amber-50 text-amber-900 border-amber-200",
    low: "bg-slate-100 text-slate-700 border-slate-200",
  };
  const labels: Record<PriorityLevel, string> = {
    high: "High",
    medium: "Medium",
    low: "Low",
  };
  return (
    <span
      className={`inline-flex items-center rounded-full border px-2 py-0.5 text-[11px] font-semibold ${styles[priority]}`}
    >
      {labels[priority]} Impact
    </span>
  );
}

function formatTimestamp(iso: string): string {
  try {
    return new Date(iso).toLocaleString(undefined, {
      dateStyle: "medium",
      timeStyle: "short",
    });
  } catch {
    return iso;
  }
}

export function BriefWorkspace({
  brief,
  validationWarnings,
}: BriefWorkspaceProps) {
  const [highlightedQuote, setHighlightedQuote] = useState<string | null>(null);
  const [reqFilter, setReqFilter] = useState<RequirementFilter>("all");

  const filteredRequirements = useMemo(() => {
    switch (reqFilter) {
      case "confirmed_stated":
        return brief.requirements.filter(
          (r) =>
            r.provenance === "client_stated" ||
            r.provenance === "client_confirmed"
        );
      case "ai_suggestion":
        return brief.requirements.filter(
          (r) => r.provenance === "ai_suggestion"
        );
      case "to_be_confirmed":
        return brief.requirements.filter(
          (r) => r.provenance === "to_be_confirmed"
        );
      default:
        return brief.requirements;
    }
  }, [brief.requirements, reqFilter]);

  return (
    <div className="max-w-7xl mx-auto px-4 sm:px-6 py-8">
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-6 items-start">
        <aside className="lg:col-span-4 space-y-4">
          <OriginalRequestPanel
            brief={brief}
            validationWarnings={validationWarnings}
            highlightedQuote={highlightedQuote}
          />
          <ProvenanceLegend />
        </aside>

        <div className="lg:col-span-8 space-y-6">
          {/* Brief Header Card */}
          <section className="rounded-xl border border-slate-200 bg-white p-6 shadow-sm">
            <div className="flex flex-wrap items-start justify-between gap-3">
              <div>
                <h2 className="text-xl font-bold tracking-tight text-slate-900">
                  {brief.project_title}
                </h2>
                <p className="mt-2 text-sm text-slate-700 leading-relaxed">
                  {brief.project_summary}
                </p>
              </div>
              <div className="text-xs text-slate-500 text-right shrink-0">
                <div>Created {formatTimestamp(brief.created_at)}</div>
                <div>Updated {formatTimestamp(brief.updated_at)}</div>
              </div>
            </div>

            <div className="mt-4 flex items-center gap-2 rounded-lg border border-blue-200 bg-blue-50 px-3.5 py-2.5 text-xs text-blue-900">
              <Info className="h-4 w-4 text-blue-600 shrink-0" />
              <span>
                Draft generated immediately — unresolved fields stay explicitly
                labeled &apos;To be confirmed&apos;.
              </span>
            </div>
          </section>

          {/* Section 1: Requirements & Scope */}
          <section className="rounded-xl border border-slate-200 bg-white p-6 shadow-sm">
            <div className="flex flex-wrap items-center justify-between gap-3 mb-4">
              <div>
                <h3 className="text-base font-bold text-slate-900">
                  1. Requirements &amp; Scope ({brief.requirements.length})
                </h3>
                <p className="text-xs text-slate-500">
                  Every client-stated item is verified against the original
                  request.
                </p>
              </div>

              <div className="flex flex-wrap gap-1.5">
                {(
                  [
                    { key: "all", label: "All" },
                    { key: "confirmed_stated", label: "Confirmed / Stated" },
                    { key: "ai_suggestion", label: "AI Suggestions" },
                    { key: "to_be_confirmed", label: "To be confirmed" },
                  ] as const
                ).map((tab) => (
                  <button
                    key={tab.key}
                    type="button"
                    onClick={() => setReqFilter(tab.key)}
                    className={`rounded-full px-3 py-1 text-xs font-medium transition-colors ${
                      reqFilter === tab.key
                        ? "bg-blue-600 text-white"
                        : "bg-slate-100 text-slate-700 hover:bg-slate-200"
                    }`}
                  >
                    {tab.label}
                  </button>
                ))}
              </div>
            </div>

            {filteredRequirements.length === 0 ? (
              <p className="text-sm text-slate-500 py-4">
                No requirements match this filter.
              </p>
            ) : (
              <div className="space-y-3">
                {filteredRequirements.map((req) => (
                  <div
                    key={req.id}
                    onMouseEnter={() =>
                      req.evidence_quote &&
                      setHighlightedQuote(req.evidence_quote)
                    }
                    onMouseLeave={() => setHighlightedQuote(null)}
                    onClick={() =>
                      req.evidence_quote &&
                      setHighlightedQuote((prev) =>
                        prev === req.evidence_quote ? null : req.evidence_quote!
                      )
                    }
                    className={`rounded-lg border border-slate-200 p-4 transition-colors ${
                      req.evidence_quote
                        ? "hover:border-amber-300 cursor-pointer"
                        : ""
                    }`}
                  >
                    <div className="flex flex-wrap items-start justify-between gap-2">
                      <div className="flex flex-wrap items-center gap-2">
                        <h4 className="text-sm font-semibold text-slate-900">
                          {req.title}
                        </h4>
                        <span className="rounded-md bg-slate-100 px-2 py-0.5 text-[11px] font-medium capitalize text-slate-600">
                          {req.category}
                        </span>
                      </div>
                      <ProvenanceBadge status={req.provenance} />
                    </div>

                    <p className="mt-1.5 text-sm text-slate-600 leading-relaxed">
                      {req.description}
                    </p>

                    {req.evidence_quote && (
                      <div className="mt-2.5 flex flex-wrap items-center gap-2">
                        <span className="inline-flex items-center gap-1.5 rounded-md border border-emerald-200 bg-emerald-50/70 px-2.5 py-1 text-xs text-emerald-900">
                          <Quote className="h-3 w-3 text-emerald-600 shrink-0" />
                          <span>&ldquo;{req.evidence_quote}&rdquo;</span>
                        </span>
                        <span className="rounded bg-slate-100 px-1.5 py-0.5 text-[10px] font-mono uppercase text-slate-600">
                          {req.evidence_match_type}
                        </span>
                      </div>
                    )}

                    {req.downgrade_reason && (
                      <div className="mt-2.5 flex items-start gap-1.5 rounded-md border border-violet-200 bg-violet-50 px-2.5 py-1.5 text-xs text-violet-900">
                        <ShieldAlert className="h-3.5 w-3.5 text-violet-600 shrink-0 mt-0.5" />
                        <span>
                          <strong>Backend guard:</strong> downgraded —{" "}
                          {req.downgrade_reason}
                        </span>
                      </div>
                    )}
                  </div>
                ))}
              </div>
            )}
          </section>

          {/* Section 2: Unclear Wording (Ambiguous Phrases) */}
          <section className="rounded-xl border border-slate-200 bg-white p-6 shadow-sm">
            <h3 className="text-base font-bold text-slate-900">
              2. Unclear Wording ({brief.ambiguous_phrases.length})
            </h3>
            <p className="text-xs text-slate-500 mt-0.5 mb-4">
              Subjective or vague phrases quoted verbatim that create scope
              risk.
            </p>

            {brief.ambiguous_phrases.length === 0 ? (
              <p className="text-sm text-slate-500">
                No ambiguous phrases flagged.
              </p>
            ) : (
              <div className="space-y-3">
                {brief.ambiguous_phrases.map((amb) => (
                  <div
                    key={amb.id}
                    onMouseEnter={() => setHighlightedQuote(amb.phrase)}
                    onMouseLeave={() => setHighlightedQuote(null)}
                    onClick={() =>
                      setHighlightedQuote((prev) =>
                        prev === amb.phrase ? null : amb.phrase
                      )
                    }
                    className="rounded-lg border border-slate-200 p-4 hover:border-amber-300 cursor-pointer transition-colors"
                  >
                    <div className="flex flex-wrap items-center justify-between gap-2">
                      <span className="inline-flex items-center gap-1.5 rounded-md border border-amber-200 bg-amber-50 px-2.5 py-1 text-xs font-semibold text-amber-950">
                        <Quote className="h-3 w-3 text-amber-600" />
                        &ldquo;{amb.phrase}&rdquo;
                      </span>
                      {amb.resolved ? (
                        <span className="inline-flex items-center gap-1 rounded-full border border-emerald-200 bg-emerald-50 px-2.5 py-0.5 text-xs font-medium text-emerald-800">
                          <CheckCircle2 className="h-3 w-3" />
                          Resolved
                        </span>
                      ) : (
                        <span className="inline-flex items-center gap-1 rounded-full border border-amber-200 bg-amber-50 px-2.5 py-0.5 text-xs font-medium text-amber-900">
                          <AlertTriangle className="h-3 w-3" />
                          Needs Clarification
                        </span>
                      )}
                    </div>
                    <p className="mt-2 text-sm text-slate-700">{amb.reason}</p>
                    <p className="mt-1 text-xs text-slate-500">
                      <span className="font-semibold text-slate-700">
                        Clarification needed:
                      </span>{" "}
                      {amb.clarification_needed}
                    </p>
                  </div>
                ))}
              </div>
            )}
          </section>

          {/* Section 3: Missing Decisions */}
          <section className="rounded-xl border border-slate-200 bg-white p-6 shadow-sm">
            <h3 className="text-base font-bold text-slate-900">
              3. Missing Decisions ({brief.missing_decisions.length})
            </h3>
            <p className="text-xs text-slate-500 mt-0.5 mb-4">
              Essential project decisions not specified in the client request.
            </p>

            {brief.missing_decisions.length === 0 ? (
              <p className="text-sm text-slate-500">
                No missing decisions identified.
              </p>
            ) : (
              <div className="space-y-3">
                {brief.missing_decisions.map((dec) => (
                  <div
                    key={dec.id}
                    className="rounded-lg border border-amber-200 bg-amber-50/40 p-4"
                  >
                    <div className="flex flex-wrap items-start justify-between gap-2">
                      <h4 className="text-sm font-semibold text-slate-900">
                        {dec.topic}
                      </h4>
                      <div className="flex flex-wrap items-center gap-1.5">
                        <PriorityBadge priority={dec.impact} />
                        <ProvenanceBadge status={dec.provenance} />
                      </div>
                    </div>
                    <p className="mt-1.5 text-sm text-slate-700">
                      {dec.details}
                    </p>
                    {dec.resolution_note && (
                      <p className="mt-2 text-xs text-blue-800 bg-blue-50 border border-blue-200 rounded px-2.5 py-1.5">
                        Resolution: {dec.resolution_note}
                      </p>
                    )}
                  </div>
                ))}
              </div>
            )}
          </section>

          {/* Section 4: Deliverables Checklist */}
          <section className="rounded-xl border border-slate-200 bg-white p-6 shadow-sm">
            <h3 className="text-base font-bold text-slate-900">
              4. Deliverables Checklist ({brief.deliverables.length})
            </h3>
            <p className="text-xs text-slate-500 mt-0.5 mb-4">
              Tangible outputs separated by client-requested vs AI-suggested
              scope.
            </p>

            {brief.deliverables.length === 0 ? (
              <p className="text-sm text-slate-500">
                No deliverables generated.
              </p>
            ) : (
              <div className="divide-y divide-slate-100">
                {brief.deliverables.map((deliv) => (
                  <div
                    key={deliv.id}
                    onMouseEnter={() =>
                      deliv.evidence_quote &&
                      setHighlightedQuote(deliv.evidence_quote)
                    }
                    onMouseLeave={() => setHighlightedQuote(null)}
                    onClick={() =>
                      deliv.evidence_quote &&
                      setHighlightedQuote((prev) =>
                        prev === deliv.evidence_quote
                          ? null
                          : deliv.evidence_quote!
                      )
                    }
                    className={`py-3.5 first:pt-0 last:pb-0 flex items-start justify-between gap-3 ${
                      deliv.evidence_quote ? "cursor-pointer" : ""
                    }`}
                  >
                    <div className="flex items-start gap-2.5">
                      <CheckSquare
                        className={`h-4 w-4 mt-0.5 shrink-0 ${
                          deliv.included ? "text-blue-600" : "text-slate-300"
                        }`}
                      />
                      <div>
                        <div className="text-sm font-semibold text-slate-900">
                          {deliv.title}
                        </div>
                        <p className="text-xs text-slate-600 mt-0.5">
                          {deliv.description}
                        </p>
                        {deliv.evidence_quote && (
                          <span className="mt-1.5 inline-flex items-center gap-1 rounded border border-emerald-200 bg-emerald-50/70 px-2 py-0.5 text-[11px] text-emerald-900">
                            <Quote className="h-2.5 w-2.5 text-emerald-600" />
                            &ldquo;{deliv.evidence_quote}&rdquo;
                          </span>
                        )}
                      </div>
                    </div>
                    <ProvenanceBadge
                      status={deliv.provenance}
                      className="shrink-0"
                    />
                  </div>
                ))}
              </div>
            )}
          </section>

          {/* Section 5: Prioritized Clarification Questions */}
          <section className="rounded-xl border border-slate-200 bg-white p-6 shadow-sm">
            <div className="flex items-center gap-2 mb-1">
              <MessageSquareText className="h-4 w-4 text-blue-600" />
              <h3 className="text-base font-bold text-slate-900">
                5. Prioritized Clarification Questions ({brief.questions.length})
              </h3>
            </div>
            <p className="text-xs text-slate-500 mb-4">
              Ranked by project impact so you can clarify the highest-risk
              assumptions first.
            </p>

            {brief.questions.length === 0 ? (
              <p className="text-sm text-slate-500">
                No clarification questions generated.
              </p>
            ) : (
              <div className="space-y-3">
                {brief.questions.map((q) => (
                  <div
                    key={q.id}
                    className="rounded-lg border border-slate-200 p-4"
                  >
                    <div className="flex flex-wrap items-center justify-between gap-2">
                      <div className="flex items-center gap-2">
                        <span className="inline-flex items-center justify-center rounded-md bg-slate-900 px-2 py-0.5 text-xs font-bold text-white">
                          #{q.priority_rank}
                        </span>
                        <span className="rounded-md bg-slate-100 px-2 py-0.5 text-xs font-medium text-slate-700">
                          {q.related_topic}
                        </span>
                      </div>
                      <div className="flex items-center gap-1.5">
                        <PriorityBadge priority={q.priority} />
                        {q.answered && (
                          <span className="inline-flex items-center gap-1 rounded-full border border-emerald-200 bg-emerald-50 px-2 py-0.5 text-[11px] font-medium text-emerald-800">
                            <HelpCircle className="h-3 w-3" />
                            Answered
                          </span>
                        )}
                      </div>
                    </div>
                    <p className="mt-2 text-sm font-semibold text-slate-900">
                      {q.question}
                    </p>
                    <p className="mt-1 text-xs text-slate-600">
                      <span className="font-medium text-slate-700">
                        Why it matters:
                      </span>{" "}
                      {q.why_it_matters}
                    </p>
                  </div>
                ))}
              </div>
            )}
          </section>
        </div>
      </div>
    </div>
  );
}

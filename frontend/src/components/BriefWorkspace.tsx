import { useCallback, useMemo, useState } from "react";
import {
  AlertTriangle,
  Check,
  CheckCircle2,
  Info,
  MessageSquarePlus,
  MessageSquareText,
  Pencil,
  Plus,
  Quote,
  RotateCcw,
  ShieldAlert,
  StickyNote,
  Trash2,
  X,
} from "lucide-react";
import type {
  AmbiguityType,
  BriefDocument,
  ClarificationQuestion,
  DeliverableItem,
  PriorityLevel,
  RequirementCategory,
  RequirementItem,
  RequirementStatus,
} from "../types/brief";
import { ClientAnswersPanel } from "./ClientAnswersPanel";
import { CopyActionsBar } from "./CopyActionsBar";
import { OriginalRequestPanel } from "./OriginalRequestPanel";
import { ProvenanceBadge, ProvenanceLegend } from "./ProvenanceBadge";

type RequirementFilter =
  | "all"
  | "confirmed_stated"
  | "ai_suggestion"
  | "to_be_confirmed";

const CATEGORIES: RequirementCategory[] = [
  "functional",
  "design",
  "content",
  "technical",
  "timeline",
  "budget",
  "constraint",
  "other",
];

const PRIORITIES: PriorityLevel[] = ["high", "medium", "low"];

interface BriefWorkspaceProps {
  brief: BriefDocument;
  validationWarnings: string[];
  onUpdateBrief: (updated: BriefDocument) => void;
}

function resolveRequirementStatus(req: RequirementItem): RequirementStatus {
  if (req.status) {
    return req.status;
  }
  if (req.provenance === "to_be_confirmed") {
    return "missing";
  }
  if (
    req.provenance === "ai_suggestion" ||
    req.provenance === "freelancer_proposed"
  ) {
    return "unclear";
  }
  return "confirmed";
}

function RequirementStatusChip({ status }: { status: RequirementStatus }) {
  const styles: Record<RequirementStatus, string> = {
    confirmed: "bg-emerald-50/80 text-emerald-800 border-emerald-200",
    unclear: "bg-slate-100 text-slate-700 border-slate-200",
    missing: "bg-amber-50 text-amber-900 border-amber-200",
  };
  const labels: Record<RequirementStatus, string> = {
    confirmed: "Confirmed",
    unclear: "Unclear",
    missing: "Missing",
  };
  return (
    <span
      className={`inline-flex items-center rounded-full border px-2 py-0.5 text-[11px] font-medium ${styles[status]}`}
    >
      {labels[status]}
    </span>
  );
}

function AmbiguityTypeBadge({ type }: { type?: AmbiguityType }) {
  const resolved = type ?? "vague_expression";
  const isReq = resolved === "ambiguous_requirement";
  return (
    <span
      className={`inline-flex items-center rounded-full border px-2 py-0.5 text-[11px] font-medium ${
        isReq
          ? "border-indigo-200 bg-indigo-50 text-indigo-800"
          : "border-slate-200 bg-slate-100 text-slate-700"
      }`}
    >
      {isReq ? "Ambiguous Requirement" : "Vague Expression"}
    </span>
  );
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

function jumpToSection(id: string) {
  document.getElementById(id)?.scrollIntoView({ behavior: "smooth", block: "start" });
}

export function BriefWorkspace({
  brief,
  validationWarnings,
  onUpdateBrief,
}: BriefWorkspaceProps) {
  const [highlightedQuote, setHighlightedQuote] = useState<string | null>(null);
  const [reqFilter, setReqFilter] = useState<RequirementFilter>("all");
  const [preselectedQuestionId, setPreselectedQuestionId] = useState<
    string | null
  >(null);

  // Header editing
  const [editingHeader, setEditingHeader] = useState(false);
  const [headerTitle, setHeaderTitle] = useState(brief.project_title);
  const [headerSummary, setHeaderSummary] = useState(brief.project_summary);

  // Requirement inline editing & adding
  const [editingReqId, setEditingReqId] = useState<string | null>(null);
  const [reqDraftTitle, setReqDraftTitle] = useState("");
  const [reqDraftDesc, setReqDraftDesc] = useState("");
  const [reqDraftCat, setReqDraftCat] =
    useState<RequirementCategory>("functional");
  const [reqAdoptProposed, setReqAdoptProposed] = useState(false);

  const [addingReq, setAddingReq] = useState(false);
  const [newReqTitle, setNewReqTitle] = useState("");
  const [newReqDesc, setNewReqDesc] = useState("");
  const [newReqCat, setNewReqCat] =
    useState<RequirementCategory>("functional");

  // Missing decision resolution
  const [resolvingDecId, setResolvingDecId] = useState<string | null>(null);
  const [decResolutionNote, setDecResolutionNote] = useState("");

  // Deliverable inline editing & adding
  const [editingDelId, setEditingDelId] = useState<string | null>(null);
  const [delDraftTitle, setDelDraftTitle] = useState("");
  const [delDraftDesc, setDelDraftDesc] = useState("");
  const [delAdoptProposed, setDelAdoptProposed] = useState(false);

  const [addingDel, setAddingDel] = useState(false);
  const [newDelTitle, setNewDelTitle] = useState("");
  const [newDelDesc, setNewDelDesc] = useState("");

  // Question inline editing & adding
  const [editingQId, setEditingQId] = useState<string | null>(null);
  const [qDraftText, setQDraftText] = useState("");
  const [qDraftWhy, setQDraftWhy] = useState("");
  const [qDraftPriority, setQDraftPriority] = useState<PriorityLevel>("medium");
  const [qDraftTopic, setQDraftTopic] = useState("");

  const [addingQ, setAddingQ] = useState(false);
  const [newQText, setNewQText] = useState("");
  const [newQWhy, setNewQWhy] = useState("");
  const [newQPriority, setNewQPriority] = useState<PriorityLevel>("medium");
  const [newQTopic, setNewQTopic] = useState("Scope");

  const clearPreselectedQuestion = useCallback(
    () => setPreselectedQuestionId(null),
    []
  );

  const commitBrief = (partial: Partial<BriefDocument>) => {
    onUpdateBrief({
      ...brief,
      ...partial,
      updated_at: new Date().toISOString(),
    });
  };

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

  // Header handlers
  const startEditHeader = () => {
    setHeaderTitle(brief.project_title);
    setHeaderSummary(brief.project_summary);
    setEditingHeader(true);
  };

  const saveHeader = () => {
    if (!headerTitle.trim()) return;
    commitBrief({
      project_title: headerTitle.trim(),
      project_summary: headerSummary.trim(),
    });
    setEditingHeader(false);
  };

  // Requirement handlers
  const startEditReq = (req: RequirementItem) => {
    setEditingReqId(req.id);
    setReqDraftTitle(req.title);
    setReqDraftDesc(req.description);
    setReqDraftCat(req.category);
    setReqAdoptProposed(false);
  };

  const saveEditReq = (req: RequirementItem) => {
    if (!reqDraftTitle.trim()) return;
    const nextProvenance = reqAdoptProposed
      ? "freelancer_proposed"
      : req.provenance;
    const updatedReqs = brief.requirements.map((item) =>
      item.id === req.id
        ? {
            ...item,
            title: reqDraftTitle.trim(),
            description: reqDraftDesc.trim(),
            category: reqDraftCat,
            provenance: nextProvenance,
            status:
              nextProvenance === "freelancer_proposed"
                ? ("unclear" as const)
                : resolveRequirementStatus(item),
            evidence_quote:
              nextProvenance === "freelancer_proposed"
                ? null
                : item.evidence_quote,
            evidence_match_type:
              nextProvenance === "freelancer_proposed"
                ? ("none" as const)
                : item.evidence_match_type,
            is_manually_edited: true,
          }
        : item
    );
    commitBrief({ requirements: updatedReqs });
    setEditingReqId(null);
  };

  const deleteReq = (reqId: string) => {
    commitBrief({
      requirements: brief.requirements.filter((r) => r.id !== reqId),
    });
  };

  const addRequirement = (e: React.FormEvent) => {
    e.preventDefault();
    if (!newReqTitle.trim()) return;
    const newItem: RequirementItem = {
      id: `req-fp-${Date.now()}`,
      title: newReqTitle.trim(),
      description: newReqDesc.trim(),
      category: newReqCat,
      provenance: "freelancer_proposed",
      status: "unclear",
      evidence_quote: null,
      evidence_match_type: "none",
      is_manually_edited: true,
    };
    commitBrief({ requirements: [...brief.requirements, newItem] });
    setNewReqTitle("");
    setNewReqDesc("");
    setNewReqCat("functional");
    setAddingReq(false);
  };

  // Missing Decision handlers
  const saveDecisionResolution = (decId: string) => {
    if (!decResolutionNote.trim()) return;
    commitBrief({
      missing_decisions: brief.missing_decisions.map((d) =>
        d.id === decId
          ? {
              ...d,
              provenance: "freelancer_proposed",
              resolution_note: decResolutionNote.trim(),
            }
          : d
      ),
    });
    setResolvingDecId(null);
    setDecResolutionNote("");
  };

  const revertDecision = (decId: string) => {
    commitBrief({
      missing_decisions: brief.missing_decisions.map((d) =>
        d.id === decId
          ? { ...d, provenance: "to_be_confirmed", resolution_note: null }
          : d
      ),
    });
  };

  // Deliverable handlers
  const toggleDeliverable = (delId: string) => {
    commitBrief({
      deliverables: brief.deliverables.map((d) =>
        d.id === delId ? { ...d, included: !d.included } : d
      ),
    });
  };

  const startEditDel = (deliv: DeliverableItem) => {
    setEditingDelId(deliv.id);
    setDelDraftTitle(deliv.title);
    setDelDraftDesc(deliv.description);
    setDelAdoptProposed(false);
  };

  const saveEditDel = (deliv: DeliverableItem) => {
    if (!delDraftTitle.trim()) return;
    const nextProvenance = delAdoptProposed
      ? "freelancer_proposed"
      : deliv.provenance;
    commitBrief({
      deliverables: brief.deliverables.map((d) =>
        d.id === deliv.id
          ? {
              ...d,
              title: delDraftTitle.trim(),
              description: delDraftDesc.trim(),
              provenance: nextProvenance,
              evidence_quote:
                nextProvenance === "freelancer_proposed"
                  ? null
                  : d.evidence_quote,
              is_manually_edited: true,
            }
          : d
      ),
    });
    setEditingDelId(null);
  };

  const deleteDel = (delId: string) => {
    commitBrief({
      deliverables: brief.deliverables.filter((d) => d.id !== delId),
    });
  };

  const addDeliverable = (e: React.FormEvent) => {
    e.preventDefault();
    if (!newDelTitle.trim()) return;
    const newDeliv: DeliverableItem = {
      id: `del-fp-${Date.now()}`,
      title: newDelTitle.trim(),
      description: newDelDesc.trim(),
      provenance: "freelancer_proposed",
      evidence_quote: null,
      included: true,
      is_manually_edited: true,
    };
    commitBrief({ deliverables: [...brief.deliverables, newDeliv] });
    setNewDelTitle("");
    setNewDelDesc("");
    setAddingDel(false);
  };

  // Question handlers
  const startEditQ = (q: ClarificationQuestion) => {
    setEditingQId(q.id);
    setQDraftText(q.question);
    setQDraftWhy(q.why_it_matters);
    setQDraftPriority(q.priority);
    setQDraftTopic(q.related_topic);
  };

  const saveEditQ = (qId: string) => {
    if (!qDraftText.trim()) return;
    commitBrief({
      questions: brief.questions.map((q) =>
        q.id === qId
          ? {
              ...q,
              question: qDraftText.trim(),
              why_it_matters: qDraftWhy.trim(),
              priority: qDraftPriority,
              related_topic: qDraftTopic.trim() || "General",
            }
          : q
      ),
    });
    setEditingQId(null);
  };

  const deleteQ = (qId: string) => {
    const remaining = brief.questions
      .filter((q) => q.id !== qId)
      .map((q, idx) => ({ ...q, priority_rank: idx + 1 }));
    commitBrief({ questions: remaining });
  };

  const addQuestion = (e: React.FormEvent) => {
    e.preventDefault();
    if (!newQText.trim()) return;
    const newQ: ClarificationQuestion = {
      id: `q-custom-${Date.now()}`,
      question: newQText.trim(),
      why_it_matters: newQWhy.trim() || "Clarifies project scope.",
      priority: newQPriority,
      priority_rank: brief.questions.length + 1,
      related_topic: newQTopic.trim() || "Scope",
      answered: false,
    };
    commitBrief({ questions: [...brief.questions, newQ] });
    setNewQText("");
    setNewQWhy("");
    setNewQPriority("medium");
    setNewQTopic("Scope");
    setAddingQ(false);
  };

  const handleLogAnswerForQuestion = (questionId: string) => {
    setPreselectedQuestionId(questionId);
    jumpToSection("section-client-answers");
  };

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
          {/* One-Click Copy Suite */}
          <CopyActionsBar brief={brief} />

          {/* Quick-Jump Section Navigation */}
          <nav
            aria-label="Brief sections"
            className="flex flex-wrap gap-1.5 rounded-xl border border-slate-200 bg-white p-2.5 shadow-sm"
          >
            {[
              {
                id: "section-requirements",
                label: `Requirements (${brief.requirements.length})`,
              },
              {
                id: "section-ambiguous",
                label: `Unclear Wording (${brief.ambiguous_phrases.length})`,
              },
              {
                id: "section-decisions",
                label: `Missing Decisions (${brief.missing_decisions.length})`,
              },
              {
                id: "section-deliverables",
                label: `Deliverables (${brief.deliverables.length})`,
              },
              {
                id: "section-questions",
                label: `Questions (${brief.questions.length})`,
              },
              {
                id: "section-client-answers",
                label: `Client Answers (${brief.client_answers.length})`,
              },
            ].map((item) => (
              <button
                key={item.id}
                type="button"
                onClick={() => jumpToSection(item.id)}
                className="rounded-lg px-2.5 py-1 text-xs font-medium text-slate-700 hover:bg-slate-100 hover:text-slate-900 transition-colors"
              >
                {item.label}
              </button>
            ))}
          </nav>

          {/* Brief Header Card */}
          <section className="rounded-xl border border-slate-200 bg-white p-6 shadow-sm">
            {editingHeader ? (
              <div className="space-y-3">
                <input
                  type="text"
                  value={headerTitle}
                  onChange={(e) => setHeaderTitle(e.target.value)}
                  className="w-full rounded-md border border-slate-300 px-3 py-1.5 text-lg font-bold text-slate-900 focus:border-blue-600 focus:outline-none"
                />
                <textarea
                  rows={3}
                  value={headerSummary}
                  onChange={(e) => setHeaderSummary(e.target.value)}
                  className="w-full rounded-md border border-slate-300 px-3 py-2 text-sm text-slate-700 focus:border-blue-600 focus:outline-none"
                />
                <div className="flex justify-end gap-2">
                  <button
                    type="button"
                    onClick={() => setEditingHeader(false)}
                    className="rounded-md border border-slate-200 px-3 py-1.5 text-xs font-medium text-slate-600 hover:bg-slate-50"
                  >
                    Cancel
                  </button>
                  <button
                    type="button"
                    onClick={saveHeader}
                    className="inline-flex items-center gap-1 rounded-md bg-blue-600 px-3 py-1.5 text-xs font-semibold text-white hover:bg-blue-700"
                  >
                    <Check className="h-3.5 w-3.5" />
                    Save Header
                  </button>
                </div>
              </div>
            ) : (
              <div className="flex flex-wrap items-start justify-between gap-3">
                <div className="flex-1 min-w-0">
                  <div className="flex items-center gap-2">
                    <h2 className="text-xl font-bold tracking-tight text-slate-900">
                      {brief.project_title}
                    </h2>
                    <button
                      type="button"
                      onClick={startEditHeader}
                      title="Edit title & summary"
                      className="rounded p-1 text-slate-400 hover:bg-slate-100 hover:text-slate-700 transition-colors"
                    >
                      <Pencil className="h-3.5 w-3.5" />
                    </button>
                  </div>
                  <p className="mt-2 text-sm text-slate-700 leading-relaxed">
                    {brief.project_summary}
                  </p>
                </div>
                <div className="text-xs text-slate-500 text-right shrink-0">
                  <div>Created {formatTimestamp(brief.created_at)}</div>
                  <div>Updated {formatTimestamp(brief.updated_at)}</div>
                </div>
              </div>
            )}

            <div className="mt-4 flex items-center gap-2 rounded-lg border border-blue-200 bg-blue-50 px-3.5 py-2.5 text-xs text-blue-900">
              <Info className="h-4 w-4 text-blue-600 shrink-0" />
              <span>
                Draft generated immediately — unresolved fields stay explicitly
                labeled &apos;To be confirmed&apos;.
              </span>
            </div>
          </section>

          {/* Section 1: Requirements & Scope */}
          <section
            id="section-requirements"
            className="rounded-xl border border-slate-200 bg-white p-6 shadow-sm"
          >
            <div className="flex flex-wrap items-center justify-between gap-3 mb-4">
              <div>
                <h3 className="text-base font-bold text-slate-900">
                  1. Requirements &amp; Scope ({brief.requirements.length})
                </h3>
                <p className="text-xs text-slate-500">
                  Client-stated items are verified against the original request.
                  You can edit or propose new scope items.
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
              <p className="text-sm text-slate-500 py-3">
                No requirements match this filter.
              </p>
            ) : (
              <div className="space-y-3">
                {filteredRequirements.map((req) =>
                  editingReqId === req.id ? (
                    <div
                      key={req.id}
                      className="rounded-lg border border-blue-200 bg-blue-50/30 p-4 space-y-3"
                    >
                      <div className="grid grid-cols-1 sm:grid-cols-3 gap-2.5">
                        <input
                          type="text"
                          value={reqDraftTitle}
                          onChange={(e) => setReqDraftTitle(e.target.value)}
                          placeholder="Requirement title"
                          className="sm:col-span-2 rounded-md border border-slate-300 bg-white px-2.5 py-1.5 text-sm font-medium text-slate-900 focus:border-blue-600 focus:outline-none"
                        />
                        <select
                          value={reqDraftCat}
                          onChange={(e) =>
                            setReqDraftCat(
                              e.target.value as RequirementCategory
                            )
                          }
                          className="rounded-md border border-slate-300 bg-white px-2.5 py-1.5 text-xs capitalize text-slate-900 focus:border-blue-600 focus:outline-none"
                        >
                          {CATEGORIES.map((c) => (
                            <option key={c} value={c}>
                              {c}
                            </option>
                          ))}
                        </select>
                      </div>
                      <textarea
                        rows={2}
                        value={reqDraftDesc}
                        onChange={(e) => setReqDraftDesc(e.target.value)}
                        placeholder="Requirement description"
                        className="w-full rounded-md border border-slate-300 bg-white px-2.5 py-1.5 text-sm text-slate-800 focus:border-blue-600 focus:outline-none"
                      />
                      {req.provenance !== "freelancer_proposed" && (
                        <label className="flex items-center gap-2 text-xs text-slate-700 cursor-pointer">
                          <input
                            type="checkbox"
                            checked={reqAdoptProposed}
                            onChange={(e) =>
                              setReqAdoptProposed(e.target.checked)
                            }
                            className="h-3.5 w-3.5 rounded border-slate-300 text-indigo-600"
                          />
                          <span>
                            Adopt as <strong>Freelancer Proposed</strong>
                          </span>
                        </label>
                      )}
                      <div className="flex justify-end gap-2">
                        <button
                          type="button"
                          onClick={() => setEditingReqId(null)}
                          className="rounded-md border border-slate-200 bg-white px-2.5 py-1 text-xs font-medium text-slate-600 hover:bg-slate-50"
                        >
                          Cancel
                        </button>
                        <button
                          type="button"
                          onClick={() => saveEditReq(req)}
                          className="inline-flex items-center gap-1 rounded-md bg-blue-600 px-3 py-1 text-xs font-semibold text-white hover:bg-blue-700"
                        >
                          <Check className="h-3 w-3" />
                          Save
                        </button>
                      </div>
                    </div>
                  ) : (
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
                          prev === req.evidence_quote
                            ? null
                            : req.evidence_quote!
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
                          {req.is_manually_edited && (
                            <span className="rounded-md border border-slate-200 bg-slate-50 px-1.5 py-0.5 text-[10px] font-semibold text-slate-600">
                              Edited
                            </span>
                          )}
                        </div>
                        <div className="flex flex-wrap items-center gap-1.5">
                          <RequirementStatusChip
                            status={resolveRequirementStatus(req)}
                          />
                          <ProvenanceBadge status={req.provenance} />
                          <button
                            type="button"
                            onClick={(e) => {
                              e.stopPropagation();
                              startEditReq(req);
                            }}
                            title="Edit requirement"
                            className="rounded p-1 text-slate-400 hover:bg-slate-100 hover:text-slate-700"
                          >
                            <Pencil className="h-3.5 w-3.5" />
                          </button>
                          <button
                            type="button"
                            onClick={(e) => {
                              e.stopPropagation();
                              deleteReq(req.id);
                            }}
                            title="Delete requirement"
                            className="rounded p-1 text-slate-400 hover:bg-rose-50 hover:text-rose-600"
                          >
                            <Trash2 className="h-3.5 w-3.5" />
                          </button>
                        </div>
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

                      {req.attestation_note && (
                        <p className="mt-1.5 text-[11px] font-medium text-blue-700">
                          {req.attestation_note}
                        </p>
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
                  )
                )}
              </div>
            )}

            <div className="mt-4 pt-3 border-t border-slate-100">
              {addingReq ? (
                <form
                  onSubmit={(e) => addRequirement(e)}
                  className="rounded-lg border border-indigo-200 bg-indigo-50/30 p-4 space-y-3"
                >
                  <div className="text-xs font-semibold text-indigo-900">
                    New Requirement (Freelancer Proposed)
                  </div>
                  <div className="grid grid-cols-1 sm:grid-cols-3 gap-2.5">
                    <input
                      type="text"
                      required
                      value={newReqTitle}
                      onChange={(e) => setNewReqTitle(e.target.value)}
                      placeholder="Requirement title"
                      className="sm:col-span-2 rounded-md border border-slate-300 bg-white px-2.5 py-1.5 text-sm focus:border-blue-600 focus:outline-none"
                    />
                    <select
                      value={newReqCat}
                      onChange={(e) =>
                        setNewReqCat(e.target.value as RequirementCategory)
                      }
                      className="rounded-md border border-slate-300 bg-white px-2.5 py-1.5 text-xs capitalize focus:border-blue-600 focus:outline-none"
                    >
                      {CATEGORIES.map((c) => (
                        <option key={c} value={c}>
                          {c}
                        </option>
                      ))}
                    </select>
                  </div>
                  <textarea
                    rows={2}
                    value={newReqDesc}
                    onChange={(e) => setNewReqDesc(e.target.value)}
                    placeholder="Describe the proposed requirement..."
                    className="w-full rounded-md border border-slate-300 bg-white px-2.5 py-1.5 text-sm focus:border-blue-600 focus:outline-none"
                  />
                  <div className="flex justify-end gap-2">
                    <button
                      type="button"
                      onClick={() => setAddingReq(false)}
                      className="rounded-md border border-slate-200 bg-white px-3 py-1.5 text-xs font-medium text-slate-600"
                    >
                      Cancel
                    </button>
                    <button
                      type="submit"
                      className="rounded-md bg-indigo-600 px-3 py-1.5 text-xs font-semibold text-white hover:bg-indigo-700"
                    >
                      Add Requirement
                    </button>
                  </div>
                </form>
              ) : (
                <button
                  type="button"
                  onClick={() => setAddingReq(true)}
                  className="inline-flex items-center gap-1.5 rounded-lg border border-dashed border-slate-300 px-3 py-1.5 text-xs font-semibold text-slate-700 hover:border-indigo-400 hover:text-indigo-700 transition-colors"
                >
                  <Plus className="h-3.5 w-3.5" />
                  Add Requirement (Freelancer Proposed)
                </button>
              )}
            </div>
          </section>

          {/* Section 2: Unclear Wording (Ambiguous Phrases) */}
          <section
            id="section-ambiguous"
            className="rounded-xl border border-slate-200 bg-white p-6 shadow-sm"
          >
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
                      <div className="flex flex-wrap items-center gap-2">
                        <span className="inline-flex items-center gap-1.5 rounded-md border border-amber-200 bg-amber-50 px-2.5 py-1 text-xs font-semibold text-amber-950">
                          <Quote className="h-3 w-3 text-amber-600" />
                          &ldquo;{amb.phrase}&rdquo;
                        </span>
                        <AmbiguityTypeBadge type={amb.ambiguity_type} />
                      </div>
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
          <section
            id="section-decisions"
            className="rounded-xl border border-slate-200 bg-white p-6 shadow-sm"
          >
            <h3 className="text-base font-bold text-slate-900">
              3. Missing Decisions ({brief.missing_decisions.length})
            </h3>
            <p className="text-xs text-slate-500 mt-0.5 mb-4">
              Essential decisions not specified in the client request. Propose a
              resolution below, or log a client reply in Client Answers for
              Client Confirmed status.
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
                    className={`rounded-lg border p-4 ${
                      dec.provenance === "to_be_confirmed"
                        ? "border-amber-200 bg-amber-50/40"
                        : "border-slate-200 bg-slate-50/40"
                    }`}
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
                      <p className="mt-2 text-xs text-indigo-900 bg-indigo-50 border border-indigo-200 rounded px-2.5 py-1.5">
                        <strong>Resolution:</strong> {dec.resolution_note}
                      </p>
                    )}

                    {resolvingDecId === dec.id ? (
                      <div className="mt-3 space-y-2">
                        <input
                          type="text"
                          value={decResolutionNote}
                          onChange={(e) => setDecResolutionNote(e.target.value)}
                          placeholder="Propose a default or recommended decision..."
                          className="w-full rounded-md border border-slate-300 bg-white px-2.5 py-1.5 text-xs focus:border-blue-600 focus:outline-none"
                        />
                        <div className="flex justify-end gap-2">
                          <button
                            type="button"
                            onClick={() => setResolvingDecId(null)}
                            className="rounded border border-slate-200 bg-white px-2.5 py-1 text-xs text-slate-600"
                          >
                            Cancel
                          </button>
                          <button
                            type="button"
                            onClick={() => saveDecisionResolution(dec.id)}
                            className="rounded bg-indigo-600 px-2.5 py-1 text-xs font-semibold text-white hover:bg-indigo-700"
                          >
                            Save as Freelancer Proposed
                          </button>
                        </div>
                      </div>
                    ) : (
                      <div className="mt-2.5 flex gap-2">
                        {dec.provenance === "to_be_confirmed" ? (
                          <button
                            type="button"
                            onClick={() => {
                              setResolvingDecId(dec.id);
                              setDecResolutionNote(dec.resolution_note ?? "");
                            }}
                            className="text-xs font-semibold text-indigo-700 hover:text-indigo-900"
                          >
                            Propose Resolution
                          </button>
                        ) : (
                          dec.provenance === "freelancer_proposed" && (
                            <button
                              type="button"
                              onClick={() => revertDecision(dec.id)}
                              className="inline-flex items-center gap-1 text-xs font-medium text-slate-600 hover:text-slate-900"
                            >
                              <RotateCcw className="h-3 w-3" />
                              Revert to To be confirmed
                            </button>
                          )
                        )}
                      </div>
                    )}
                  </div>
                ))}
              </div>
            )}
          </section>

          {/* Section 4: Deliverables Checklist */}
          <section
            id="section-deliverables"
            className="rounded-xl border border-slate-200 bg-white p-6 shadow-sm"
          >
            <h3 className="text-base font-bold text-slate-900">
              4. Deliverables Checklist ({brief.deliverables.length})
            </h3>
            <p className="text-xs text-slate-500 mt-0.5 mb-4">
              Uncheck items to exclude them from your copied deliverables
              checklist.
            </p>

            {brief.deliverables.length === 0 ? (
              <p className="text-sm text-slate-500">
                No deliverables generated.
              </p>
            ) : (
              <div className="space-y-5">
                {(
                  [
                    {
                      title: "Client-Stated & Confirmed Deliverables",
                      emptyText: "No client-stated or confirmed deliverables yet.",
                      items: brief.deliverables.filter(
                        (d) =>
                          d.provenance === "client_stated" ||
                          d.provenance === "client_confirmed"
                      ),
                    },
                    {
                      title: "Freelancer-Proposed Deliverables",
                      emptyText: "No freelancer-proposed deliverables added.",
                      items: brief.deliverables.filter(
                        (d) => d.provenance === "freelancer_proposed"
                      ),
                    },
                    {
                      title: "AI-Suggested Deliverables",
                      emptyText: "No AI-suggested deliverables.",
                      items: brief.deliverables.filter(
                        (d) =>
                          d.provenance === "ai_suggestion" ||
                          d.provenance === "to_be_confirmed"
                      ),
                    },
                  ] as const
                ).map((group) => (
                  <div key={group.title}>
                    <h4 className="text-xs font-semibold uppercase tracking-wider text-slate-500 mb-2">
                      {group.title} ({group.items.length})
                    </h4>
                    {group.items.length === 0 ? (
                      <p className="text-xs text-slate-400 italic">
                        {group.emptyText}
                      </p>
                    ) : (
                      <div className="divide-y divide-slate-100 rounded-lg border border-slate-100 px-3">
                        {group.items.map((deliv) =>
                          editingDelId === deliv.id ? (
                            <div key={deliv.id} className="py-3 space-y-2.5">
                              <input
                                type="text"
                                value={delDraftTitle}
                                onChange={(e) => setDelDraftTitle(e.target.value)}
                                className="w-full rounded-md border border-slate-300 px-2.5 py-1.5 text-sm font-medium focus:border-blue-600 focus:outline-none"
                              />
                              <textarea
                                rows={2}
                                value={delDraftDesc}
                                onChange={(e) => setDelDraftDesc(e.target.value)}
                                className="w-full rounded-md border border-slate-300 px-2.5 py-1.5 text-xs focus:border-blue-600 focus:outline-none"
                              />
                              {deliv.provenance !== "freelancer_proposed" && (
                                <label className="flex items-center gap-2 text-xs text-slate-700 cursor-pointer">
                                  <input
                                    type="checkbox"
                                    checked={delAdoptProposed}
                                    onChange={(e) =>
                                      setDelAdoptProposed(e.target.checked)
                                    }
                                    className="h-3.5 w-3.5 rounded border-slate-300 text-indigo-600"
                                  />
                                  <span>
                                    Adopt as{" "}
                                    <strong>Freelancer Proposed</strong>
                                  </span>
                                </label>
                              )}
                              <div className="flex justify-end gap-2">
                                <button
                                  type="button"
                                  onClick={() => setEditingDelId(null)}
                                  className="rounded border border-slate-200 px-2.5 py-1 text-xs text-slate-600"
                                >
                                  Cancel
                                </button>
                                <button
                                  type="button"
                                  onClick={() => saveEditDel(deliv)}
                                  className="rounded bg-blue-600 px-2.5 py-1 text-xs font-semibold text-white hover:bg-blue-700"
                                >
                                  Save
                                </button>
                              </div>
                            </div>
                          ) : (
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
                              className={`py-3 flex items-start justify-between gap-3 ${
                                deliv.evidence_quote ? "cursor-pointer" : ""
                              }`}
                            >
                              <div className="flex items-start gap-2.5">
                                <input
                                  type="checkbox"
                                  checked={deliv.included}
                                  onClick={(e) => e.stopPropagation()}
                                  onChange={() => toggleDeliverable(deliv.id)}
                                  className="mt-1 h-4 w-4 rounded border-slate-300 text-blue-600 focus:ring-blue-600 cursor-pointer"
                                />
                                <div
                                  className={deliv.included ? "" : "opacity-50"}
                                >
                                  <div className="flex flex-wrap items-center gap-2">
                                    <span
                                      className={`text-sm font-semibold text-slate-900 ${
                                        deliv.included ? "" : "line-through"
                                      }`}
                                    >
                                      {deliv.title}
                                    </span>
                                    {deliv.is_manually_edited && (
                                      <span className="rounded border border-slate-200 bg-slate-50 px-1.5 py-0.5 text-[10px] font-semibold text-slate-600">
                                        Edited
                                      </span>
                                    )}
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
                              <div className="flex items-center gap-1.5 shrink-0">
                                <ProvenanceBadge status={deliv.provenance} />
                                <button
                                  type="button"
                                  onClick={(e) => {
                                    e.stopPropagation();
                                    startEditDel(deliv);
                                  }}
                                  title="Edit deliverable"
                                  className="rounded p-1 text-slate-400 hover:bg-slate-100 hover:text-slate-700"
                                >
                                  <Pencil className="h-3.5 w-3.5" />
                                </button>
                                <button
                                  type="button"
                                  onClick={(e) => {
                                    e.stopPropagation();
                                    deleteDel(deliv.id);
                                  }}
                                  title="Delete deliverable"
                                  className="rounded p-1 text-slate-400 hover:bg-rose-50 hover:text-rose-600"
                                >
                                  <Trash2 className="h-3.5 w-3.5" />
                                </button>
                              </div>
                            </div>
                          )
                        )}
                      </div>
                    )}
                  </div>
                ))}
              </div>
            )}

            <div className="mt-4 pt-3 border-t border-slate-100">
              {addingDel ? (
                <form
                  onSubmit={(e) => addDeliverable(e)}
                  className="rounded-lg border border-indigo-200 bg-indigo-50/30 p-4 space-y-2.5"
                >
                  <div className="text-xs font-semibold text-indigo-900">
                    New Deliverable (Freelancer Proposed)
                  </div>
                  <input
                    type="text"
                    required
                    value={newDelTitle}
                    onChange={(e) => setNewDelTitle(e.target.value)}
                    placeholder="Deliverable title"
                    className="w-full rounded-md border border-slate-300 bg-white px-2.5 py-1.5 text-sm focus:border-blue-600 focus:outline-none"
                  />
                  <textarea
                    rows={2}
                    value={newDelDesc}
                    onChange={(e) => setNewDelDesc(e.target.value)}
                    placeholder="Deliverable description..."
                    className="w-full rounded-md border border-slate-300 bg-white px-2.5 py-1.5 text-xs focus:border-blue-600 focus:outline-none"
                  />
                  <div className="flex justify-end gap-2">
                    <button
                      type="button"
                      onClick={() => setAddingDel(false)}
                      className="rounded-md border border-slate-200 bg-white px-3 py-1.5 text-xs text-slate-600"
                    >
                      Cancel
                    </button>
                    <button
                      type="submit"
                      className="rounded-md bg-indigo-600 px-3 py-1.5 text-xs font-semibold text-white hover:bg-indigo-700"
                    >
                      Add Deliverable
                    </button>
                  </div>
                </form>
              ) : (
                <button
                  type="button"
                  onClick={() => setAddingDel(true)}
                  className="inline-flex items-center gap-1.5 rounded-lg border border-dashed border-slate-300 px-3 py-1.5 text-xs font-semibold text-slate-700 hover:border-indigo-400 hover:text-indigo-700 transition-colors"
                >
                  <Plus className="h-3.5 w-3.5" />
                  Add Deliverable (Freelancer Proposed)
                </button>
              )}
            </div>
          </section>

          {/* Section 5: Prioritized Clarification Questions */}
          <section
            id="section-questions"
            className="rounded-xl border border-slate-200 bg-white p-6 shadow-sm"
          >
            <div className="flex items-center gap-2 mb-1">
              <MessageSquareText className="h-4 w-4 text-blue-600" />
              <h3 className="text-base font-bold text-slate-900">
                5. Prioritized Clarification Questions ({brief.questions.length})
              </h3>
            </div>
            <p className="text-xs text-slate-500 mb-4">
              Ranked by project impact. Log a client reply on any question to
              update the brief.
            </p>

            {brief.questions.length === 0 ? (
              <p className="text-sm text-slate-500">
                No clarification questions generated.
              </p>
            ) : (
              <div className="space-y-3">
                {brief.questions.map((q) =>
                  editingQId === q.id ? (
                    <div
                      key={q.id}
                      className="rounded-lg border border-blue-200 bg-blue-50/30 p-4 space-y-2.5"
                    >
                      <div className="grid grid-cols-1 sm:grid-cols-2 gap-2.5">
                        <input
                          type="text"
                          value={qDraftTopic}
                          onChange={(e) => setQDraftTopic(e.target.value)}
                          placeholder="Related topic"
                          className="rounded-md border border-slate-300 bg-white px-2.5 py-1.5 text-xs focus:border-blue-600 focus:outline-none"
                        />
                        <select
                          value={qDraftPriority}
                          onChange={(e) =>
                            setQDraftPriority(e.target.value as PriorityLevel)
                          }
                          className="rounded-md border border-slate-300 bg-white px-2.5 py-1.5 text-xs capitalize focus:border-blue-600 focus:outline-none"
                        >
                          {PRIORITIES.map((p) => (
                            <option key={p} value={p}>
                              {p}
                            </option>
                          ))}
                        </select>
                      </div>
                      <input
                        type="text"
                        value={qDraftText}
                        onChange={(e) => setQDraftText(e.target.value)}
                        placeholder="Question text"
                        className="w-full rounded-md border border-slate-300 bg-white px-2.5 py-1.5 text-sm focus:border-blue-600 focus:outline-none"
                      />
                      <input
                        type="text"
                        value={qDraftWhy}
                        onChange={(e) => setQDraftWhy(e.target.value)}
                        placeholder="Why it matters"
                        className="w-full rounded-md border border-slate-300 bg-white px-2.5 py-1.5 text-xs focus:border-blue-600 focus:outline-none"
                      />
                      <div className="flex justify-end gap-2">
                        <button
                          type="button"
                          onClick={() => setEditingQId(null)}
                          className="rounded border border-slate-200 bg-white px-2.5 py-1 text-xs text-slate-600"
                        >
                          Cancel
                        </button>
                        <button
                          type="button"
                          onClick={() => saveEditQ(q.id)}
                          className="rounded bg-blue-600 px-2.5 py-1 text-xs font-semibold text-white hover:bg-blue-700"
                        >
                          Save
                        </button>
                      </div>
                    </div>
                  ) : (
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
                              <CheckCircle2 className="h-3 w-3" />
                              Answered
                            </span>
                          )}
                          <button
                            type="button"
                            onClick={() => startEditQ(q)}
                            title="Edit question"
                            className="rounded p-1 text-slate-400 hover:bg-slate-100 hover:text-slate-700"
                          >
                            <Pencil className="h-3.5 w-3.5" />
                          </button>
                          <button
                            type="button"
                            onClick={() => deleteQ(q.id)}
                            title="Delete question"
                            className="rounded p-1 text-slate-400 hover:bg-rose-50 hover:text-rose-600"
                          >
                            <Trash2 className="h-3.5 w-3.5" />
                          </button>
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

                      <div className="mt-3">
                        <button
                          type="button"
                          onClick={() => handleLogAnswerForQuestion(q.id)}
                          className="inline-flex items-center gap-1.5 rounded-md border border-blue-200 bg-blue-50 px-2.5 py-1 text-xs font-semibold text-blue-700 hover:bg-blue-100 transition-colors"
                        >
                          <MessageSquarePlus className="h-3.5 w-3.5" />
                          Log Client Answer
                        </button>
                      </div>
                    </div>
                  )
                )}
              </div>
            )}

            <div className="mt-4 pt-3 border-t border-slate-100">
              {addingQ ? (
                <form
                  onSubmit={(e) => addQuestion(e)}
                  className="rounded-lg border border-slate-200 bg-slate-50 p-4 space-y-2.5"
                >
                  <div className="flex items-center justify-between">
                    <span className="text-xs font-semibold text-slate-800">
                      Add Custom Clarification Question
                    </span>
                    <button
                      type="button"
                      onClick={() => setAddingQ(false)}
                      className="text-slate-400 hover:text-slate-600"
                    >
                      <X className="h-4 w-4" />
                    </button>
                  </div>
                  <div className="grid grid-cols-1 sm:grid-cols-2 gap-2.5">
                    <input
                      type="text"
                      value={newQTopic}
                      onChange={(e) => setNewQTopic(e.target.value)}
                      placeholder="Related topic (e.g. Hosting)"
                      className="rounded-md border border-slate-300 bg-white px-2.5 py-1.5 text-xs focus:border-blue-600 focus:outline-none"
                    />
                    <select
                      value={newQPriority}
                      onChange={(e) =>
                        setNewQPriority(e.target.value as PriorityLevel)
                      }
                      className="rounded-md border border-slate-300 bg-white px-2.5 py-1.5 text-xs capitalize focus:border-blue-600 focus:outline-none"
                    >
                      {PRIORITIES.map((p) => (
                        <option key={p} value={p}>
                          {p}
                        </option>
                      ))}
                    </select>
                  </div>
                  <input
                    type="text"
                    required
                    value={newQText}
                    onChange={(e) => setNewQText(e.target.value)}
                    placeholder="Question to ask the client..."
                    className="w-full rounded-md border border-slate-300 bg-white px-2.5 py-1.5 text-sm focus:border-blue-600 focus:outline-none"
                  />
                  <input
                    type="text"
                    value={newQWhy}
                    onChange={(e) => setNewQWhy(e.target.value)}
                    placeholder="Why it matters..."
                    className="w-full rounded-md border border-slate-300 bg-white px-2.5 py-1.5 text-xs focus:border-blue-600 focus:outline-none"
                  />
                  <div className="flex justify-end gap-2">
                    <button
                      type="submit"
                      className="rounded-md bg-blue-600 px-3 py-1.5 text-xs font-semibold text-white hover:bg-blue-700"
                    >
                      Add Question
                    </button>
                  </div>
                </form>
              ) : (
                <button
                  type="button"
                  onClick={() => setAddingQ(true)}
                  className="inline-flex items-center gap-1.5 rounded-lg border border-dashed border-slate-300 px-3 py-1.5 text-xs font-semibold text-slate-700 hover:border-blue-400 hover:text-blue-700 transition-colors"
                >
                  <Plus className="h-3.5 w-3.5" />
                  Add Custom Question
                </button>
              )}
            </div>
          </section>

          {/* Section 6: Client Answers & Attested Re-Analysis */}
          <ClientAnswersPanel
            brief={brief}
            preselectedQuestionId={preselectedQuestionId}
            onClearPreselectedQuestion={clearPreselectedQuestion}
            onUpdateBrief={onUpdateBrief}
          />

          {/* Section 7: Freelancer Scoping Notes */}
          <section className="rounded-xl border border-slate-200 bg-white p-6 shadow-sm">
            <div className="flex items-center gap-2 mb-1">
              <StickyNote className="h-4 w-4 text-slate-600" />
              <h3 className="text-base font-bold text-slate-900">
                Freelancer Scoping Notes
              </h3>
            </div>
            <p className="text-xs text-slate-500 mb-3">
              Private internal notes saved in your browser and preserved across
              re-analysis.
            </p>
            <textarea
              rows={3}
              value={brief.freelancer_notes}
              onChange={(e) =>
                commitBrief({ freelancer_notes: e.target.value })
              }
              placeholder="Add your own estimation notes, risk observations, or technical reminders..."
              className="w-full rounded-lg border border-slate-300 bg-white px-3.5 py-2.5 text-sm text-slate-900 placeholder:text-slate-400 focus:border-blue-600 focus:outline-none focus:ring-2 focus:ring-blue-600/20"
            />
          </section>
        </div>
      </div>
    </div>
  );
}

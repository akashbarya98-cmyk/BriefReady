import { useEffect, useRef, useState } from "react";
import {
  AlertCircle,
  CheckCircle2,
  Loader2,
  MessageSquarePlus,
  RefreshCw,
  ShieldCheck,
  Trash2,
  X,
} from "lucide-react";
import { ApiError, updateBrief } from "../lib/api";
import type { BriefDocument, ClientAnswer } from "../types/brief";

const CHANNELS = [
  "Email",
  "WhatsApp",
  "Phone / Video Call",
  "In-Person Meeting",
  "Slack / Chat",
];

interface ClientAnswersPanelProps {
  brief: BriefDocument;
  preselectedQuestionId: string | null;
  onClearPreselectedQuestion: () => void;
  onUpdateBrief: (updated: BriefDocument) => void;
}

export function ClientAnswersPanel({
  brief,
  preselectedQuestionId,
  onClearPreselectedQuestion,
  onUpdateBrief,
}: ClientAnswersPanelProps) {
  const [selectedQuestionId, setSelectedQuestionId] = useState<string>("");
  const [answerText, setAnswerText] = useState("");
  const [sourceChannel, setSourceChannel] = useState<string>("Email");
  const [attested, setAttested] = useState(false);

  const [consentChecked, setConsentChecked] = useState(brief.ai_consent_granted);
  const [isUpdating, setIsUpdating] = useState(false);
  const [updateError, setUpdateError] = useState<string | null>(null);
  const [changesSummary, setChangesSummary] = useState<string[] | null>(null);
  const updatingLockRef = useRef(false);

  useEffect(() => {
    if (preselectedQuestionId) {
      setSelectedQuestionId(preselectedQuestionId);
      onClearPreselectedQuestion();
    }
  }, [preselectedQuestionId, onClearPreselectedQuestion]);

  useEffect(() => {
    setConsentChecked(brief.ai_consent_granted);
  }, [brief.ai_consent_granted]);

  const attestedAnswers = brief.client_answers.filter(
    (ans) => ans.attested_by_freelancer && ans.answer_text.trim().length > 0
  );

  const canSaveAnswer = answerText.trim().length > 0 && attested;
  const canReanalyze =
    attestedAnswers.length > 0 && consentChecked && !isUpdating;

  const handleSaveAnswer = (e: React.FormEvent) => {
    e.preventDefault();
    if (!canSaveAnswer) {
      return;
    }

    const linkedQuestion = brief.questions.find(
      (q) => q.id === selectedQuestionId
    );
    const nowIso = new Date().toISOString();

    const newAnswer: ClientAnswer = {
      id: `ans-${Date.now()}`,
      question_id: linkedQuestion ? linkedQuestion.id : null,
      question_text: linkedQuestion
        ? linkedQuestion.question
        : "General / Additional client reply",
      answer_text: answerText.trim(),
      attested_by_freelancer: true,
      source_channel: sourceChannel,
      attested_at: nowIso,
    };

    const updatedQuestions = linkedQuestion
      ? brief.questions.map((q) =>
          q.id === linkedQuestion.id ? { ...q, answered: true } : q
        )
      : brief.questions;

    onUpdateBrief({
      ...brief,
      updated_at: nowIso,
      client_answers: [...brief.client_answers, newAnswer],
      questions: updatedQuestions,
    });

    setAnswerText("");
    setAttested(false);
    setSelectedQuestionId("");
  };

  const handleRemoveAnswer = (answerId: string) => {
    onUpdateBrief({
      ...brief,
      updated_at: new Date().toISOString(),
      client_answers: brief.client_answers.filter((a) => a.id !== answerId),
    });
  };

  const handleReanalyze = async () => {
    if (!canReanalyze || updatingLockRef.current) {
      return;
    }
    updatingLockRef.current = true;
    setIsUpdating(true);
    setUpdateError(null);
    try {
      const response = await updateBrief({
        current_brief: brief,
        ai_consent_granted: true,
      });
      onUpdateBrief(response.brief);
      setChangesSummary(response.changes_summary);
    } catch (err) {
      if (err instanceof ApiError || err instanceof Error) {
        setUpdateError(err.message);
      } else {
        setUpdateError("Failed to re-analyze brief.");
      }
    } finally {
      updatingLockRef.current = false;
      setIsUpdating(false);
    }
  };

  return (
    <section
      id="section-client-answers"
      className="rounded-xl border border-slate-200 bg-white p-6 shadow-sm space-y-5"
    >
      <div>
        <div className="flex items-center gap-2">
          <MessageSquarePlus className="h-4 w-4 text-blue-600" />
          <h3 className="text-base font-bold text-slate-900">
            6. Client Answers &amp; Re-Analyze ({brief.client_answers.length})
          </h3>
        </div>
        <p className="text-xs text-slate-500 mt-1">
          Copy the questions above, send them to your client outside
          BriefReady, then log and attest their replies here to update the
          brief.
        </p>
      </div>

      {changesSummary && changesSummary.length > 0 && (
        <div className="rounded-lg border border-emerald-200 bg-emerald-50 p-4 flex items-start justify-between gap-3">
          <div className="flex items-start gap-2.5">
            <CheckCircle2 className="h-4 w-4 text-emerald-600 shrink-0 mt-0.5" />
            <div className="text-xs text-emerald-900">
              <p className="font-semibold">
                Brief updated with attested client answers
              </p>
              <ul className="mt-1 space-y-0.5 list-disc list-inside">
                {changesSummary.map((line, idx) => (
                  <li key={idx}>{line}</li>
                ))}
              </ul>
            </div>
          </div>
          <button
            type="button"
            onClick={() => setChangesSummary(null)}
            className="text-emerald-700 hover:text-emerald-900"
            aria-label="Dismiss summary"
          >
            <X className="h-4 w-4" />
          </button>
        </div>
      )}

      <form
        onSubmit={(e) => handleSaveAnswer(e)}
        className="rounded-lg border border-slate-200 bg-slate-50 p-4 space-y-3.5"
      >
        <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
          <div>
            <label
              htmlFor="answer-question-select"
              className="block text-xs font-semibold text-slate-700 mb-1"
            >
              Linked Question
            </label>
            <select
              id="answer-question-select"
              value={selectedQuestionId}
              onChange={(e) => setSelectedQuestionId(e.target.value)}
              className="w-full rounded-md border border-slate-300 bg-white px-2.5 py-1.5 text-xs text-slate-900 focus:border-blue-600 focus:outline-none"
            >
              <option value="">General / Additional client reply</option>
              {brief.questions.map((q) => (
                <option key={q.id} value={q.id}>
                  #{q.priority_rank}: {q.question}
                </option>
              ))}
            </select>
          </div>

          <div>
            <label
              htmlFor="answer-channel-select"
              className="block text-xs font-semibold text-slate-700 mb-1"
            >
              Source Channel
            </label>
            <select
              id="answer-channel-select"
              value={sourceChannel}
              onChange={(e) => setSourceChannel(e.target.value)}
              className="w-full rounded-md border border-slate-300 bg-white px-2.5 py-1.5 text-xs text-slate-900 focus:border-blue-600 focus:outline-none"
            >
              {CHANNELS.map((ch) => (
                <option key={ch} value={ch}>
                  {ch}
                </option>
              ))}
            </select>
          </div>
        </div>

        <div>
          <label
            htmlFor="client-answer-textarea"
            className="block text-xs font-semibold text-slate-700 mb-1"
          >
            Client&apos;s Reply (Verbatim)
          </label>
          <textarea
            id="client-answer-textarea"
            rows={3}
            value={answerText}
            onChange={(e) => setAnswerText(e.target.value)}
            placeholder="Paste or transcribe exactly what the client replied..."
            className="w-full rounded-md border border-slate-300 bg-white px-3 py-2 text-sm text-slate-900 placeholder:text-slate-400 focus:border-blue-600 focus:outline-none focus:ring-2 focus:ring-blue-600/20"
          />
        </div>

        <label className="flex items-start gap-2.5 cursor-pointer">
          <input
            type="checkbox"
            checked={attested}
            onChange={(e) => setAttested(e.target.checked)}
            className="mt-0.5 h-4 w-4 rounded border-slate-300 text-blue-600 focus:ring-blue-600"
          />
          <span className="text-xs text-slate-700 leading-relaxed">
            I attest that this reply was provided directly by the client via the
            selected channel.
          </span>
        </label>

        <div className="flex justify-end">
          <button
            type="submit"
            disabled={!canSaveAnswer}
            className="inline-flex items-center gap-1.5 rounded-lg bg-slate-900 px-3.5 py-2 text-xs font-semibold text-white hover:bg-slate-800 transition-colors disabled:bg-slate-300 disabled:cursor-not-allowed"
          >
            <ShieldCheck className="h-3.5 w-3.5" />
            Save Attested Answer
          </button>
        </div>
      </form>

      {brief.client_answers.length > 0 && (
        <div className="space-y-2.5">
          <h4 className="text-xs font-semibold uppercase tracking-wider text-slate-500">
            Logged Client Answers
          </h4>
          {brief.client_answers.map((ans) => (
            <div
              key={ans.id}
              className="rounded-lg border border-slate-200 p-3.5 flex items-start justify-between gap-3"
            >
              <div className="space-y-1">
                <div className="flex flex-wrap items-center gap-1.5">
                  <span className="inline-flex items-center gap-1 rounded-full border border-blue-200 bg-blue-50 px-2 py-0.5 text-[11px] font-medium text-blue-800">
                    <CheckCircle2 className="h-3 w-3" />
                    {ans.attested_by_freelancer ? "Attested" : "Unattested"}
                  </span>
                  <span className="rounded bg-slate-100 px-2 py-0.5 text-[11px] font-medium text-slate-700">
                    {ans.source_channel}
                  </span>
                  <span className="text-[11px] text-slate-500">
                    {ans.attested_at.slice(0, 10)}
                  </span>
                </div>
                <p className="text-xs text-slate-500">{ans.question_text}</p>
                <p className="text-sm text-slate-900 whitespace-pre-wrap">
                  &ldquo;{ans.answer_text}&rdquo;
                </p>
              </div>
              <button
                type="button"
                onClick={() => handleRemoveAnswer(ans.id)}
                className="rounded p-1 text-slate-400 hover:bg-rose-50 hover:text-rose-600 transition-colors shrink-0"
                title="Remove answer"
              >
                <Trash2 className="h-4 w-4" />
              </button>
            </div>
          ))}
        </div>
      )}

      {updateError && (
        <div className="rounded-lg border border-rose-200 bg-rose-50 p-3 flex items-start gap-2 text-xs text-rose-800">
          <AlertCircle className="h-4 w-4 text-rose-600 shrink-0 mt-0.5" />
          <span>{updateError}</span>
        </div>
      )}

      <div className="pt-2 border-t border-slate-100 flex flex-wrap items-center justify-between gap-3">
        {!brief.ai_consent_granted ? (
          <label className="flex items-center gap-2 text-xs text-slate-700 cursor-pointer">
            <input
              type="checkbox"
              checked={consentChecked}
              onChange={(e) => setConsentChecked(e.target.checked)}
              className="h-4 w-4 rounded border-slate-300 text-blue-600"
            />
            <span>Confirm AI consent for re-analysis</span>
          </label>
        ) : (
          <span className="text-xs text-slate-500">
            Manual edits and freelancer-proposed items are preserved during
            re-analysis.
          </span>
        )}

        <button
          type="button"
          disabled={!canReanalyze}
          onClick={() => void handleReanalyze()}
          className="inline-flex items-center gap-2 rounded-lg bg-blue-600 px-4 py-2.5 text-xs font-semibold text-white shadow-sm hover:bg-blue-700 transition-colors disabled:bg-slate-300 disabled:cursor-not-allowed"
        >
          {isUpdating ? (
            <>
              <Loader2 className="h-4 w-4 animate-spin" />
              Re-analyzing with attested answers &amp; verifying provenance...
            </>
          ) : (
            <>
              <RefreshCw className="h-4 w-4" />
              Re-Analyze Brief with Attested Answers
            </>
          )}
        </button>
      </div>
    </section>
  );
}

import { PROVENANCE_META, type BriefDocument } from "../types/brief";

export async function copyToClipboard(text: string): Promise<boolean> {
  try {
    if (navigator.clipboard && typeof navigator.clipboard.writeText === "function") {
      await navigator.clipboard.writeText(text);
      return true;
    }
  } catch {
    // Fall back to textarea selection below
  }

  try {
    const textarea = document.createElement("textarea");
    textarea.value = text;
    textarea.setAttribute("readonly", "");
    textarea.style.position = "fixed";
    textarea.style.opacity = "0";
    textarea.style.pointerEvents = "none";
    document.body.appendChild(textarea);
    textarea.select();
    const ok = document.execCommand("copy");
    document.body.removeChild(textarea);
    return ok;
  } catch {
    return false;
  }
}

export function formatFullBrief(brief: BriefDocument): string {
  const lines: string[] = [];

  lines.push(`# ${brief.project_title}`);
  lines.push("");
  lines.push("## Project Summary");
  lines.push(brief.project_summary);
  lines.push("");

  lines.push("## Original Client Request (Preserved Verbatim)");
  for (const rawLine of brief.original_request.split(/\r?\n/)) {
    lines.push(`> ${rawLine}`);
  }
  lines.push("");

  lines.push("## Requirements & Scope");
  if (brief.requirements.length === 0) {
    lines.push("_No requirements recorded._");
  } else {
    for (const req of brief.requirements) {
      const provLabel = PROVENANCE_META[req.provenance].label;
      const editedTag = req.is_manually_edited ? " [Edited]" : "";
      lines.push(
        `- **${req.title}** [${provLabel}]${editedTag} (${req.category}): ${req.description}`
      );
      if (req.evidence_quote) {
        lines.push(
          `  - Evidence (${req.evidence_match_type}): "${req.evidence_quote}"`
        );
      }
      if (req.attestation_note) {
        lines.push(`  - ${req.attestation_note}`);
      }
    }
  }
  lines.push("");

  lines.push("## Unclear Wording Flagged");
  if (brief.ambiguous_phrases.length === 0) {
    lines.push("_No ambiguous phrases flagged._");
  } else {
    for (const amb of brief.ambiguous_phrases) {
      const status = amb.resolved ? "Resolved" : "Needs Clarification";
      lines.push(
        `- "${amb.phrase}" [${status}] — ${amb.reason} (Clarification needed: ${amb.clarification_needed})`
      );
    }
  }
  lines.push("");

  lines.push("## Missing Decisions (To Be Confirmed)");
  if (brief.missing_decisions.length === 0) {
    lines.push("_No missing decisions._");
  } else {
    for (const dec of brief.missing_decisions) {
      const provLabel = PROVENANCE_META[dec.provenance].label;
      lines.push(
        `- **${dec.topic}** [${provLabel}] (${dec.impact} impact): ${dec.details}`
      );
      if (dec.resolution_note) {
        lines.push(`  - Resolution: ${dec.resolution_note}`);
      }
    }
  }
  lines.push("");

  lines.push("## Deliverables Checklist");
  if (brief.deliverables.length === 0) {
    lines.push("_No deliverables listed._");
  } else {
    for (const deliv of brief.deliverables) {
      const mark = deliv.included ? "x" : " ";
      const provLabel = PROVENANCE_META[deliv.provenance].label;
      lines.push(
        `- [${mark}] **${deliv.title}** [${provLabel}] — ${deliv.description}`
      );
    }
  }
  lines.push("");

  lines.push("## Prioritized Clarification Questions");
  if (brief.questions.length === 0) {
    lines.push("_No clarification questions._");
  } else {
    for (const q of brief.questions) {
      const answeredTag = q.answered ? " [Answered]" : "";
      lines.push(
        `${q.priority_rank}. [${q.priority.toUpperCase()}] (${q.related_topic})${answeredTag} ${q.question}`
      );
      lines.push(`   Why it matters: ${q.why_it_matters}`);
    }
  }

  if (brief.client_answers.length > 0) {
    lines.push("");
    lines.push("## Attested Client Answers");
    for (const ans of brief.client_answers) {
      const dateLabel = ans.attested_at.slice(0, 10);
      const status = ans.attested_by_freelancer ? "Attested" : "Unattested";
      lines.push(
        `- [${status} via ${ans.source_channel}, ${dateLabel}] Q: ${ans.question_text}`
      );
      lines.push(`  A: "${ans.answer_text}"`);
    }
  }

  if (brief.freelancer_notes.trim()) {
    lines.push("");
    lines.push("## Freelancer Notes");
    lines.push(brief.freelancer_notes.trim());
  }

  return lines.join("\n");
}

export function formatDeliverablesChecklist(brief: BriefDocument): string {
  const included = brief.deliverables.filter((d) => d.included);
  const openDecisions = brief.missing_decisions.filter(
    (d) => d.provenance === "to_be_confirmed"
  );

  const clientBacked = included.filter(
    (d) => d.provenance === "client_stated" || d.provenance === "client_confirmed"
  );
  const freelancerProposed = included.filter(
    (d) => d.provenance === "freelancer_proposed"
  );
  const aiSuggested = included.filter(
    (d) => d.provenance === "ai_suggestion" || d.provenance === "to_be_confirmed"
  );

  const lines: string[] = [];
  lines.push(`# Deliverables Checklist — ${brief.project_title}`);
  lines.push("");

  if (included.length === 0) {
    lines.push("_No deliverables currently included._");
  } else {
    const groups = [
      { title: "Client-Stated & Confirmed Deliverables", items: clientBacked },
      { title: "Freelancer-Proposed Deliverables", items: freelancerProposed },
      { title: "AI-Suggested Deliverables", items: aiSuggested },
    ];
    for (const group of groups) {
      if (group.items.length === 0) continue;
      lines.push(`## ${group.title}`);
      for (const deliv of group.items) {
        const provLabel = PROVENANCE_META[deliv.provenance].label;
        lines.push(
          `- [ ] **${deliv.title}** [${provLabel}] — ${deliv.description}`
        );
      }
      lines.push("");
    }
  }

  if (openDecisions.length > 0) {
    lines.push(
      `> Note: ${openDecisions.length} open decision(s) marked "To be confirmed" may affect final deliverables (${openDecisions
        .map((d) => d.topic)
        .join(", ")}).`
    );
  }

  return lines.join("\n").trimEnd();
}

export function formatClientQuestions(brief: BriefDocument): string {
  const unanswered = brief.questions.filter((q) => !q.answered);
  const list = unanswered.length > 0 ? unanswered : brief.questions;

  const lines: string[] = [];
  lines.push(`Hi! Thanks for sharing the details for ${brief.project_title}.`);
  lines.push("");

  if (unanswered.length === 0 && brief.questions.length > 0) {
    lines.push(
      "All initial clarification questions have been marked answered. Here is the full list for reference:"
    );
  } else {
    lines.push(
      "To make sure we align on scope, timeline, and deliverables before starting, could you clarify the following?"
    );
  }
  lines.push("");

  if (list.length === 0) {
    lines.push("No open clarification questions at this time.");
  } else {
    list.forEach((q, idx) => {
      lines.push(`${idx + 1}. ${q.question}`);
      lines.push(`   Context: ${q.why_it_matters}`);
    });
  }

  lines.push("");
  lines.push("Once you confirm these details, I'll finalize the project brief.");

  return lines.join("\n");
}

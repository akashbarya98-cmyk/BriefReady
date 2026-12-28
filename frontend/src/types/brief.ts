export type ProvenanceStatus =
  | "client_stated"
  | "client_confirmed"
  | "freelancer_proposed"
  | "ai_suggestion"
  | "to_be_confirmed";

export type RequirementCategory =
  | "functional"
  | "design"
  | "content"
  | "technical"
  | "timeline"
  | "budget"
  | "constraint"
  | "other";

export type EvidenceMatchType =
  | "verbatim"
  | "normalized"
  | "attested_answer"
  | "none";

export type PriorityLevel = "high" | "medium" | "low";

export type RequirementStatus = "confirmed" | "unclear" | "missing";

export type AmbiguityType = "vague_expression" | "ambiguous_requirement";

export interface RequirementItem {
  id: string;
  title: string;
  description: string;
  category: RequirementCategory;
  provenance: ProvenanceStatus;
  status?: RequirementStatus;
  evidence_quote?: string | null;
  evidence_match_type: EvidenceMatchType;
  attestation_note?: string | null;
  source_answer_id?: string | null;
  downgrade_reason?: string | null;
  is_manually_edited: boolean;
}

export interface AmbiguousPhrase {
  id: string;
  phrase: string;
  ambiguity_type?: AmbiguityType;
  reason: string;
  clarification_needed: string;
  resolved: boolean;
}

export interface MissingDecision {
  id: string;
  topic: string;
  details: string;
  impact: PriorityLevel;
  provenance: "to_be_confirmed" | "client_confirmed" | "freelancer_proposed";
  resolution_note?: string | null;
}

export interface DeliverableItem {
  id: string;
  title: string;
  description: string;
  provenance: ProvenanceStatus;
  evidence_quote?: string | null;
  included: boolean;
  is_manually_edited: boolean;
}

export interface ClarificationQuestion {
  id: string;
  question: string;
  why_it_matters: string;
  priority: PriorityLevel;
  priority_rank: number;
  related_topic: string;
  answered: boolean;
}

export interface ClientAnswer {
  id: string;
  question_id?: string | null;
  question_text: string;
  answer_text: string;
  attested_by_freelancer: boolean;
  source_channel: string;
  attested_at: string;
}

export interface BriefDocument {
  id: string;
  created_at: string;
  updated_at: string;
  project_title: string;
  project_summary: string;
  original_request: string;
  requirements: RequirementItem[];
  ambiguous_phrases: AmbiguousPhrase[];
  missing_decisions: MissingDecision[];
  deliverables: DeliverableItem[];
  questions: ClarificationQuestion[];
  client_answers: ClientAnswer[];
  freelancer_notes: string;
  ai_consent_granted: boolean;
}

export interface AnalyzeRequest {
  original_request: string;
  ai_consent_granted: boolean;
}

export interface AnalyzeResponse {
  brief: BriefDocument;
  validation_warnings: string[];
}

export interface UpdateBriefRequest {
  current_brief: BriefDocument;
  ai_consent_granted: boolean;
}

export interface UpdateBriefResponse {
  brief: BriefDocument;
  changes_summary: string[];
}

export interface HealthResponse {
  status: "ok";
  service: string;
  gemini_configured: boolean;
  model: string;
}

export interface ProvenanceMeta {
  label: string;
  description: string;
  badgeClass: string;
  dotClass: string;
}

export const PROVENANCE_META: Record<ProvenanceStatus, ProvenanceMeta> = {
  client_stated: {
    label: "Client Stated",
    description: "Verified verbatim or normalized against the original client request.",
    badgeClass: "bg-emerald-50 text-emerald-800 border-emerald-200",
    dotClass: "bg-emerald-500",
  },
  client_confirmed: {
    label: "Client Confirmed",
    description: "Verified against a freelancer-attested client answer.",
    badgeClass: "bg-blue-50 text-blue-800 border-blue-200",
    dotClass: "bg-blue-500",
  },
  freelancer_proposed: {
    label: "Freelancer Proposed",
    description: "Proposed by the freelancer for client sign-off.",
    badgeClass: "bg-indigo-50 text-indigo-800 border-indigo-200",
    dotClass: "bg-indigo-500",
  },
  ai_suggestion: {
    label: "AI Suggestion",
    description: "AI-generated suggestion — never treated as client-approved.",
    badgeClass: "bg-violet-50 text-violet-800 border-violet-200",
    dotClass: "bg-violet-500",
  },
  to_be_confirmed: {
    label: "To be confirmed",
    description: "Open item that still needs explicit client confirmation.",
    badgeClass: "bg-amber-50 text-amber-900 border-amber-200",
    dotClass: "bg-amber-500",
  },
};

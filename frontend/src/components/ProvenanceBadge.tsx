import {
  CheckCircle2,
  FileCheck2,
  HelpCircle,
  Sparkles,
  UserCheck,
} from "lucide-react";
import { PROVENANCE_META, type ProvenanceStatus } from "../types/brief";

const PROVENANCE_ORDER: ProvenanceStatus[] = [
  "client_stated",
  "client_confirmed",
  "freelancer_proposed",
  "ai_suggestion",
  "to_be_confirmed",
];

function getProvenanceIcon(status: ProvenanceStatus) {
  switch (status) {
    case "client_stated":
      return FileCheck2;
    case "client_confirmed":
      return CheckCircle2;
    case "freelancer_proposed":
      return UserCheck;
    case "ai_suggestion":
      return Sparkles;
    case "to_be_confirmed":
      return HelpCircle;
  }
}

interface ProvenanceBadgeProps {
  status: ProvenanceStatus;
  className?: string;
}

export function ProvenanceBadge({
  status,
  className = "",
}: ProvenanceBadgeProps) {
  const meta = PROVENANCE_META[status];
  const Icon = getProvenanceIcon(status);

  return (
    <span
      title={meta.description}
      className={`inline-flex items-center gap-1.5 rounded-full border px-2.5 py-0.5 text-xs font-medium ${meta.badgeClass} ${className}`}
    >
      <Icon className="h-3.5 w-3.5 shrink-0" />
      <span>{meta.label}</span>
    </span>
  );
}

export function ProvenanceLegend() {
  return (
    <div className="rounded-xl border border-slate-200 bg-white p-4 shadow-sm">
      <h3 className="text-xs font-semibold uppercase tracking-wider text-slate-500">
        Provenance Legend
      </h3>
      <p className="mt-1 text-xs text-slate-500">
        Every scope item is tagged by who verified it. Substring/normalized
        matching is a baseline source check, not proof of semantic correctness.
      </p>
      <ul className="mt-3 space-y-2">
        {PROVENANCE_ORDER.map((status) => {
          const meta = PROVENANCE_META[status];
          return (
            <li key={status} className="flex items-start gap-2.5">
              <ProvenanceBadge status={status} className="shrink-0 mt-0.5" />
              <span className="text-xs text-slate-600 leading-relaxed">
                {meta.description}
              </span>
            </li>
          );
        })}
      </ul>
    </div>
  );
}

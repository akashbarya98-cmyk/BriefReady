import type { BriefDocument } from "../types/brief";

const STORAGE_KEY = "briefready_active_session_v1";

export interface BriefSession {
  draftInput: string;
  activeBrief: BriefDocument | null;
  validationWarnings: string[];
  lastUpdated: string;
}

const DEFAULT_SESSION: BriefSession = {
  draftInput: "",
  activeBrief: null,
  validationWarnings: [],
  lastUpdated: "",
};

export function loadSession(): BriefSession {
  try {
    const raw = window.localStorage.getItem(STORAGE_KEY);
    if (!raw) {
      return { ...DEFAULT_SESSION };
    }
    const parsed = JSON.parse(raw) as Partial<BriefSession>;
    return {
      draftInput: typeof parsed.draftInput === "string" ? parsed.draftInput : "",
      activeBrief: parsed.activeBrief ?? null,
      validationWarnings: Array.isArray(parsed.validationWarnings)
        ? parsed.validationWarnings.filter((w): w is string => typeof w === "string")
        : [],
      lastUpdated: typeof parsed.lastUpdated === "string" ? parsed.lastUpdated : "",
    };
  } catch {
    return { ...DEFAULT_SESSION };
  }
}

export function saveSession(
  session: Omit<BriefSession, "lastUpdated">
): void {
  try {
    const payload: BriefSession = {
      ...session,
      lastUpdated: new Date().toISOString(),
    };
    window.localStorage.setItem(STORAGE_KEY, JSON.stringify(payload));
  } catch {
    // Ignore storage quota or privacy mode errors
  }
}

export function clearSession(): void {
  try {
    window.localStorage.removeItem(STORAGE_KEY);
  } catch {
    // Ignore storage access errors
  }
}

// localStorage only, and only these two keys. Every access is wrapped so the
// app still works where storage is blocked (private browsing).

const CONSENT_KEY = "cyberThambi.consent";
const FAMILY_KEY = "cyberThambi.family";

export interface Family {
  name: string;
  number: string;
}

export function hasConsent(): boolean {
  try {
    return localStorage.getItem(CONSENT_KEY) === "1";
  } catch {
    return false;
  }
}

export function saveConsent(): void {
  try {
    localStorage.setItem(CONSENT_KEY, "1");
  } catch {
    // Storage is blocked: the notice will show again next visit.
  }
}

export function loadFamily(): Family | null {
  try {
    const raw = localStorage.getItem(FAMILY_KEY);
    if (!raw) return null;
    const data = JSON.parse(raw) as Partial<Family>;
    if (typeof data.name === "string" && typeof data.number === "string") {
      return { name: data.name, number: data.number };
    }
    return null;
  } catch {
    return null;
  }
}

/** Returns false when the browser refused to store the value. */
export function saveFamily(family: Family): boolean {
  try {
    localStorage.setItem(FAMILY_KEY, JSON.stringify(family));
    return true;
  } catch {
    return false;
  }
}

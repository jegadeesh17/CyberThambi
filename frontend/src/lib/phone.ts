// Indian mobile numbers: optional +91, then 10 digits starting 6-9.
// Spaces are ignored; the stored form is always +91XXXXXXXXXX.

const PATTERN = /^(\+91)?([6-9]\d{9})$/;

export function normalizeIndianMobile(input: string): string | null {
  const stripped = input.replace(/\s+/g, "");
  const match = PATTERN.exec(stripped);
  return match ? `+91${match[2]}` : null;
}

// One icon set: 24px grid, 2px round strokes, drawn here so no icon font or
// emoji is involved. Icons are decorative; the words next to them carry the
// meaning, so they are hidden from assistive technology.

export type IconName =
  | "mic"
  | "stop"
  | "danger"
  | "suspicious"
  | "not_sure"
  | "phone"
  | "speaker"
  | "chevron"
  | "info"
  | "family"
  | "external";

const PATHS: Record<IconName, string[]> = {
  mic: [
    "M12 3a3 3 0 0 0-3 3v6a3 3 0 0 0 6 0V6a3 3 0 0 0-3-3Z",
    "M5 11a7 7 0 0 0 14 0",
    "M12 18v3",
  ],
  stop: ["M7 7h10v10H7z"],
  danger: ["M8.5 3h7L21 8.5v7L15.5 21h-7L3 15.5v-7L8.5 3Z", "M12 7.5v5.5", "M12 16.3v.2"],
  suspicious: ["M12 3 3 19h18L12 3Z", "M12 10v4", "M12 16.8v.2"],
  not_sure: ["M12 21a9 9 0 1 0 0-18 9 9 0 0 0 0 18Z", "M9.5 9.5a2.5 2.5 0 1 1 3.5 2.3c-.6.3-1 .9-1 1.6", "M12 16.8v.2"],
  phone: [
    "M5 4h3.5l1.5 4-2 1.3a11 11 0 0 0 5.7 5.7L15 13l4 1.5V18a2 2 0 0 1-2 2A13 13 0 0 1 3 6a2 2 0 0 1 2-2Z",
  ],
  speaker: ["M4 9.5v5h3.5L12 18V6L7.5 9.5H4Z", "M15.5 9a4 4 0 0 1 0 6", "M18 6.5a7.5 7.5 0 0 1 0 11"],
  chevron: ["m6 9 6 6 6-6"],
  info: ["M12 21a9 9 0 1 0 0-18 9 9 0 0 0 0 18Z", "M12 11v5", "M12 7.8v.2"],
  family: [
    "M9 11a3 3 0 1 0 0-6 3 3 0 0 0 0 6Z",
    "M3.5 19a5.5 5.5 0 0 1 11 0",
    "M16.5 11a2.5 2.5 0 1 0 0-5",
    "M17 14.2a4.5 4.5 0 0 1 3.5 4.8",
  ],
  external: ["M14 4h6v6", "M20 4l-9 9", "M18 14v5a1 1 0 0 1-1 1H5a1 1 0 0 1-1-1V7a1 1 0 0 1 1-1h5"],
};

interface Props {
  name: IconName;
  size?: number;
}

export function Icon({ name, size = 24 }: Props) {
  return (
    <svg
      className="icon"
      width={size}
      height={size}
      viewBox="0 0 24 24"
      fill="none"
      stroke="currentColor"
      strokeWidth="2"
      strokeLinecap="round"
      strokeLinejoin="round"
      aria-hidden="true"
      focusable="false"
    >
      {PATHS[name].map((d) => (
        <path key={d} d={d} />
      ))}
    </svg>
  );
}

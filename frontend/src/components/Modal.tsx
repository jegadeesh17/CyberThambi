import { useEffect, useRef, type ReactNode } from "react";

interface Props {
  titleId: string;
  /** Called on Escape. Omit for a notice that must be answered. */
  onClose?: () => void;
  children: ReactNode;
}

/** A sheet over the screen. The caller marks the page behind it `inert`. */
export function Modal({ titleId, onClose, children }: Props) {
  const sheet = useRef<HTMLDivElement>(null);

  useEffect(() => {
    const previous = document.activeElement as HTMLElement | null;
    const first = sheet.current?.querySelector<HTMLElement>("[data-autofocus], input, button");
    first?.focus();
    return () => previous?.focus?.();
  }, []);

  useEffect(() => {
    if (!onClose) return;
    const onKey = (event: KeyboardEvent) => {
      if (event.key === "Escape") onClose();
    };
    document.addEventListener("keydown", onKey);
    return () => document.removeEventListener("keydown", onKey);
  }, [onClose]);

  return (
    <div className="modal">
      <div
        ref={sheet}
        className="modal__sheet"
        role="dialog"
        aria-modal="true"
        aria-labelledby={titleId}
      >
        {children}
      </div>
    </div>
  );
}

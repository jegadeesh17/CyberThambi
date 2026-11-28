import { useCallback, useEffect, useRef, useState } from "react";

export const MAX_SECONDS = 25;
export const MIN_MS = 1000;

export interface Recording {
  blob: Blob;
  durationMs: number;
}

interface Options {
  onFinish: (recording: Recording) => void;
  onError: () => void;
}

export type RecorderState = "idle" | "recording";

/**
 * Records microphone audio with MediaRecorder (webm/opus where supported).
 * Stops by itself at MAX_SECONDS. The blob is handed over unchanged.
 */
export function useRecorder({ onFinish, onError }: Options) {
  const [state, setState] = useState<RecorderState>("idle");
  const [seconds, setSeconds] = useState(0);

  const recorder = useRef<MediaRecorder | null>(null);
  const stream = useRef<MediaStream | null>(null);
  const chunks = useRef<Blob[]>([]);
  const startedAt = useRef(0);
  const timer = useRef<number | undefined>(undefined);
  const starting = useRef(false);
  const callbacks = useRef({ onFinish, onError });

  useEffect(() => {
    callbacks.current = { onFinish, onError };
  }, [onFinish, onError]);

  const release = useCallback(() => {
    window.clearInterval(timer.current);
    stream.current?.getTracks().forEach((track) => track.stop());
    stream.current = null;
    recorder.current = null;
  }, []);

  const stop = useCallback(() => {
    const active = recorder.current;
    if (active && active.state !== "inactive") active.stop();
  }, []);

  const start = useCallback(async () => {
    if (starting.current || recorder.current) return;
    starting.current = true;
    try {
      if (!navigator.mediaDevices?.getUserMedia || typeof MediaRecorder === "undefined") {
        throw new Error("Recording is not supported here");
      }
      const media = await navigator.mediaDevices.getUserMedia({ audio: true });
      const preferred = "audio/webm;codecs=opus";
      const next = MediaRecorder.isTypeSupported(preferred)
        ? new MediaRecorder(media, { mimeType: preferred })
        : new MediaRecorder(media);

      stream.current = media;
      recorder.current = next;
      chunks.current = [];

      next.ondataavailable = (event) => {
        if (event.data.size > 0) chunks.current.push(event.data);
      };
      next.onstop = () => {
        const durationMs = performance.now() - startedAt.current;
        const blob = new Blob(chunks.current, { type: next.mimeType || "audio/webm" });
        release();
        setState("idle");
        setSeconds(0);
        callbacks.current.onFinish({ blob, durationMs });
      };

      startedAt.current = performance.now();
      next.start();
      setSeconds(0);
      setState("recording");
      timer.current = window.setInterval(() => {
        const elapsed = (performance.now() - startedAt.current) / 1000;
        setSeconds(Math.min(MAX_SECONDS, Math.floor(elapsed)));
        if (elapsed >= MAX_SECONDS) stop();
      }, 250);
    } catch (error) {
      console.warn("Could not start recording:", error);
      release();
      setState("idle");
      callbacks.current.onError();
    } finally {
      starting.current = false;
    }
  }, [release, stop]);

  // Release the microphone if the screen goes away mid-recording.
  useEffect(() => {
    return () => {
      const active = recorder.current;
      if (active) active.onstop = null;
      if (active && active.state !== "inactive") active.stop();
      release();
    };
  }, [release]);

  return { state, seconds, start, stop };
}

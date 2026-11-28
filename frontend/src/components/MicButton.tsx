import { MAX_SECONDS, MIN_MS, useRecorder } from "../hooks/useRecorder";
import {
  MIC_IDLE,
  MIC_LABEL_IDLE,
  MIC_LABEL_RECORDING,
  MIC_RECORDING,
  MIC_SENDING,
  S_NO_KEY,
} from "../texts";
import { Icon } from "./Icon";

interface Props {
  /** null while the server config is still loading. */
  voiceEnabled: boolean | null;
  /** True while a check is running. */
  busy: boolean;
  onRecordingStart: () => void;
  onRecorded: (audio: Blob) => void;
  /** Recording shorter than one second: nothing is sent. */
  onTooShort: () => void;
  onMicDenied: () => void;
}

function clock(seconds: number): string {
  return `0:${String(seconds).padStart(2, "0")}`;
}

export function MicButton({
  voiceEnabled,
  busy,
  onRecordingStart,
  onRecorded,
  onTooShort,
  onMicDenied,
}: Props) {
  const { state, seconds, start, stop } = useRecorder({
    onFinish: ({ blob, durationMs }) => {
      if (durationMs < MIN_MS) onTooShort();
      else onRecorded(blob);
    },
    onError: onMicDenied,
  });

  const recording = state === "recording";
  const keyless = voiceEnabled === false;
  const unavailable = keyless || voiceEnabled === null || (busy && !recording);

  const onClick = () => {
    if (unavailable) return;
    if (recording) stop();
    else {
      onRecordingStart();
      void start();
    }
  };

  let status = MIC_IDLE;
  if (keyless) status = S_NO_KEY;
  else if (voiceEnabled === null) status = "";
  else if (recording) status = MIC_RECORDING;
  else if (busy) status = MIC_SENDING;

  const label = recording ? MIC_LABEL_RECORDING : MIC_LABEL_IDLE;

  return (
    <div className="dock">
      <div className="dock__inner">
        <button
          type="button"
          className={`mic${recording ? " mic--recording" : ""}`}
          aria-label={keyless ? `${label}. ${S_NO_KEY}` : label}
          aria-disabled={unavailable}
          aria-describedby="mic-status"
          onClick={onClick}
        >
          <Icon name={recording ? "stop" : "mic"} size={36} />
        </button>
        <div className="dock__status" id="mic-status">
          {recording && (
            <span className="dock__timer" role="timer">
              {clock(seconds)} / {clock(MAX_SECONDS)}
            </span>
          )}
          <span className={keyless ? "dock__note" : undefined}>{status}</span>
        </div>
      </div>
    </div>
  );
}

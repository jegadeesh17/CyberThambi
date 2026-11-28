import { S_CHECK, S_CHECK_AGAIN, S_HEARD, S_TYPE_HERE, CHECKING } from "../texts";

export const MAX_CHARS = 2000;

interface Props {
  text: string;
  onTextChange: (text: string) => void;
  /** The box holds text from a voice check, so it is labelled "What I heard". */
  heardFromVoice: boolean;
  /** A verdict is on screen, so the button re-runs the check. */
  hasResult: boolean;
  checking: boolean;
  disabled: boolean;
  onCheck: () => void;
}

export function CheckBox({
  text,
  onTextChange,
  heardFromVoice,
  hasResult,
  checking,
  disabled,
  onCheck,
}: Props) {
  const blank = text.trim() === "";
  return (
    <div className="input">
      <label htmlFor="check-text" className="input__label">
        {heardFromVoice ? S_HEARD : S_TYPE_HERE}
      </label>
      <textarea
        id="check-text"
        className="input__box"
        value={text}
        rows={5}
        maxLength={MAX_CHARS}
        onChange={(event) => onTextChange(event.target.value)}
      />
      <button
        type="button"
        className="btn btn--primary btn--block"
        disabled={disabled || blank}
        onClick={onCheck}
      >
        {checking ? CHECKING : hasResult ? S_CHECK_AGAIN : S_CHECK}
      </button>
    </div>
  );
}

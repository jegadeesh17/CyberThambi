import { forwardRef, useEffect } from "react";
import type { Verdict } from "../api/types";
import { playBase64 } from "../lib/audio";
import type { Family } from "../lib/storage";
import { ADVICE_HEADING, LEVEL_WORD, REPLAY, REPLAY_LOADING, S_REPORT, SIGNS_HEADING } from "../texts";
import { CallButtons } from "./CallButtons";
import { Icon } from "./Icon";

interface Props {
  verdict: Verdict;
  /** Base64 WAV of the spoken verdict, or null when there is none. */
  audio: string | null;
  /** The spoken verdict is being fetched after the text was shown. */
  audioLoading: boolean;
  family: Family | null;
  onSetupFamily: () => void;
}

export const VerdictCard = forwardRef<HTMLElement, Props>(function VerdictCard(
  { verdict, audio, audioLoading, family, onSetupFamily },
  ref,
) {
  // The text is already in the DOM when this effect runs, so the written
  // verdict always comes first and the voice follows, once per arrival.
  useEffect(() => {
    if (audio) void playBase64(audio);
  }, [audio]);

  return (
    <article
      ref={ref}
      className={`verdict verdict--${verdict.level}`}
      aria-labelledby="verdict-level"
      tabIndex={-1}
    >
      <header className="verdict__banner">
        <Icon name={verdict.level} size={36} />
        <h2 id="verdict-level" className="verdict__level">
          {LEVEL_WORD[verdict.level]}
        </h2>
      </header>

      <div className="verdict__body">
        <p className="verdict__headline">{verdict.headline_ta}</p>

        {audio && (
          <button type="button" className="btn btn--ghost" onClick={() => void playBase64(audio)}>
            <Icon name="speaker" />
            {REPLAY}
          </button>
        )}
        {!audio && audioLoading && (
          <p className="verdict__loading">
            <Icon name="speaker" />
            {REPLAY_LOADING}
          </p>
        )}

        <CallButtons family={family} onSetupFamily={onSetupFamily} />

        {verdict.signs.length > 0 && (
          <section className="verdict__section">
            <h3>{SIGNS_HEADING}</h3>
            <ul className="chips">
              {verdict.signs.map((sign) => (
                <li key={sign} className="chip">
                  {sign}
                </li>
              ))}
            </ul>
          </section>
        )}

        <section className="verdict__section">
          <h3>{ADVICE_HEADING}</h3>
          <ol className="advice">
            {verdict.advice_ta.map((line) => (
              <li key={line}>{line}</li>
            ))}
          </ol>
        </section>

        <a
          className="verdict__report"
          href="https://cybercrime.gov.in"
          target="_blank"
          rel="noopener noreferrer"
        >
          {S_REPORT}
          <Icon name="external" size={20} />
        </a>
      </div>
    </article>
  );
});

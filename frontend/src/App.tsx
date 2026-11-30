import { useCallback, useEffect, useRef, useState } from "react";
import { useApi } from "./api/ApiProvider";
import type { CheckResult, NoticeCode } from "./api/types";
import { CheckBox } from "./components/CheckBox";
import { ConsentNotice } from "./components/ConsentNotice";
import { Examples, type Sample } from "./components/Examples";
import { FamilySetup } from "./components/FamilySetup";
import { MicButton } from "./components/MicButton";
import { NoticeBanner } from "./components/NoticeBanner";
import { VerdictCard } from "./components/VerdictCard";
import { Icon } from "./components/Icon";
import { stopAudio } from "./lib/audio";
import { hasConsent, loadFamily, saveConsent, type Family } from "./lib/storage";
import { APP_NAME, FAMILY_EDIT_PREFIX, INTRO, S_SET_FAMILY, type LocalNotice } from "./texts";

type Phase = "idle" | "recording" | "checking" | "result";
type Notice = NoticeCode | LocalNotice;

export function App() {
  const api = useApi();

  // `?demo=off` hides the examples row; it is read once, when the screen loads.
  const [demoOff] = useState(
    () => new URLSearchParams(window.location.search).get("demo") === "off",
  );

  const [voiceEnabled, setVoiceEnabled] = useState<boolean | null>(null);
  // Spoken verdicts are off until the server says otherwise.
  const [speakEnabled, setSpeakEnabled] = useState(false);
  const [phase, setPhase] = useState<Phase>("idle");
  const [text, setText] = useState("");
  const [heardFromVoice, setHeardFromVoice] = useState(false);
  const [result, setResult] = useState<CheckResult | null>(null);
  const [checkId, setCheckId] = useState(0);
  const [audio, setAudio] = useState<string | null>(null);
  const [audioLoading, setAudioLoading] = useState(false);
  const [notice, setNotice] = useState<Notice | null>(null);

  const [consentOpen, setConsentOpen] = useState(() => !hasConsent());
  const [family, setFamily] = useState<Family | null>(() => loadFamily());
  const [setupOpen, setSetupOpen] = useState(false);

  // A request counter drops responses that arrive after a newer request began.
  const latest = useRef(0);
  const verdictRef = useRef<HTMLElement>(null);

  useEffect(() => {
    let active = true;
    api.getConfig().then((config) => {
      if (!active) return;
      setVoiceEnabled(config.voice_enabled);
      setSpeakEnabled(config.speak_enabled === true);
    });
    return () => {
      active = false;
    };
  }, [api]);

  const showResult = useCallback(
    async (res: CheckResult, requestId: number, fromVoice: boolean) => {
      if (res.verdict) {
        setResult(res);
        setText(res.heard);
        setHeardFromVoice(fromVoice);
        setCheckId(requestId);
        setAudio(speakEnabled ? res.audio_base64 : null);
      } else {
        setResult(null);
        setAudio(null);
        if (res.heard) setText(res.heard);
      }
      setNotice(res.notice);
      setPhase(res.verdict ? "result" : "idle");

      // Text first. When the response carries no audio, ask for it afterwards.
      const needsSpeech =
        res.verdict !== null &&
        speakEnabled &&
        res.audio_base64 === null &&
        voiceEnabled === true &&
        res.notice !== "voice_down" &&
        res.notice !== "no_key";
      if (!needsSpeech || !res.verdict) return;

      setAudioLoading(true);
      const spoken = await api.speak(res.verdict.spoken_ta);
      if (latest.current !== requestId) return;
      setAudioLoading(false);
      if (spoken.audio_base64) setAudio(spoken.audio_base64);
      else setNotice((current) => current ?? spoken.notice ?? "voice_down");
    },
    [api, voiceEnabled, speakEnabled],
  );

  const begin = () => {
    latest.current += 1;
    stopAudio();
    setAudioLoading(false);
    return latest.current;
  };

  const runTextCheck = async (value: string, fromVoice: boolean) => {
    const requestId = begin();
    setPhase("checking");
    setNotice(null);
    const res = await api.checkText(value.trim());
    if (latest.current !== requestId) return;
    await showResult(res, requestId, fromVoice);
  };

  const onRecordingStart = () => {
    begin();
    setNotice(null);
    setPhase("recording");
  };

  const settleAfterLocalNotice = (code: Notice) => {
    setNotice(code);
    setPhase(result ? "result" : "idle");
  };

  const onRecorded = async (blob: Blob) => {
    const requestId = begin();
    setPhase("checking");
    setNotice(null);
    const res = await api.checkAudio(blob);
    if (latest.current !== requestId) return;
    await showResult(res, requestId, true);
  };

  const onPickSample = (sample: Sample) => {
    setText(sample.text);
    setHeardFromVoice(false);
    void runTextCheck(sample.text, false);
  };

  // Bring a fresh verdict into view.
  useEffect(() => {
    if (checkId === 0) return;
    verdictRef.current?.scrollIntoView?.({ block: "start" });
  }, [checkId]);

  const modalOpen = consentOpen || setupOpen;
  const checking = phase === "checking";
  const busy = checking || phase === "recording";

  const acceptConsent = () => {
    saveConsent();
    setConsentOpen(false);
  };

  return (
    <>
      <div
        className={voiceEnabled === false ? "shell shell--keyless" : "shell"}
        inert={modalOpen}
      >
        <header className="header">
          <h1 className="header__brand">{APP_NAME}</h1>
          <button type="button" className="header__family" onClick={() => setSetupOpen(true)}>
            <Icon name="family" size={24} />
            <span>{family ? `${FAMILY_EDIT_PREFIX}: ${family.name}` : S_SET_FAMILY}</span>
          </button>
        </header>

        <main className="main">
          {/* The intro invites speaking, which a keyless server cannot do. */}
          {result === null && voiceEnabled !== false && <p className="intro">{INTRO}</p>}

          <CheckBox
            text={text}
            onTextChange={setText}
            heardFromVoice={heardFromVoice}
            hasResult={result !== null}
            checking={checking}
            disabled={busy}
            onCheck={() => void runTextCheck(text, heardFromVoice)}
          />

          {!demoOff && <Examples disabled={busy} onPick={onPickSample} />}

          {notice && <NoticeBanner notice={notice} />}

          {result?.verdict && (
            <VerdictCard
              key={checkId}
              ref={verdictRef}
              verdict={result.verdict}
              audio={audio}
              audioLoading={audioLoading}
              family={family}
              onSetupFamily={() => setSetupOpen(true)}
            />
          )}
        </main>

        <MicButton
          voiceEnabled={voiceEnabled}
          busy={busy}
          onRecordingStart={onRecordingStart}
          onRecorded={(blob) => void onRecorded(blob)}
          onTooShort={() => settleAfterLocalNotice("cant_hear")}
          onMicDenied={() => settleAfterLocalNotice("mic_denied")}
        />
      </div>

      {consentOpen && <ConsentNotice onAccept={acceptConsent} />}
      {setupOpen && (
        <FamilySetup
          initial={family}
          onClose={() => setSetupOpen(false)}
          onSaved={(saved) => {
            setFamily(saved);
            setSetupOpen(false);
          }}
        />
      )}
    </>
  );
}

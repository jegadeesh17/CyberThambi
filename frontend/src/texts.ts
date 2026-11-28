// Screen and notice strings.
//
// DRAFT TAMIL: every Tamil string below is a working draft that awaits the
// project owner's native Tamil review. The English meaning sits beside each
// string for the reviewer. Tests import these constants instead of repeating
// the wording, so edits here do not break them.

import type { Level, NoticeCode } from "./api/types";

export const APP_NAME = "சைபர் தம்பி";

export const INTRO = "ஏதாவது அழைப்பு அல்லது செய்தி கவலை தந்ததா? பேசிச் சொல்லுங்கள், அல்லது கீழே ஒட்டுங்கள்."; // Did a call or message worry you? Say it aloud, or paste it below.

// Spec ids S-*
export const S_CONSENT = "உங்கள் குரல் சரிபார்க்க எழுத்தாக மாற்றப்படும். உங்கள் குரலையும் வார்த்தைகளையும் நாங்கள் சேமிப்பதில்லை."; // Your voice is turned into text to check it. We do not keep your voice or your words.
export const S_OK = "சரி"; // OK
export const S_NO_KEY = "குரலுக்கு Sarvam சாவி வேண்டும் (அமைக்கப்படவில்லை). தட்டச்சு செய்யுங்கள்."; // Voice needs a Sarvam key (not set). Type instead.
export const S_CANT_HEAR = "எனக்குக் கேட்கவில்லை. மீண்டும் பேசுங்கள் அல்லது தட்டச்சு செய்யுங்கள்."; // I couldn't hear. Please speak again or type.
export const S_MORE_DETAIL = "கொஞ்சம் விவரமாகச் சொல்லுங்கள்: யார் தொடர்பு கொண்டார்கள், என்ன கேட்டார்கள்?"; // Please tell a little more: who contacted you and what did they ask for?
export const S_VOICE_DOWN = "குரல் இப்போது வேலை செய்யவில்லை. தட்டச்சு செய்யுங்கள்."; // Voice is not working now. Please type.
export const S_ERROR = "ஏதோ தவறு நடந்தது. சிறிது நேரம் கழித்து மீண்டும் முயற்சி செய்யுங்கள்."; // Something went wrong. Please try again in a moment.
export const S_MIC_DENIED = "மைக்ரோஃபோன் அனுமதி கிடைக்கவில்லை. உலாவியில் அனுமதி கொடுங்கள், அல்லது தட்டச்சு செய்யுங்கள்."; // Microphone permission was not given. Allow it in the browser, or type.
export const S_CALL_FAMILY = "குடும்பத்தினரை அழையுங்கள்"; // Call family
export const S_CALL_1930 = "1930 அழையுங்கள்"; // Call 1930
export const S_REPORT = "cybercrime.gov.in-ல் புகார் செய்யுங்கள்"; // Report at cybercrime.gov.in
export const S_SET_FAMILY = "குடும்ப எண்ணை அமைக்கவும்"; // Set family number
export const S_HEARD = "நான் கேட்டது"; // What I heard
export const S_TYPE_HERE = "இங்கே தட்டச்சு செய்யுங்கள் அல்லது ஒட்டுங்கள்"; // Type or paste here
export const S_CHECK = "சரிபார்"; // Check
export const S_CHECK_AGAIN = "மீண்டும் சரிபார்"; // Check again
export const S_EXAMPLES = "எடுத்துக்காட்டு முயற்சி செய்யுங்கள்"; // Try an example

// Verdict card
export const LEVEL_WORD: Record<Level, string> = {
  danger: "ஆபத்து", // Danger
  suspicious: "சந்தேகம்", // Suspicious
  not_sure: "உறுதியாகத் தெரியவில்லை", // Not sure
};
export const SIGNS_HEADING = "கவனிக்க வேண்டியவை"; // What to watch for
export const ADVICE_HEADING = "இப்போது என்ன செய்யலாம்"; // What to do now
export const REPLAY = "மீண்டும் கேளுங்கள்"; // Listen again
export const REPLAY_LOADING = "குரல் தயாராகிறது…"; // Getting the voice ready…

// Microphone dock
export const MIC_IDLE = "பேசுவதற்குத் தட்டுங்கள்"; // Tap to speak
export const MIC_RECORDING = "முடிந்ததும் தட்டுங்கள்"; // Tap when you are done
export const MIC_SENDING = "சரிபார்க்கிறேன்…"; // Checking…
export const MIC_LABEL_IDLE = "பேசு"; // Speak (accessible name)
export const MIC_LABEL_RECORDING = "பதிவை நிறுத்து"; // Stop recording (accessible name)
export const CHECKING = "சரிபார்க்கிறேன்…"; // Checking…

// Family sheet
export const FAMILY_TITLE = "குடும்ப எண்"; // Family number
export const FAMILY_HELP = "இந்த எண் இந்த போனில் மட்டுமே சேமிக்கப்படும். எங்கும் அனுப்பப்படாது."; // This number is kept only on this phone. It is never sent anywhere.
export const FAMILY_NAME = "பெயர்"; // Name
export const FAMILY_NUMBER = "மொபைல் எண்"; // Mobile number
export const FAMILY_NUMBER_HINT = "எடுத்துக்காட்டு: 98765 43210"; // Example: 98765 43210
export const FAMILY_SAVE = "சேமி"; // Save
export const FAMILY_CLOSE = "மூடு"; // Close
export const FAMILY_NAME_ERROR = "பெயரை உள்ளிடுங்கள்."; // Enter a name.
export const FAMILY_NUMBER_ERROR = "10 இலக்க மொபைல் எண்ணை உள்ளிடுங்கள். 6, 7, 8 அல்லது 9-ல் தொடங்க வேண்டும்."; // Enter a 10-digit mobile number. It must start with 6, 7, 8 or 9.
export const FAMILY_STORE_ERROR = "இந்த உலாவியில் சேமிக்க முடியவில்லை."; // Could not save in this browser.
export const FAMILY_SETUP_FIRST = "முதலில் எண்ணை அமைக்கவும்"; // Set the number first
export const FAMILY_EDIT_PREFIX = "குடும்பம்"; // Family (shown as "Family: Name")

export const NOTICE_TEXT: Record<NoticeCode, string> = {
  no_key: S_NO_KEY,
  cant_hear: S_CANT_HEAR,
  more_detail: S_MORE_DETAIL,
  voice_down: S_VOICE_DOWN,
  error: S_ERROR,
};

/** Notices raised only inside the browser. */
export type LocalNotice = "mic_denied";
export const LOCAL_NOTICE_TEXT: Record<LocalNotice, string> = {
  mic_denied: S_MIC_DENIED,
};

export function noticeText(code: NoticeCode | LocalNotice | string): string {
  if (code in LOCAL_NOTICE_TEXT) return LOCAL_NOTICE_TEXT[code as LocalNotice];
  if (code in NOTICE_TEXT) return NOTICE_TEXT[code as NoticeCode];
  return S_ERROR; // an unknown code is shown as the generic error
}

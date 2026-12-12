# Draft Tamil wording, awaiting the project owner's native review.

SIGNS: dict[str, str] = {
    "ASK_PAY": "பணம் அனுப்பக் கேட்டல்",
    "ASK_OTP": "OTP / PIN கேட்டல்",
    "ASK_INSTALL": "ஆப் (App / APK) நிறுவக் கேட்டல்",
    "ASK_REMOTE_APP": "திரை பகிரும் ஆப் (AnyDesk / TeamViewer)",
    "ASK_LINK": "லிங்க் கிளிக் செய்யக் கேட்டல்",
    "ASK_ID_DETAILS": "வங்கி / ஆதார் விவரம் கேட்டல்",
    "PRETEXT_POLICE": "போலீஸ் / CBI / பார்சல் மிரட்டல்",
    "PRETEXT_DIGITAL_ARREST": "டிஜிட்டல் கைது மிரட்டல்",
    "PRETEXT_EB": "மின் கட்டணம் (EB) துண்டிப்பு மிரட்டல்",
    "PRETEXT_BANK_KYC": "வங்கி KYC / கணக்கு முடக்கம்",
    "PRETEXT_PRIZE": "பரிசு / லாட்டரி ஆசை வார்த்தை",
    "PRETEXT_JOB": "பகுதி நேர வேலை / டெபாசிட்",
    "PRETEXT_TRADING": "டிரேடிங் / இரட்டிப்பு பண ஆசை",
    "PRETEXT_REFUND": "தவறாக அனுப்பிய பணம் திருப்பக் கேட்டல்",
    "PRETEXT_CHALLAN": "போக்குவரத்து சலான் (Challan) மிரட்டல்",
    "PRETEXT_RECOVERY": "இழந்த பணத்தை மீட்டுத் தருவதாக ஆசை",
    "PRESSURE_URGENT": "உடனடி அவசர அழுத்தம்",
    "PRESSURE_STAY_ON_CALL": "போனை கட் பண்ண விடாமல் தடுத்தல்",
    "PRESSURE_SECRET": "யாரிடமும் சொல்லாதே என மிரட்டல்",
    "PRESSURE_THREAT": "கைது / கணக்கு முடக்க மிரட்டல்",
    "BANK_NOTICE": "உங்கள் வங்கியிலிருந்து வரும் தானியங்கி செய்தி போலத் தெரிகிறது",
}

HEADLINES: dict[str, str] = {
    "danger": "கவனம்! இது மோசடியாக இருக்க அதிக வாய்ப்பு உள்ளது.",
    "suspicious": "சந்தேகம் உள்ளது. சற்று கவனமாக இருங்கள்.",
    "not_sure": "உறுதியாகத் தெரியவில்லை. எச்சரிக்கையாக இருங்கள்.",
}

ADVICE_CORE: tuple[str, ...] = ("பணம் அனுப்பாதீர்கள். OTP சொல்லாதீர்கள். எந்த ஆப்பும் நிறுவாதீர்கள்.",)

# One line for each thing a message asked for, in the order of scam_rules.CUES.
ADVICE_BY_RULE: dict[str, str] = {
    "ASK_PAY": "சிறிய தொகையாக இருந்தாலும் பணம் அனுப்பாதீர்கள்.",
    "ASK_OTP": "உங்கள் OTP, PIN அல்லது கடவுச்சொல்லை யாரிடமும் சொல்லாதீர்கள்.",
    "ASK_INSTALL": "அவர்கள் சொல்லும் எந்த ஆப்பையும் நிறுவாதீர்கள்.",
    "ASK_REMOTE_APP": "AnyDesk போன்ற திரை பகிரும் ஆப்களை நிறுவாதீர்கள். உங்கள் திரையை யாருடனும் பகிராதீர்கள்.",
    "ASK_LINK": "அந்த லிங்கைத் திறக்காதீர்கள். அந்தச் செய்தியை அழித்துவிடுங்கள்.",
    "ASK_ID_DETAILS": "உங்கள் ஆதார், PAN அல்லது வங்கி விவரங்களை யாருடனும் பகிராதீர்கள்.",
    "BANK_NOTICE": (
        "இந்தப் பணப் பரிவர்த்தனையை நீங்கள் செய்யவில்லை என்றால், அல்லது இந்த OTP-ஐ நீங்கள் "
        "கேட்கவில்லை என்றால், செய்தியில் உள்ள எண்ணை அல்ல, உங்கள் கார்டின் பின்புறம் அல்லது "
        "பாஸ்புக்கில் உள்ள எண்ணை அழையுங்கள்."
    ),
}

# Added after the specific lines when no money was asked: the usual next move of the same scam.
NEXT_STEP_LINE = "அடுத்து பணம், OTP அல்லது ஆப் கேட்டாலும் அதைச் செய்யாதீர்கள்."

NOT_SURE_LINE = "யாராவது பணம், OTP அல்லது ஆப் நிறுவச் சொன்னால், உடனே நிறுத்திவிட்டு குடும்பத்தினரிடம் கேளுங்கள்."

CALL_FAMILY_LINE = "உடனே குடும்பத்தினருக்கு போன் செய்து கேளுங்கள்."

CALL_1930_LINE = "உதவிக்கு 1930 எண்ணுக்கு அழைக்கவும்."

SPOKEN_SIGNS_PREFIX = "கண்டறியப்பட்ட அறிகுறிகள்: "
SPOKEN_SIGNS_SEP = ", "
SPOKEN_PART_SEP = " "
SPOKEN_SIGNS_SUFFIX = "."

WA_LEVEL_ICONS: dict[str, str] = {
    "danger": "🔴",
    "suspicious": "🟠",
    "not_sure": "⚪",
}
WA_LEVEL_LABELS: dict[str, str] = {
    "danger": "ஆபத்து",
    "suspicious": "சந்தேகம்",
    "not_sure": "உறுதியாகத் தெரியவில்லை",
}
WA_HEARD_PREFIX = "நான் கேட்டது:"
WA_HEARD_FIX_HINT = (
    "நான் தவறாகக் கேட்டிருந்தால், மீண்டும் ஒரு குரல் செய்தி அனுப்புங்கள் அல்லது செய்தியை டைப் செய்து அனுப்புங்கள்."
)
WA_ALREADY_PAID = (
    "நீங்கள் ஏற்கனவே பணம் அனுப்பியிருந்தால், உடனே இதைச் செய்யுங்கள்:\n"
    "1. இப்போதே 1930 எண்ணுக்கு அழையுங்கள்.\n"
    "2. உங்கள் வங்கியை அழைத்து, அந்தக் கணக்கு அல்லது பரிவர்த்தனையை முடக்கச் சொல்லுங்கள்.\n"
    "3. cybercrime.gov.in இணையதளத்தில் புகார் அளியுங்கள்."
)
WA_SIGNS_TITLE = "கண்டறியப்பட்ட அறிகுறிகள்:"
WA_ADVICE_TITLE = "செய்ய வேண்டியவை:"
WA_CALL_1930_LINE = "உதவிக்கு 1930 (சைபர் கிரைம் உதவி எண்) எண்ணுக்கு அழைக்கவும்."
WA_REPORT_LINE = "புகார் அளிக்க: https://cybercrime.gov.in"
WA_FORWARD_LINE = "இந்தச் செய்தியை உடனே உங்கள் மகன் அல்லது மகளுக்கு ஃபார்வர்ட் (Forward) செய்யுங்கள்."
# Second message after a danger verdict, written for the person's son or daughter to read.
# It names at most two warning signs and never repeats what the person said.
WA_FAMILY_CARD_TEMPLATE = (
    "⚠️ சைபர் தம்பி: எனக்கு மோசடி போலத் தெரியும் ஒரு அழைப்பு வந்தது. "
    "அறிகுறிகள்: {signs}. தயவுசெய்து இப்போதே எனக்கு அழையுங்கள்."
)
WA_FAMILY_CARD_NO_SIGNS = (
    "⚠️ சைபர் தம்பி: எனக்கு மோசடி போலத் தெரியும் ஒரு அழைப்பு வந்தது. தயவுசெய்து இப்போதே எனக்கு அழையுங்கள்."
)
WA_FAMILY_CARD_SIGNS_JOINER = " மற்றும் "
WA_PRIVACY_LINE = "நாங்கள் உங்கள் குரலையோ வார்த்தைகளையோ சேமித்து வைப்பதில்லை."
WA_MORE_DETAIL = "தயவுசெய்து இன்னும் சிறிது விவரம் சொல்லுங்கள்: யார் தொடர்பு கொண்டார்கள், என்ன கேட்டார்கள்?"
WA_CANT_HEAR = (
    "என்னால் சரியாகக் கேட்க முடியவில்லை. தயவுசெய்து குரல் செய்தியை மீண்டும் அனுப்புங்கள், "
    "அல்லது செய்தியை டைப் செய்யுங்கள்.\n\n"
    "I could not hear that clearly. Please send the voice note again, or type the message."
)
WA_VOICE_DOWN = (
    "அந்தக் குரல் செய்தியை என்னால் கையாள முடியவில்லை. "
    "தயவுசெய்து 30 வினாடிகளுக்குள் சிறிய குரல் செய்தியாக அனுப்புங்கள், "
    "அல்லது செய்தியை டைப் செய்யுங்கள் அல்லது ஃபார்வர்ட் செய்யுங்கள்.\n\n"
    "I could not handle that voice note. Please send a short voice note (under 30 seconds), "
    "or type the message, or forward it."
)
WA_UNSUPPORTED = (
    "தயவுசெய்து ஒரு குரல் செய்தி அனுப்புங்கள், அல்லது உங்களுக்கு வந்த செய்தியை ஃபார்வர்ட் செய்யுங்கள்.\n\n"
    "Please send a voice note, or forward the message you received."
)
WA_MEDIA_TYPE_IT = (
    "புகைப்படங்களையோ கோப்புகளையோ என்னால் இன்னும் படிக்க முடியாது. "
    "தயவுசெய்து செய்தியை டைப் செய்யுங்கள், அல்லது அதில் என்ன இருக்கிறது என்பதைக் குரல் செய்தியாகச் சொல்லுங்கள்.\n\n"
    "I cannot read photos or files yet. Please type the message, "
    "or say what it says in a voice note."
)
# Sent when the message is in a language other than Tamil or English.
WA_LANG_UNSUPPORTED = (
    "இப்போதைக்கு எனக்குத் தமிழும் ஆங்கிலமும் மட்டுமே புரியும். "
    "தயவுசெய்து செய்தியைத் தமிழிலோ ஆங்கிலத்திலோ அனுப்புங்கள். மேலும் மொழிகள் விரைவில் வரும்.\n\n"
    "For now I understand Tamil and English. Please send the message in Tamil or English. "
    "More languages are coming."
)
WA_WELCOME = (
    "வணக்கம்! நான் சைபர் தம்பி. உங்களுக்கு வந்த அழைப்போ செய்தியோ மோசடியா என்று பார்க்க உதவுவேன். "
    "யார் அழைத்தார்கள், என்ன கேட்டார்கள் என்பதை ஒரு குரல் செய்தியாகச் சொல்லுங்கள்.\n\n"
    "I am Cyber Thambi: send me a voice note telling me who called and what they asked for."
)
WA_OFF_TOPIC = (
    "இதில் அழைப்போ செய்தியோ எதுவும் எனக்குத் தெரியவில்லை. "
    "யார் உங்களைத் தொடர்பு கொண்டார்கள், என்ன கேட்டார்கள் என்று சொல்லுங்கள். "
    'எடுத்துக்காட்டு: "வங்கியிலிருந்து போன் செய்து OTP கேட்டார்கள்".'
)

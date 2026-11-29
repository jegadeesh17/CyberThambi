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
}

HEADLINES: dict[str, str] = {
    "danger": "கவனம்! இது மோசடியாக இருக்க அதிக வாய்ப்பு உள்ளது.",
    "suspicious": "சந்தேகம் உள்ளது. சற்று கவனமாக இருங்கள்.",
    "not_sure": "உறுதியாகத் தெரியவில்லை. எச்சரிக்கையாக இருங்கள்.",
}

ADVICE_CORE: tuple[str, ...] = (
    "பணம் அனுப்பாதீர்கள். OTP சொல்லாதீர்கள். எந்த ஆப்பும் நிறுவாதீர்கள்.",
)

NOT_SURE_LINE = (
    "யாராவது பணம், OTP அல்லது ஆப் நிறுவச் சொன்னால், "
    "உடனே நிறுத்திவிட்டு குடும்பத்தினரிடம் கேளுங்கள்."
)

CALL_FAMILY_LINE = "உடனே குடும்பத்தினருக்கு போன் செய்து கேளுங்கள்."

CALL_1930_LINE = "உதவிக்கு 1930 எண்ணுக்கு அழைக்கவும்."

SPOKEN_SIGNS_PREFIX = "கண்டறியப்பட்ட அறிகுறிகள்: "
SPOKEN_SIGNS_SEP = ", "
SPOKEN_PART_SEP = " "
SPOKEN_SIGNS_SUFFIX = "."

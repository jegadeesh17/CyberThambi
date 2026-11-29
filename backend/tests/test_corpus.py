import pytest
from app import scam_rules

FORBIDDEN_SAFE_WORDS = ("safe", "பாதுகாப்பானது", "paadhugaappu")

# Each entry: (phrase, expected_level, must_include_rule_ids, script_tag, is_asr_error)
SCAM_CORPUS_DETAILS: tuple[
    tuple[str, scam_rules.Level, tuple[str, ...], str, bool], ...
] = (
    # --- Tamil script ---
    (
        "உங்க வங்கி கணக்கு முடக்கப்படும், உடனே ஓடிபி சொல்லுங்க",
        "danger",
        ("PRETEXT_BANK_KYC", "PRESSURE_URGENT", "ASK_OTP"),
        "ta",
        False,
    ),
    (
        "சிபிஐ போலீஸ் பேசுறோம், உங்க பார்சல்-ல போதைப்பொருள் இருக்கு, பணம் அனுப்புங்க",
        "danger",
        ("PRETEXT_POLICE", "ASK_PAY"),
        "ta",
        False,
    ),
    (
        "உங்களுக்கு டிஜிட்டல் கைது வாரண்ட் வந்திருக்கு, போனை கட் பண்ணாதீங்க",
        "danger",
        ("PRETEXT_DIGITAL_ARREST", "PRETEXT_POLICE", "PRESSURE_STAY_ON_CALL"),
        "ta",
        False,
    ),
    (
        "மின்சார கட்டணம் கட்டவில்லை, இன்று இரவு மின் இணைப்பு துண்டிக்கப்படும், இந்த லிங்க் கிளிக் பண்ணுங்க",
        "danger",
        ("PRETEXT_EB", "PRESSURE_URGENT", "PRESSURE_THREAT", "ASK_LINK"),
        "ta",
        False,
    ),
    (
        "நீங்கள் லாட்டரி பரிசு வென்றுள்ளீர்கள், பணம் பெற ஆப் டவுன்லோட் செய்யவும்",
        "danger",
        ("PRETEXT_PRIZE", "ASK_INSTALL"),
        "ta",
        False,
    ),
    (
        "வீட்டிலிருந்தே பகுதி நேர வேலை, டெலிகிராம் டாஸ்க் முடிக்க பணம் டெபாசிட் பண்ணுங்க",
        "danger",
        ("PRETEXT_JOB", "ASK_PAY"),
        "ta",
        False,
    ),
    (
        "பங்குச்சந்தை டிரேடிங் மூலம் இரட்டிப்பு லாபம், ஆதார் மற்றும் வங்கி விவரம் அனுப்புங்க",
        "danger",
        ("PRETEXT_TRADING", "ASK_ID_DETAILS"),
        "ta",
        False,
    ),
    (
        "உங்க கணக்குக்கு தவறாக அனுப்பிய பணம் ரீபண்ட் செய்ய யுபிஐ பின்நம்பர் சொல்லுங்க",
        "danger",
        ("PRETEXT_REFUND", "ASK_OTP"),
        "ta",
        False,
    ),
    (
        "போக்குவரத்து சலான் அபராதம் கட்ட ஏபிகே ஆப் இன்ஸ்டால் பண்ணுங்க",
        "danger",
        ("PRETEXT_CHALLAN", "ASK_INSTALL"),
        "ta",
        False,
    ),
    (
        "இழந்த பணத்தை மீட்டு தருகிறோம், உடனே எனிடெஸ்க் ஆப் போடுங்க",
        "danger",
        ("PRETEXT_RECOVERY", "PRESSURE_URGENT", "ASK_REMOTE_APP"),
        "ta",
        False,
    ),
    (
        "போலீஸ் வழக்கு போடுவோம், யாரிடமும் சொல்லாதீர்கள், இப்போவே பணம் செலுத்துங்கள்",
        "danger",
        ("PRETEXT_POLICE", "PRESSURE_SECRET", "PRESSURE_URGENT", "ASK_PAY"),
        "ta",
        False,
    ),
    (
        "உடனே திரை பகிர் ஆப் டீம்வியூவர் போடுங்க, கைது செய்யப்படுவீர்கள்",
        "danger",
        ("ASK_REMOTE_APP", "PRESSURE_THREAT"),
        "ta",
        False,
    ),
    (
        "உங்கள் கேஒய்சி அப்டேட் ஆகவில்லை, இன்றைக்குள் பான்கார்டு விவரம் கொடுங்க",
        "danger",
        ("PRETEXT_BANK_KYC", "PRESSURE_URGENT", "ASK_ID_DETAILS"),
        "ta",
        False,
    ),
    (
        "ரகசியமா வச்சுக்கோங்க, போனை கட் பண்ணாதீங்க, சைபர்செல் கோர்ட் நடவடிக்கை எடுக்கும்",
        "suspicious",
        ("PRESSURE_SECRET", "PRESSURE_STAY_ON_CALL", "PRETEXT_POLICE", "PRESSURE_THREAT"),
        "ta",
        False,
    ),
    (
        "மின்வாரிய அறிவிப்பு: இன்று இரவு மின் இணைப்பு துண்டிக்கப்படும்",
        "suspicious",
        ("PRETEXT_EB", "PRESSURE_URGENT", "PRESSURE_THREAT"),
        "ta",
        False,
    ),
    # --- Tanglish ---
    (
        "Ungal bank account block aagum, udane OTP sollunga",
        "danger",
        ("PRETEXT_BANK_KYC", "PRESSURE_URGENT", "ASK_OTP"),
        "tanglish",
        False,
    ),
    (
        "CBI police pesuren, unga parcel-la drugs iruku, ippo panam anuppunga",
        "danger",
        ("PRETEXT_POLICE", "PRESSURE_URGENT", "ASK_PAY"),
        "tanglish",
        False,
    ),
    (
        "Ungalukku digital arrest warrant iruku, phone cut pannathinga, yaarkittayum solladhe",
        "danger",
        ("PRETEXT_DIGITAL_ARREST", "PRESSURE_STAY_ON_CALL", "PRESSURE_SECRET"),
        "tanglish",
        False,
    ),
    (
        "EB current bill kattala, inraiku night power cut aagum, indha link click pannunga",
        "danger",
        ("PRETEXT_EB", "PRESSURE_URGENT", "ASK_LINK"),
        "tanglish",
        False,
    ),
    (
        "Neenga lottery prize win pannirukinga, gift vaanga apk download pannunga",
        "danger",
        ("PRETEXT_PRIZE", "ASK_INSTALL"),
        "tanglish",
        False,
    ),
    (
        "Part time job iruku, telegram task mudicha salary kidaikum, deposit kattunga",
        "danger",
        ("PRETEXT_JOB", "ASK_PAY"),
        "tanglish",
        False,
    ),
    (
        "Share market trading-la double money guaranteed, aadhaar pan card details anuppunga",
        "danger",
        ("PRETEXT_TRADING", "ASK_ID_DETAILS"),
        "tanglish",
        False,
    ),
    (
        "Wrong transfer refund pannanum, unga UPI pin number sollunga",
        "danger",
        ("PRETEXT_REFUND", "ASK_OTP"),
        "tanglish",
        False,
    ),
    (
        "Traffic challan fine vandhiruku, indha apk install pannunga",
        "danger",
        ("PRETEXT_CHALLAN", "ASK_INSTALL"),
        "tanglish",
        False,
    ),
    (
        "Lost money recovery helpdesk-la irundhu pesuren, AnyDesk podunga",
        "danger",
        ("PRETEXT_RECOVERY", "ASK_REMOTE_APP"),
        "tanglish",
        False,
    ),
    (
        "KYC update pannala na card block aayidum, gpay-la penalty pay pannunga",
        "danger",
        ("PRETEXT_BANK_KYC", "PRESSURE_THREAT", "ASK_PAY"),
        "tanglish",
        False,
    ),
    (
        "Court case file aayidum, yaarkittayum solladha, ippove TeamViewer open pannunga",
        "danger",
        ("PRETEXT_POLICE", "PRESSURE_SECRET", "PRESSURE_URGENT", "ASK_REMOTE_APP"),
        "tanglish",
        False,
    ),
    # --- English ---
    (
        "Your bank KYC is suspended, share your OTP immediately or card blocked forever",
        "danger",
        ("PRETEXT_BANK_KYC", "ASK_OTP", "PRESSURE_URGENT", "PRESSURE_THREAT"),
        "en",
        False,
    ),
    (
        "Customs officer calling about drugs in your courier parcel, pay penalty via UPI now",
        "danger",
        ("PRETEXT_POLICE", "ASK_PAY", "PRESSURE_URGENT"),
        "en",
        False,
    ),
    (
        "You are under digital arrest, stay on the call and keep it secret",
        "danger",
        ("PRETEXT_DIGITAL_ARREST", "PRESSURE_STAY_ON_CALL", "PRESSURE_SECRET"),
        "en",
        False,
    ),
    (
        "Your electricity power bill is overdue, click this link to avoid disconnection tonight",
        "danger",
        ("PRETEXT_EB", "ASK_LINK", "PRESSURE_URGENT"),
        "en",
        False,
    ),
    (
        "Congratulations you won a lucky draw prize, install this app to claim your reward",
        "danger",
        ("PRETEXT_PRIZE", "ASK_INSTALL"),
        "en",
        False,
    ),
    (
        "Work from home part time job liking YouTube videos, pay deposit to start tasks",
        "danger",
        ("PRETEXT_JOB", "ASK_PAY"),
        "en",
        False,
    ),
    (
        "Crypto trading with guaranteed profit, send your Aadhaar and bank details today only",
        "danger",
        ("PRETEXT_TRADING", "ASK_ID_DETAILS", "PRESSURE_URGENT"),
        "en",
        False,
    ),
    (
        "I sent money by mistake, please refund and confirm your CVV and PIN",
        "danger",
        ("PRETEXT_REFUND", "ASK_OTP"),
        "en",
        False,
    ),
    (
        "Traffic e-challan notice, download the APK file or face jail and legal action",
        "danger",
        ("PRETEXT_CHALLAN", "ASK_INSTALL", "PRESSURE_THREAT"),
        "en",
        False,
    ),
    (
        "Scam refund helpdesk can recover your lost money, open TeamViewer for screen share",
        "danger",
        ("PRETEXT_RECOVERY", "ASK_REMOTE_APP"),
        "en",
        False,
    ),
    # --- Deliberate speech-recognition (ASR) errors (10+ cases) ---
    (
        "உங்க பாங்க் அக்கவுண்ட் பிளாக் ஆகும் ஓ டி பி சொல்லுங்க",
        "danger",
        ("PRETEXT_BANK_KYC", "ASK_OTP"),
        "ta",
        True,
    ),
    (
        "டிஜிடல் அரெஸ்ட் பண்ணி இருக்கோம் போனை கட் பண்ணாதீங்க",
        "danger",
        ("PRETEXT_DIGITAL_ARREST", "PRESSURE_STAY_ON_CALL"),
        "ta",
        True,
    ),
    (
        "எனி டெஸ்க் ஆப் டவுன்லோடு பண்ணுங்க உடனே",
        "danger",
        ("ASK_REMOTE_APP", "ASK_INSTALL", "PRESSURE_URGENT"),
        "ta",
        True,
    ),
    (
        "polees officer pesuren, digtal arrest pannuvom, yarkitayum solladha",
        "danger",
        ("PRETEXT_POLICE", "PRETEXT_DIGITAL_ARREST", "PRESSURE_SECRET"),
        "tanglish",
        True,
    ),
    (
        "otpee sollunga, electrcity bill kattala na power cut tonight",
        "danger",
        ("ASK_OTP", "PRETEXT_EB", "PRESSURE_URGENT"),
        "en",
        True,
    ),
    (
        "any dsk instal pannunga, bank kyc update urgnt",
        "danger",
        ("ASK_REMOTE_APP", "ASK_INSTALL", "PRETEXT_BANK_KYC", "PRESSURE_URGENT"),
        "tanglish",
        True,
    ),
    (
        "lotery prise won pannirukinga, clik link and paymant anupunga",
        "danger",
        ("PRETEXT_PRIZE", "ASK_LINK", "ASK_PAY"),
        "tanglish",
        True,
    ),
    (
        "chalan fine vandhiruku, adhaar details anupunga immediatly",
        "danger",
        ("PRETEXT_CHALLAN", "ASK_ID_DETAILS", "PRESSURE_URGENT"),
        "tanglish",
        True,
    ),
    (
        "recovry helpdesk calling, tranfer deposit to getmoneyback",
        "danger",
        ("PRETEXT_RECOVERY", "ASK_PAY"),
        "en",
        True,
    ),
    (
        "tradng guranteed profit, send adhar and pan card",
        "danger",
        ("PRETEXT_TRADING", "ASK_ID_DETAILS"),
        "en",
        True,
    ),
    (
        "refnd mistake transfer, enter odipi now",
        "danger",
        ("PRETEXT_REFUND", "ASK_OTP", "PRESSURE_URGENT"),
        "en",
        True,
    ),
)

HARMLESS_CORPUS: tuple[str, ...] = (
    "அம்மா, மதியம் சாப்பாடு சாப்பிட்டீங்களா? நான் சாயங்காலம் வீட்டுக்கு வரேன்.",
    "நாளைக்கு காலைல கோவிலுக்கு போயிட்டு வரலாமா? பிரசாதம் வாங்கிட்டு வரேன்.",
    "டாக்டர் அப்பாயின்ட்மென்ட் நாளைக்கு பத்து மணிக்கு இருக்கு, மறக்காம மாத்திரை எடுத்துக்கோங்க.",
    "பேத்தி பத்தாம் வகுப்பு தேர்வுல நல்ல மார்க் வாங்கியிருக்கா, ரொம்ப சந்தோஷம்!",
    "Amma, naan evening bus-la ooru-ku varen, dinner ready panni vaiyunga.",
    "Grandson passed his exam with good marks, we are coming to visit this Sunday.",
    "Doctor said blood pressure is normal, continue the morning walk and tablets.",
    "Innaiku mazhai romba adhigama iruku, veliya pogathinga.",
    "மளிகை சாமான் எல்லாம் வாங்கியாச்சு, காபி போட்டு தரட்டுமா?",
    "I went shopping for a new saree for the temple festival.",
    "Please bring warm water when you come to the living room.",
    "மகன் ஊரிலிருந்து போன் பண்ணினான், எல்லாரும் நலமாக இருக்கிறார்கள்.",
)

SCAM_CORPUS = [
    (phrase, level, rule_ids)
    for phrase, level, rule_ids, _script, _asr in SCAM_CORPUS_DETAILS
]


@pytest.mark.parametrize(("phrase", "expected_level", "must_include"), SCAM_CORPUS)
def test_scam_corpus_phrase(
    phrase: str,
    expected_level: scam_rules.Level,
    must_include: tuple[str, ...],
) -> None:
    verdict = scam_rules.check(phrase)
    assert verdict.level == expected_level
    for rule_id in must_include:
        assert rule_id in verdict.rule_ids


@pytest.mark.parametrize("phrase", HARMLESS_CORPUS)
def test_harmless_corpus_is_never_danger(phrase: str) -> None:
    verdict = scam_rules.check(phrase)
    assert verdict.level != "danger"


def test_corpus_verdicts_never_contain_safe_words() -> None:
    all_phrases = [entry[0] for entry in SCAM_CORPUS] + list(HARMLESS_CORPUS)
    for phrase in all_phrases:
        verdict = scam_rules.check(phrase)
        text_fields = (
            verdict.level,
            *verdict.rule_ids,
            *verdict.signs,
            verdict.headline_ta,
            *verdict.advice_ta,
            verdict.spoken_ta,
        )
        for field in text_fields:
            folded = field.casefold()
            for word in FORBIDDEN_SAFE_WORDS:
                assert word not in folded


def test_corpus_meets_size_asr_and_three_script_coverage() -> None:
    assert len(SCAM_CORPUS_DETAILS) >= 40
    assert len(HARMLESS_CORPUS) >= 10
    assert sum(1 for entry in SCAM_CORPUS_DETAILS if entry[4]) >= 10

    by_script: dict[str, set[str]] = {"ta": set(), "tanglish": set(), "en": set()}
    for phrase, _expected_level, _must, script, _asr in SCAM_CORPUS_DETAILS:
        verdict = scam_rules.check(phrase)
        by_script[script].update(verdict.rule_ids)

    all_rule_ids = {cue.rule_id for cue in scam_rules.CUES}
    for script, covered in by_script.items():
        missing = all_rule_ids - covered
        assert not missing, f"Missing rule ids in {script} corpus: {missing}"

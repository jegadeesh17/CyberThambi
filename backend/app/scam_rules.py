"""Deterministic Tamil, Tanglish, and English scam cue rules (ADR-0003, ADR-0012)."""

import re
import unicodedata
from dataclasses import dataclass
from types import ModuleType
from typing import Literal

from app import texts_ta

Level = Literal["danger", "suspicious", "not_sure"]
Group = Literal["ASK", "PRETEXT", "PRESSURE"]

_SHORT_STEM_MAX_LEN = 3
# Endings a short Latin stem may carry and still count as the same word: plurals, Tanglish case
# endings ("otpa", "appla", "appai") and a few English forms. Anything else ("applied",
# "appointment", "approve") is a different word that merely starts with the same letters.
_SHORT_STEM_SUFFIXES = frozenset(
    {"s", "es", "a", "e", "i", "ee", "ah", "la", "ai", "ku", "um", "id", "ing", "ed"}
)
_MAX_SPOKEN_SIGNS = 3
_MAX_SPOKEN_CHARS = 400
_MAX_SPECIFIC_ADVICE_LINES = 2
# The rule id of a real bank alert or OTP text. It is a verdict label, not a cue.
BANK_NOTICE = "BANK_NOTICE"


@dataclass(frozen=True)
class Verdict:
    """Deterministic scam check result returned to API callers."""

    level: Level
    rule_ids: tuple[str, ...]
    signs: tuple[str, ...]
    headline_ta: str
    advice_ta: tuple[str, ...]
    spoken_ta: str


@dataclass(frozen=True)
class Cue:
    """One scam signal rule with its cue group and pre-normalised stems."""

    rule_id: str
    group: Group
    stems: tuple[str, ...]
    # Latin words that start other everyday words ("polic" in "policy", "court" in "courtesy").
    # Each must equal a token, or a token plus a plural or Tanglish ending from
    # _SHORT_STEM_SUFFIXES, the same test short stems get.
    word_stems: tuple[str, ...] = ()


# Every stem is stored pre-normalised (NFC, casefolded, letters/digits/combining marks only,
# no whitespace) in cue-table order.
CUES: tuple[Cue, ...] = (
    Cue(
        rule_id="ASK_PAY",
        group="ASK",
        stems=(
            "pay",
            "upi",
            "payment",
            "paymant",
            "sendmoney",
            "transfer",
            "tranfer",
            "transfar",
            "gpay",
            "googlepay",
            "phonepe",
            "paytm",
            "neft",
            "rtgs",
            "imps",
            "payfine",
            "fineamount",
            "penalty",
            "deposit",
            "rupees",
            "anuppunga",
            "anupunga",
            "anupu",
            "panam",
            "kattunga",
            "kattanam",
            "பணம்",
            "ரூபாய்",
            "ரூபா",
            "அனுப்பு",
            "அனுப்ப",
            "செலுத்த",
            "செலுத்து",
            "அபராத",
            "டெபாசிட்",
            "யுபிஐ",
            "யூபிஐ",
            "ஜிபே",
            "கூகுள்பே",
            "போன்பே",
            "பேடிஎம்",
            "பணம்கட்ட",
            "காசு",
            "kaasu",
            "kasu",
            "அட்வான்ஸ்",
            "advance",
        ),
    ),
    Cue(
        rule_id="ASK_OTP",
        group="ASK",
        stems=(
            "otp",
            "pin",
            "cvv",
            "otpee",
            "odipi",
            "otpi",
            "password",
            "passcode",
            "mpin",
            "tpin",
            "upipin",
            "atmpin",
            "secretcode",
            "verificationcode",
            "ஓடிபி",
            "ஓடிப",
            "ஓடீபி",
            "பின்நம்பர்",
            "பாஸ்வேர்டு",
            "பாஸ்வேர்ட்",
            "கடவுச்சொல்",
            "ரகசியஎண்",
            "சிவிவி",
        ),
    ),
    Cue(
        rule_id="ASK_INSTALL",
        group="ASK",
        stems=(
            "apk",
            "app",
            "ஆப்",
            "install",
            "instal",
            "download",
            "downlod",
            "playstore",
            "sideload",
            "apkfile",
            "நிறுவ",
            "நிறுவு",
            "டவுன்லோட்",
            "டவுன்லோடு",
            "இன்ஸ்டால்",
            "ஏபிகே",
        ),
    ),
    Cue(
        rule_id="ASK_REMOTE_APP",
        group="ASK",
        stems=(
            "anydesk",
            "anydsk",
            "anidesk",
            "teamviewer",
            "teamview",
            "quicksupport",
            "rustdesk",
            "ultraviewer",
            "screenshare",
            "shareyourscreen",
            "screenaccess",
            "remoteaccess",
            "remotecontrol",
            "எனிடெஸ்க்",
            "எனிடெக்ஸ்",
            "டீம்வியூவர்",
            "டீம்வியுவர்",
            "குவிக்சப்போர்ட்",
            "திரைபகிர்",
            "ஸ்கிரீன்ஷேர்",
            "ஸ்கிரீன்ஷேரிங்",
        ),
    ),
    Cue(
        rule_id="ASK_LINK",
        group="ASK",
        stems=(
            "url",
            "click",
            "clik",
            "clicklink",
            "openlink",
            "taplink",
            "linkla",
            "http",
            "https",
            "bitly",
            "tinyurl",
            "லிங்க்",
            "லிங்க",
            "கிளிக்",
            "இணைப்பைகிளிக்",
        ),
    ),
    Cue(
        rule_id="ASK_ID_DETAILS",
        group="ASK",
        stems=(
            "pan",
            "aadhaar",
            "aadhar",
            "adhar",
            "adhaar",
            "pancard",
            "bankdetails",
            "accountnumber",
            "accountno",
            "cardnumber",
            "cardno",
            "debitcard",
            "creditcard",
            "expirydate",
            "ifsc",
            "ஆதார்எண்",
            "ஆதார்நம்பர",
            "ஆதார்கார்டுகொடு",
            "ஆதார்கார்டுகுடு",
            "ஆதார்கார்டுஅனுப்ப",
            "ஆதார்கார்டுசொல்ல",
            "ஆதார்கார்டுஷேர்",
            "ஆதார்விவரம்",
            "ஆதார்டீடெயில்",
            "ஆதார்ஓடிபி",
            "ஆதார்சொல்ல",
            "ஆதார்கொடு",
            "ஆதார்குடு",
            "ஆதார்அனுப்ப",
            "ஆதார்ஷேர்",
            "பான்கார்டு",
            "பேன்கார்டு",
            "வங்கிவிவரம்",
            "கணக்குஎண்",
            "அட்டைஎண்",
            "ஏடிஎம்எண்",
            "கார்டுநம்பர்",
            "டெபிட்கார்டு",
            "கிரெடிட்கார்டு",
        ),
    ),
    Cue(
        rule_id="PRETEXT_POLICE",
        group="PRETEXT",
        stems=(
            "cbi",
            "fir",
            "ncb",
            "cid",
            "police",
            "polees",
            "arrest",
            "arrested",
            "parcel",
            "courier",
            "narcotics",
            "mdma",
            "passport",
            "cybercrime",
            "cybercell",
            "simblock",
            "moneylaundering",
            # The drugs-parcel and Mumbai-police script. Also in news and everyday talk, so these
            # raise suspicion but never reach danger without an ask or pressure cue.
            "drugsparcel",
            "drugparcel",
            "mumbaipolice",
            "போதைபொருள்பார்சல்",
            "போதைப்பொருள்பார்சல்",
            "மும்பைபோலீஸ்",
            "போலீஸ்",
            "காவல்",
            "சிபிஐ",
            "சுங்கத்துறை",
            "கஸ்டம்ஸ்",
            "நீதிமன்ற",
            "கோர்ட்",
            "வாரண்ட்",
            "கைது",
            "பார்சல்",
            "கொரியர்",
            "போதைப்பொருள்",
            "போதை",
            "வழக்கு",
            "சைபர்செல்",
        ),
        word_stems=(
            "polic",
            "polis",
            "customs",
            "custom",
            "court",
            "warrant",
            "drugs",
            "drug",
            "trai",
        ),
    ),
    Cue(
        rule_id="PRETEXT_DIGITAL_ARREST",
        group="PRETEXT",
        stems=(
            "digitalarrest",
            "digtalarrest",
            "digitalarest",
            "dijitalarrest",
            "videocallarrest",
            "virtualarrest",
            "housearrest",
            "skypearrest",
            "whatsapparrest",
            "டிஜிட்டல்கைது",
            "டிஜிட்டல்அரெஸ்ட்",
            "டிஜிடல்அரெஸ்ட்",
            "டிஜிட்டல்அரஸ்ட்",
            "வீடியோகால்கைது",
            # The script behind a digital arrest includes an order not to cut the video call.
            # Only the negative forms are listed: "call cut panna poren" is a harmless "I will
            # hang up", and "don't cut" in the imperative is too common between family members.
            "callcutpannama",
            "callcutpannaama",
            "callacutpannama",
            "callacutpannaama",
            "callahcutpannama",
            "callahcutpannaama",
            "காலகட்பண்ணாம",
            "கால்கட்பண்ணாம",
        ),
    ),
    Cue(
        rule_id="PRETEXT_EB",
        group="PRETEXT",
        stems=(
            "eb",
            "tneb",
            "tangedco",
            "electricity",
            "electrcity",
            "currentbill",
            "powerbill",
            "powercut",
            "disconnect",
            "disconnected",
            "ebbill",
            "மின்வாரிய",
            "மின்சார",
            "மின்கட்டண",
            "மின்இணைப்பு",
            "கரண்ட்பில்",
            "கரண்ட்",
            "துண்டிக்க",
        ),
    ),
    Cue(
        rule_id="PRETEXT_BANK_KYC",
        group="PRETEXT",
        stems=(
            "kyc",
            "sbi",
            "rbi",
            "bank",
            "bankaccount",
            "accountblock",
            "accountblocked",
            "cardblock",
            "cardblocked",
            "blocked",
            "freeze",
            "frozen",
            "suspend",
            "suspended",
            "deactivat",
            "kycupdate",
            "ekyc",
            "rekyc",
            "panupdate",
            "hdfc",
            "icici",
            "indianbank",
            "canara",
            "axisbank",
            "வங்கி",
            "கேஒய்சி",
            "கேவைசி",
            "கணக்குமுடக்க",
            "முடக்கப்படும்",
            "முடக்க",
            "பிளாக்",
            "அக்கவுண்ட்",
        ),
    ),
    Cue(
        rule_id="PRETEXT_PRIZE",
        group="PRETEXT",
        stems=(
            "win",
            "won",
            "prize",
            "prise",
            "lottery",
            "lotery",
            "jackpot",
            "winner",
            "luckydraw",
            "reward",
            "gift",
            "cashback",
            "scratchcard",
            "பரிசு",
            "லாட்டரி",
            "லக்கி",
            "வெற்றி",
            "வென்ற",
            "ஜாக்பாட்",
            "பரிச",
            "கேஷ்பேக்",
        ),
    ),
    Cue(
        rule_id="PRETEXT_JOB",
        group="PRETEXT",
        stems=(
            "job",
            "parttime",
            "workfromhome",
            "wfh",
            "likevideos",
            "youtube",
            "telegram",
            "task",
            "tasks",
            "prepaidtask",
            "salary",
            "hiring",
            "dataentry",
            "பகுதிநேர",
            "வேலைவாய்ப்பு",
            "வீட்டிலிருந்தே",
            "லைக்பண்ண",
            "டெலிகிராம்",
            "டாஸ்க்",
            "வேலை",
        ),
    ),
    Cue(
        rule_id="PRETEXT_TRADING",
        group="PRETEXT",
        stems=(
            "trading",
            "tradng",
            "sharemarket",
            "stockmarket",
            "crypto",
            "bitcoin",
            "forex",
            "doublemoney",
            "guaranteed",
            "guranteed",
            "profit",
            "returns",
            "investment",
            "invest",
            "ipo",
            "sebi",
            "டிரேடிங்",
            "பங்குச்சந்தை",
            "ஷேர்மார்க்கெட்",
            "கிரிப்டோ",
            "இரட்டிப்பு",
            "லாபம்",
            "முதலீடு",
        ),
    ),
    Cue(
        rule_id="PRETEXT_REFUND",
        group="PRETEXT",
        stems=(
            "refund",
            "refnd",
            "sentbymistake",
            "wrongtransfer",
            "mistakenly",
            "wronglysent",
            "sendback",
            "returnmoney",
            "excesspayment",
            "ரீபண்ட்",
            "ரீஃபண்ட்",
            "தவறாகஅனுப்ப",
            "தவறுதலாக",
            "மாற்றிஅனுப்ப",
            "திருப்பிஅனுப்ப",
            "திரும்பஅனுப்பு",
        ),
    ),
    Cue(
        rule_id="PRETEXT_CHALLAN",
        group="PRETEXT",
        stems=(
            "challan",
            "chalan",
            "echallan",
            "trafficfine",
            "trafficpolice",
            "parivahan",
            "vahan",
            "rto",
            "சலான்",
            "இசலான்",
            "போக்குவரத்து",
            "வாகனஅபராதம்",
            "பரிவாகன்",
        ),
    ),
    Cue(
        rule_id="PRETEXT_RECOVERY",
        group="PRETEXT",
        stems=(
            "recover",
            "recovery",
            "recovry",
            "lostmoney",
            "scamhelpdesk",
            "refundhelpdesk",
            "getmoneyback",
            "மீட்டு",
            "மீட்க",
            "இழந்தபணம்",
            "போனபணம்",
            "திரும்பப்பெற",
        ),
    ),
    Cue(
        rule_id="PRESSURE_URGENT",
        group="PRESSURE",
        stems=(
            "now",
            "urgent",
            "urgnt",
            "immediately",
            "immediatly",
            "within1hour",
            "withinonehour",
            "withinanhour",
            "todayonly",
            "tonight",
            "lastchance",
            "expire",
            "expires",
            "deadline",
            "hurry",
            "udane",
            "ippove",
            "ippo",
            "indru",
            "inraiku",
            "உடனே",
            "உடனடியாக",
            "இப்போவே",
            "இப்பவே",
            "இப்போதே",
            "அவசர",
            "இன்று",
            "இன்றைக்கு",
            "இரவு",
            "மணிநேர",
        ),
    ),
    Cue(
        rule_id="PRESSURE_STAY_ON_CALL",
        group="PRESSURE",
        stems=(
            "dontcut",
            "donotcut",
            "dontdisconnect",
            "stayoncall",
            "stayonthecall",
            "keepcalling",
            "holdtheline",
            "dontendcall",
            "cutpannadha",
            "cutpannathinga",
            "cutpannadhe",
            "callcutpannakudathu",
            "callcutpannakoodathu",
            "callacutpannakudathu",
            "callacutpannakoodathu",
            "callahcutpannakudathu",
            "callahcutpannakoodathu",
            "போனைகட்பண்ணாதீங்க",
            "கட்பண்ணாதீங்க",
            "கட்பண்ணாதே",
            "போனைவைக்காதீங்க",
            "இணைப்பைதுண்டிக்காதீங்க",
            "லைன்லயேஇருங்க",
            "கால்லயேஇருங்க",
            "வீடியோகால்லயேஇருங்க",
            "கால்லவந்துஉக்காருங்க",
        ),
    ),
    Cue(
        rule_id="PRESSURE_SECRET",
        group="PRESSURE",
        stems=(
            "donttell",
            "donottell",
            "keepsecret",
            "secret",
            "confidential",
            "tellanyone",
            "tellnobody",
            "dontshare",
            "yaarkittayum",
            "yarkitayum",
            "solladha",
            "sollathinga",
            "solladhe",
            "யார்கிட்டயும்சொல்லாதீங்க",
            "யார்கிட்டயும்சொல்லக்கூடாது",
            "யாருகிட்டயும்சொல்லாதீங்க",
            "யாருகிட்டயும்சொல்லக்கூடாது",
            "yaarukittayumsollakudathu",
            "yaarukittayumsollakoodathu",
            "yaarukittayumsollatheenga",
            "yaarukittayumsolladheenga",
            "yaarukittayumsolladha",
            "யாரிடமும்சொல்லாதீர்கள்",
            "யாரிடமும்சொல்லாதே",
            "ரகசியமா",
            "ரகசியம்",
            "வெளியேசொல்லாத",
        ),
    ),
    Cue(
        rule_id="PRESSURE_THREAT",
        group="PRESSURE",
        stems=(
            "jail",
            "prison",
            "legalaction",
            "policecase",
            "courtnotice",
            "blacklisted",
            "blockedforever",
            "willbearrested",
            "getarrested",
            "arrestpannuvom",
            "arrestaayidum",
            "blockaayidum",
            "blockaagum",
            "cutaagum",
            "சிறை",
            "ஜெயில்",
            "சட்டநடவடிக்கை",
            "நடவடிக்கைஎடு",
            "கைதுசெய்ய",
            "கைதுபண்ண",
            "பிளாக்ஆயிடும்",
            "துண்டிக்கப்படும்",
            "அபராதம்விதிக்க",
        ),
    ),
)

# The secrecy cue minus its bare "secret" stem, which also matches "secretary". The level rule
# adds "secret" back as a whole word.
_SECRECY_CUE_WITHOUT_SECRET = Cue(
    rule_id="PRESSURE_SECRET",
    group="PRESSURE",
    stems=tuple(
        stem
        for cue in CUES
        if cue.rule_id == "PRESSURE_SECRET"
        for stem in cue.stems
        if stem != "secret"
    ),
)

_HIGH_RISK_SOLO_RULES = frozenset({"PRETEXT_DIGITAL_ARREST", "ASK_REMOTE_APP"})
# A police story plus "stay on the call" or "tell no one" is the digital-arrest pattern. The level
# rule uses its own narrow authority words, not the police cue: that cue's substring stems also
# match "customer", "policy" and parcel or courier talk, which bank and insurer notices contain.
# Latin words must equal a whole token (or two joined tokens); Tamil-script stems may start a token
# because Tamil suffixes attach to the word ("சிபிஐ-ல", "போலீஸ்கிட்ட").
_AUTHORITY_WORDS = frozenset(
    {
        "police", "polees", "polis", "cbi", "ncb", "customs", "arrest", "arrested",
        "warrant", "narcotics", "cybercrime", "cybercell", "moneylaundering", "digitalarrest",
        "mumbaipolice", "enforcementdirectorate",
    }
)  # fmt: skip
_AUTHORITY_TAMIL_STEMS = (
    "போலீஸ்",
    "போலீசு",
    "சிபிஐ",
    "கைது",
    "வாரண்ட்",
    "சுங்கத்துறை",
    "நார்காட்டிக்ஸ்",
    "சைபர்செல்",
)
_SECRET_WORDS = frozenset({"secret", "secretly"})

# Tamil renderings of "LinkedIn", which contain the Tamil "link" stem. They are dropped before the
# cues run so that a LinkedIn mention is not read as a link ask.
_LINKEDIN_TAMIL = ("லிங்க்ட்", "லிங்க்டு", "லிங்க்டி")
# The link words are matched as whole tokens: "linked" and "linking" are about accounts, not links.
_LINK_WORDS = frozenset({"link", "links", "linku", "linka"})
# "link your Aadhaar with PAN" and "to link" use English "link" as a verb (connect documents), not
# as a link to open, so a "link" token with one of these neighbours is not a link ask.
_LINK_VERB_NEXT = frozenset(
    {
        "your", "ur", "my", "his", "her", "aadhaar", "aadhar", "pan", "mobile", "phone",
        "number", "account", "bank", "card", "it", "them", "with", "to",
        "panna", "pannunga", "pannu", "pannanum",
    }
)  # fmt: skip
_LINK_VERB_PREVIOUS = frozenset({"to"})


def _has_link_word(tokens: list[str]) -> bool:
    """True when a token is a link noun, so verb uses of English "link" are skipped."""
    for i, tok in enumerate(tokens):
        if tok not in _LINK_WORDS:
            continue
        if tok == "link":
            next_tok = tokens[i + 1] if i + 1 < len(tokens) else ""
            prev_tok = tokens[i - 1] if i > 0 else ""
            if next_tok in _LINK_VERB_NEXT or prev_tok in _LINK_VERB_PREVIOUS:
                continue
        return True
    return False


# Words that show a message is about a call, message or request, in Tamil script, Tanglish and
# English. A message with none of them and no scam cue is probably not about a contact at all.
# The list is deliberately wide: a false hit only means the person gets the normal verdict reply.
# Every stem is stored pre-normalised, like the cue stems.
CONTEXT_STEMS: tuple[str, ...] = (
    # call, phone, number
    "call",
    "phone",
    "fone",
    "mobile",
    "number",
    "contact",
    "pannanga",
    "pannunga",
    "kooptaanga",
    "kooptanga",
    "kuptanga",
    "போன்",
    "ஃபோன்",
    "ஃபோன",
    "மொபைல்",
    "அழைப்",
    "அழைத்",
    "கூப்பிட",
    "கூப்பிடு",
    "கால்",
    "தொடர்பு",
    "நம்பர்",
    # message, SMS, WhatsApp, mail, link, app
    "message",
    "messej",
    "msg",
    "sms",
    "whatsapp",
    "watsapp",
    "whatsap",
    "email",
    "mail",
    "link",
    "app",
    "apk",
    "text",
    "voicenote",
    "மெசேஜ்",
    "மெசேஜ",
    "செய்தி",
    "எஸ்எம்எஸ்",
    "வாட்ஸ்அப்",
    "வாட்ஸப்",
    "வாட்சப்",
    "லிங்க்",
    "லிங்க",
    "ஆப்",
    "மெயில்",
    "இமெயில்",
    # said, asked, told, wants
    "said",
    "asked",
    "asking",
    "told",
    "tell",
    "demand",
    "request",
    "urgent",
    "sonnanga",
    "sonnaanga",
    "sonnar",
    "sonnaru",
    "kettanga",
    "kettaanga",
    "kettaar",
    "kettaru",
    "kekkuraanga",
    "kekkuranga",
    "சொன்னா",
    "சொல்லச்",
    "கேட்டா",
    "கேட்கிறா",
    "கேட்கிற",
    "கேட்டு",
    # bank, money, OTP, cards, accounts
    "bank",
    "account",
    "atm",
    "card",
    "kyc",
    "loan",
    "money",
    "cash",
    "paisa",
    "panam",
    "kaasu",
    "kasu",
    "rupee",
    "rupai",
    "payment",
    "pay",
    "upi",
    "otp",
    "pin",
    "password",
    "aadhaar",
    "aadhar",
    "refund",
    "lottery",
    "prize",
    "வங்கி",
    "பேங்க்",
    "கணக்கு",
    "அட்டை",
    "கார்டு",
    "பணம்",
    "காசு",
    "ரூபாய்",
    "பணத்",
    "ஓடிபி",
    "ஆதார்",
    "பாஸ்வேர்ட்",
    "கடவுச்சொல்",
    "பரிசு",
    "கடன்",
    # police, courier, officials, services
    "police",
    "polees",
    "cbi",
    "court",
    "officer",
    "courier",
    "parcel",
    "delivery",
    "customs",
    "electricity",
    "insurance",
    "sim",
    "போலீஸ்",
    "காவல்",
    "நீதிமன்ற",
    "கூரியர்",
    "பார்சல்",
    "அதிகாரி",
    "மின்சார",
    "காப்பீடு",
)

GREETING_STEMS: tuple[str, ...] = (
    "hi",
    "hello",
    "hey",
    "helo",
    "hallo",
    "vanakkam",
    "vanakam",
    "vannakam",
    "namaste",
    "namaskaram",
    "namaskar",
    "வணக்கம்",
    "வணக்கமுங்க",
    "நமஸ்காரம்",
    "நமஸ்தே",
)

_MAX_GREETING_WORDS = 3

# Words that say the person has already sent or paid money, in Tamil script, Tanglish and English.
# Every stem is stored pre-normalised. Stems in _PAID_WHOLE_WORDS must equal a whole word, so
# "paid" does not fire on "unpaid" or "prepaid". The other stems match inside the compact text,
# which joins the words, so "sent money" is stored as "sentmoney" and "gpay pannitten" as
# "gpaypannit".
PAID_STEMS: tuple[str, ...] = (
    # English
    "paid",
    "transferred",
    "transfered",
    "sentmoney",
    "sentthemoney",
    "sentrupees",
    "sentrs",
    # Tanglish: sent, paid, put in
    "anuppiten",
    "anuppitten",
    "anupiten",
    "anupitten",
    "anuppinen",
    "anupinen",
    "kattiten",
    "kattitten",
    "pottuten",
    "pottutten",
    "potuten",
    # gpay, phonepe or upi, then "pannitten" (did it)
    "gpaypannit",
    "phonepepannit",
    "upipannit",
    # Tamil script: sent, paid, put in
    "அனுப்பிட்டேன்",
    "அனுப்பினேன்",
    "அனுப்பிவிட்டேன்",
    "கட்டிட்டேன்",
    "கட்டிவிட்டேன்",
    "போட்டுட்டேன்",
    "போட்டுவிட்டேன்",
)

_PAID_WHOLE_WORDS = frozenset({"paid", "transferred", "transfered"})

# "sent 20000", "sent Rs 5000", "sent ₹5,000": the past tense "sent" straight before an amount.
# The normaliser turns "₹" into a break and "5,000" into "5" and "000", so these words may sit
# between "sent" and the first digit token.
_SENT_CURRENCY_WORDS = frozenset({"rs", "rupees", "rupee", "inr"})

# "was not paid", "never sent" and "didn't pay" say money has not gone out.
_PAYMENT_VERBS = frozenset({"paid", "sent", "transferred", "transfered"})
_NEGATION_WORDS = frozenset({"not", "never", "didnt", "wasnt", "hasnt", "havent", "isnt"})
_NEGATION_FILLERS = frozenset({"yet", "even", "still"})
_NEGATION_STEMS = frozenset({"didn", "wasn", "hasn", "haven", "hadn", "isn", "weren"})


def _token_matches_stem(stem: str, tok: str) -> bool:
    if len(stem) <= _SHORT_STEM_MAX_LEN:
        return _short_stem_matches(stem, tok)
    return stem in tok


def has_call_context(text: str) -> bool:
    """Return True when text mentions a call, message, request, bank or similar contact word."""
    tokens = normalise_tokens(text)
    compact = "".join(tokens)
    for stem in CONTEXT_STEMS:
        if len(stem) <= _SHORT_STEM_MAX_LEN:
            if any(_short_stem_matches(stem, tok) for tok in tokens):
                return True
        elif stem in compact:
            return True
    return False


def is_greeting(text: str) -> bool:
    """Return True when text is at most three words and every word is a greeting."""
    if word_count(text) > _MAX_GREETING_WORDS:
        return False
    tokens = normalise_tokens(text)
    if not tokens:
        return False
    return all(any(_token_matches_stem(stem, tok) for stem in GREETING_STEMS) for tok in tokens)


def payment_made(text: str) -> bool:
    """Return True when text says the person has already sent or paid money."""
    tokens = _without_negated_payments(normalise_tokens(text))
    compact = "".join(tokens)
    for stem in PAID_STEMS:
        if stem in _PAID_WHOLE_WORDS:
            if stem in tokens:
                return True
        elif stem in compact:
            return True
    return _sent_amount(tokens)


def _without_negated_payments(tokens: list[str]) -> list[str]:
    """Drop "paid", "sent" and "transferred" that follow a negation, as in "was not paid"."""
    kept: list[str] = []
    for index, token in enumerate(tokens):
        if token in _PAYMENT_VERBS and _negated(tokens, index):
            continue
        kept.append(token)
    return kept


def _negated(tokens: list[str], index: int) -> bool:
    # Look back over "yet", "even" and "still": "have not yet paid", "haven't even paid".
    back = index - 1
    while back >= 0 and tokens[back] in _NEGATION_FILLERS:
        back -= 1
    if back < 0:
        return False
    index = back + 1
    prev = tokens[back]
    if prev in _NEGATION_WORDS:
        return True
    # The normaliser splits "didn't" into "didn" and "t".
    return prev == "t" and index >= 2 and tokens[index - 2] in _NEGATION_STEMS


def _sent_amount(tokens: list[str]) -> bool:
    """Return True when "sent" is followed by an amount, with an optional currency word."""
    for index, token in enumerate(tokens):
        if token != "sent":
            continue
        nxt = index + 1
        if nxt < len(tokens) and tokens[nxt] in _SENT_CURRENCY_WORDS:
            nxt += 1
        if nxt < len(tokens) and tokens[nxt].isdigit():
            return True
    return False


def normalise_tokens(text: str) -> list[str]:
    """Return NFC-normalised, casefolded tokens keeping letters, digits, and combining marks."""
    folded = unicodedata.normalize("NFC", text).casefold()
    cleaned = "".join(
        ch if unicodedata.category(ch)[0] in ("L", "N", "M") else " " for ch in folded
    )
    return cleaned.split()


def normalise_stem(text: str) -> str:
    """Return the compact normalised form of a stem with whitespace removed."""
    return "".join(normalise_tokens(text))


def word_count(text: str) -> int:
    """Return whitespace-separated word count (ADR-0011)."""
    return len(text.split())


def _short_stem_matches(stem: str, tok: str) -> bool:
    if not tok.startswith(stem):
        return False
    if not stem.isascii():
        return True
    rest = tok[len(stem) :]
    return rest == "" or rest.isdigit() or rest in _SHORT_STEM_SUFFIXES


def _cue_matches(cue: Cue, tokens: list[str], compact: str) -> bool:
    for stem in cue.stems:
        if len(stem) <= _SHORT_STEM_MAX_LEN:
            if any(_short_stem_matches(stem, tok) for tok in tokens):
                return True
        elif stem in compact:
            return True
    return any(_short_stem_matches(stem, tok) for stem in cue.word_stems for tok in tokens)


def _has_authority(matched_ids: set[str], tokens: list[str]) -> bool:
    if "PRETEXT_DIGITAL_ARREST" in matched_ids:
        return True
    for index, token in enumerate(tokens):
        if token in _AUTHORITY_WORDS or token.startswith(_AUTHORITY_TAMIL_STEMS):
            return True
        if index + 1 < len(tokens) and token + tokens[index + 1] in _AUTHORITY_WORDS:
            return True
    return False


def _has_pressure(matched_ids: set[str], tokens: list[str], compact: str) -> bool:
    """Return True for "stay on the call" or secrecy, with "secret" only as a whole word."""
    if "PRESSURE_STAY_ON_CALL" in matched_ids:
        return True
    if _SECRET_WORDS.intersection(tokens):
        return True
    return _cue_matches(_SECRECY_CUE_WITHOUT_SECRET, tokens, compact)


def _digital_arrest_pattern(matched_ids: set[str], tokens: list[str], compact: str) -> bool:
    return _has_authority(matched_ids, tokens) and _has_pressure(matched_ids, tokens, compact)


# --- Bank notifications ---------------------------------------------------------------------
# A real bank alert or OTP text is an automatic message that asks for nothing. It reads like a
# scam to the cues (it names a bank, an account, a payment, an OTP), so it is recognised first and
# answered with "not sure" and a line to call the number on the card. Every test below is narrow
# on purpose: a fake alert that asks for something must keep its normal level.
_TRANSACTION_VERBS = frozenset(
    {
        "debited", "credited", "sent", "received", "spent", "withdrawn", "paid", "debit", "credit",
    }
)  # fmt: skip
_ACCOUNT_WORDS = frozenset({"ac", "acct", "account", "card"})
# "XX1234", "xxxx 1234" and "*4058": the masked tail of an account or card number.
_ACCOUNT_MASK = re.compile(r"(?:\bx{2,}|\*)\s*\d{3,4}\b", re.IGNORECASE)
_ALERT_PHRASES: tuple[tuple[str, ...], ...] = (
    ("ref",), ("txn",), ("transaction", "id"), ("avl", "bal"), ("available", "balance"),
    ("not", "you"), ("not", "done", "by", "you"),
)  # fmt: skip
_TOLL_FREE_PREFIX = "1800"
_TOLL_FREE_MIN_DIGITS = 8
_OTP_WORDS = frozenset({"otp", "ஓடிபி"})
_OTP_CODE_MIN_DIGITS = 4
_OTP_CODE_MAX_DIGITS = 8
# Tamil entries match the start of a token, because Tamil suffixes attach to the word.
_DELIVERY_PHRASES: tuple[tuple[str, ...], ...] = (
    ("is", "your"), ("is", "the"), ("for", "login"), ("for", "transaction"), ("valid", "for"),
    ("expires",), ("not", "share"), ("dont", "share"), ("don", "t", "share"), ("never", "share"),
    ("பகிர", "வேண்டாம்"), ("பகிராதீர்",), ("சொல்ல", "வேண்டாம்"), ("சொல்லாதீர்",),
)  # fmt: skip
# Asking for the code, or for anything, is never part of an automatic message. "Share" and "tell"
# count unless a "not" or "never" comes before them: "do not share" is the bank's own warning.
_REQUEST_WORDS = frozenset(
    {
        "share", "tell", "send", "give", "read", "forward", "provide", "reply",
        "return", "repay", "transfer", "pay", "say",
        "sollunga", "solunga", "sollu", "kudunga", "kodunga", "anupunga", "anuppunga",
    }
)  # fmt: skip
_REQUEST_TAMIL_STEMS = ("சொல்லு", "கொடுங்க", "அனுப்புங்க", "அனுப்புங்கள்", "பகிருங்க", "பகிரவும்")
_NEGATION_BEFORE_REQUEST = frozenset({"not", "never", "dont", "cannot", "wont"})
_FILLERS_BEFORE_REQUEST = frozenset({"or", "and", "nor", "ever", "to", "please", "pls", "kindly"})
# Tanglish negation follows the verb: "share panna vendam", "sollaadheenga".
_NEGATION_AFTER_REQUEST = ("vendam", "vendaam", "dheenga", "theenga", "dhinga", "thinga")
_NEGATION_LOOKAHEAD = 3
# A real alert has no one to speak to and no reason to hurry or hide: these cues, a staff word, or
# the KYC story together with urgency mean a person or a scam is behind the message.
_BANK_NOTICE_BLOCKING_PRESSURE = frozenset(
    {"PRESSURE_THREAT", "PRESSURE_SECRET", "PRESSURE_STAY_ON_CALL"}
)
_STAFF_WORDS = frozenset({"executive", "officer", "agent", "representative", "staff"})
_KYC_WORD = "kyc"
# Stories and asks that no real bank alert carries. The bank pretext itself is allowed: a real
# alert names the bank.
_BANK_NOTICE_BLOCKING_ASKS = frozenset(
    {"ASK_LINK", "ASK_INSTALL", "ASK_REMOTE_APP", "ASK_ID_DETAILS"}
)
_BANK_NOTICE_ALLOWED_PRETEXT = "PRETEXT_BANK_KYC"
_PRETEXT_RULES = frozenset(cue.rule_id for cue in CUES if cue.group == "PRETEXT")


def _has_phrase(tokens: list[str], phrase: tuple[str, ...]) -> bool:
    """True when the phrase's words appear one after another; Tamil words match a token start."""
    size = len(phrase)
    for start in range(len(tokens) - size + 1):
        window = tokens[start : start + size]
        if all(
            tok.startswith(word) if not word.isascii() else tok == word
            for word, tok in zip(phrase, window, strict=True)
        ):
            return True
    return False


def _has_any_phrase(tokens: list[str], phrases: tuple[tuple[str, ...], ...]) -> bool:
    return any(_has_phrase(tokens, phrase) for phrase in phrases)


def _is_toll_free(token: str) -> bool:
    return (
        token.isdigit()
        and token.startswith(_TOLL_FREE_PREFIX)
        and len(token) >= _TOLL_FREE_MIN_DIGITS
    )


def _is_transaction_alert(text: str, tokens: list[str]) -> bool:
    """A transaction verb, an account or card marker, and a mark of an automatic alert."""
    if not _TRANSACTION_VERBS.intersection(tokens):
        return False
    has_account = (
        bool(_ACCOUNT_WORDS.intersection(tokens))
        or _has_phrase(tokens, ("a", "c"))
        or _ACCOUNT_MASK.search(text) is not None
    )
    if not has_account:
        return False
    return _has_any_phrase(tokens, _ALERT_PHRASES) or any(_is_toll_free(t) for t in tokens)


def _is_otp_delivery(tokens: list[str]) -> bool:
    """The OTP word, a 4 to 8 digit code, and a phrase that hands the code over or warns."""
    has_otp_word = bool(_OTP_WORDS.intersection(tokens)) or _has_phrase(
        tokens, ("one", "time", "password")
    )
    has_code = any(
        t.isdigit() and _OTP_CODE_MIN_DIGITS <= len(t) <= _OTP_CODE_MAX_DIGITS for t in tokens
    )
    return has_otp_word and has_code and _has_any_phrase(tokens, _DELIVERY_PHRASES)


def _is_request_word(token: str) -> bool:
    return token in _REQUEST_WORDS or token.startswith(_REQUEST_TAMIL_STEMS)


def _request_flags(tokens: list[str]) -> tuple[bool, bool]:
    """Return (asked, warned): a request word with no negation, and one that is negated."""
    asked = warned = False
    for index, token in enumerate(tokens):
        if not _is_request_word(token):
            continue
        back = index - 1
        # Skip "or", "to", "ever" and an earlier request word: "do not share or tell anyone".
        while back >= 0 and (
            tokens[back] in _FILLERS_BEFORE_REQUEST or _is_request_word(tokens[back])
        ):
            back -= 1
        if back >= 0 and (
            tokens[back] in _NEGATION_BEFORE_REQUEST
            or (tokens[back] == "t" and back >= 1 and tokens[back - 1] == "don")
        ):
            warned = True
            continue
        ahead = tokens[index + 1 : index + 1 + _NEGATION_LOOKAHEAD]
        if any(tok.endswith(_NEGATION_AFTER_REQUEST) for tok in ahead):
            warned = True
            continue
        asked = True
    return asked, warned


def _asks_to_hand_over(tokens: list[str]) -> bool:
    """True when the text asks the reader to share, tell, send or give something."""
    return _request_flags(tokens)[0]


def _looks_like_bank_notification(text: str, tokens: list[str]) -> bool:
    """True for a bank transaction alert or an OTP delivery text that asks nothing of the reader."""
    if not (_is_transaction_alert(text, tokens) or _is_otp_delivery(tokens)):
        return False
    return not _asks_to_hand_over(tokens)


def _is_bank_notice(matched_ids: set[str], text: str, tokens: list[str]) -> bool:
    """A bank notification whose cues show no link, app, ID request or other scam story."""
    if matched_ids & _BANK_NOTICE_BLOCKING_ASKS:
        return False
    if (matched_ids & _PRETEXT_RULES) - {_BANK_NOTICE_ALLOWED_PRETEXT}:
        return False
    blocking_pressure = matched_ids & _BANK_NOTICE_BLOCKING_PRESSURE
    # An OTP text's own "never tell anyone" warning is the secrecy cue: not held against it.
    if _is_otp_delivery(tokens) and not _is_transaction_alert(text, tokens):
        blocking_pressure = blocking_pressure - {"PRESSURE_SECRET"}
    if blocking_pressure:
        return False
    if _STAFF_WORDS.intersection(tokens) or _KYC_WORD in tokens:
        return False
    if {"PRESSURE_URGENT", _BANK_NOTICE_ALLOWED_PRETEXT} <= matched_ids:
        return False
    return _looks_like_bank_notification(text, tokens)


# Words that say someone contacted the reader by phone ("a man called"), not that the reader will
# call or is asked to call. Latin words are whole tokens, Tamil words match the start of a token.
_CALL_WORDS = frozenset({"called", "rang", "phoned", "caller", "kooptanga", "koopttanga"})
_CALL_LEAD_INS = frozenset({"is", "was", "are", "were", "keeps", "kept", "been"})
_CALL_NOUN_LEAD_INS = frozenset({"got", "had", "received", "a"})
_TANGLISH_CALL_FOLLOWERS = ("panni", "pannanga", "pannaanga", "vandhuchu", "vanthuchu")
_TANGLISH_PHONE_FOLLOWERS = ("panni", "pannanga")
_TAMIL_CALL_STEMS = ("அழைத்", "அழைப்பு", "கூப்பிட்")
_TAMIL_CALL_NOUNS = ("கால்", "போன்")
_TAMIL_CALL_FOLLOWERS = ("பண்ணி", "பண்ணாங்க", "வந்தது", "வந்துச்சு")
_TAMIL_CALL_LOCATIVES = ("போன்ல", "கால்ல")
# "On the phone" names a call only when someone asked for something there: "போன்ல OTP வரலை" is
# about a code that did not arrive.
_ASK_VERB_STARTS = ("கேட்", "ket", "kaet", "ask", "want", "வேணும்", "வேண்டும்")
# The reader made the call: "I called", "naan call panni ... kettaen". Not a caller asking.
_FIRST_PERSON_WORDS = frozenset({"i", "naan", "nan", "நான்"})
_FIRST_PERSON_ASKED = frozenset({"kettaen", "ketten", "kettean", "kaettaen", "கேட்டேன்"})
_OUTGOING_LOOKAHEAD = 4
# Tanglish and Tamil "do not tell": "yaarukum sollaadhe", "solla vendam", "சொல்லாதே".
_WARNING_STARTS = ("sollaadh", "sollath", "sollaath", "சொல்லாத", "பகிராத")
_WARNING_PHRASES: tuple[tuple[str, ...], ...] = (
    ("solla", "vendam"), ("solla", "vendaam"), ("சொல்ல", "வேண்டாம்"), ("பகிர", "வேண்டாம்"),
)  # fmt: skip


def _is_outgoing_call(tokens: list[str], index: int) -> bool:
    """True when the reader made the call: "I called", "naan call panni", "call panni kettaen"."""
    if index and tokens[index - 1] in _FIRST_PERSON_WORDS:
        return True
    ahead = tokens[index + 1 : index + 1 + _OUTGOING_LOOKAHEAD]
    return any(tok in _FIRST_PERSON_ASKED for tok in ahead)


def _is_otp_warning_only(tokens: list[str]) -> bool:
    """True when the OTP is only named in a "do not tell anyone" warning, with no ask."""
    asked, warned = _request_flags(tokens)
    warned = (
        warned
        or any(tok.startswith(_WARNING_STARTS) for tok in tokens)
        or _has_any_phrase(tokens, _WARNING_PHRASES)
    )
    return warned and not asked and not any(tok.startswith(_ASK_VERB_STARTS) for tok in tokens)


def _has_call_word(tokens: list[str]) -> bool:
    """True when the text says a call or phone contact happened to the reader."""
    for index, tok in enumerate(tokens):
        before = tokens[index - 1] if index else ""
        after = tokens[index + 1] if index + 1 < len(tokens) else ""
        if tok in _CALL_WORDS and _is_outgoing_call(tokens, index):
            continue
        if tok in _CALL_WORDS or tok.startswith(_TAMIL_CALL_STEMS):
            return True
        if tok == "calling" and (before in _CALL_LEAD_INS or after == "me"):
            return True
        if tok == "call" and (
            before in _CALL_NOUN_LEAD_INS or after.startswith(_TANGLISH_CALL_FOLLOWERS)
        ):
            if after.startswith(_TANGLISH_CALL_FOLLOWERS) and _is_outgoing_call(tokens, index):
                continue
            return True
        if tok == "phone" and after.startswith(_TANGLISH_PHONE_FOLLOWERS):
            return True
        if tok.startswith(_TAMIL_CALL_LOCATIVES):
            if any(later.startswith(_ASK_VERB_STARTS) for later in tokens[index + 1 :]):
                return True
            continue
        if tok.startswith(_TAMIL_CALL_NOUNS) and after.startswith(_TAMIL_CALL_FOLLOWERS):
            return True
    return False


def _pick_level(
    matched_ids: set[str],
    matched_groups: set[Group],
    digital_arrest_pattern: bool = False,
    caller_asks_otp: bool = False,
) -> Level:
    if not matched_ids:
        return "not_sure"
    if matched_ids & _HIGH_RISK_SOLO_RULES:
        return "danger"
    if "ASK" in matched_groups and ("PRETEXT" in matched_groups or "PRESSURE" in matched_groups):
        return "danger"
    if digital_arrest_pattern or caller_asks_otp:
        return "danger"
    return "suspicious"


def advice_lines(level: str, rule_ids: tuple[str, ...], texts: ModuleType) -> tuple[str, ...]:
    """Return the advice lines for a verdict from the Tamil or English texts module.

    A risky verdict names what the message asked for (at most two lines, in cue order), then
    warns about the next step unless money was already asked. With no ask rule it falls back to
    the general advice. Both languages build their lines here, so they always have equal counts.
    """
    closing = (texts.CALL_FAMILY_LINE, texts.CALL_1930_LINE)
    if level == "not_sure":
        if rule_ids == (BANK_NOTICE,):
            return (texts.ADVICE_BY_RULE[BANK_NOTICE], *closing)
        return (texts.NOT_SURE_LINE, *closing)
    specific = tuple(
        texts.ADVICE_BY_RULE[rule_id] for rule_id in rule_ids if rule_id in texts.ADVICE_BY_RULE
    )[:_MAX_SPECIFIC_ADVICE_LINES]
    if not specific:
        return (*texts.ADVICE_CORE, *closing)
    if "ASK_PAY" in rule_ids:
        return (*specific, *closing)
    return (*specific, texts.NEXT_STEP_LINE, *closing)


def _build_advice(level: Level, rule_ids: tuple[str, ...]) -> tuple[str, ...]:
    return advice_lines(level, rule_ids, texts_ta)


def _build_spoken_ta(
    headline_ta: str,
    signs: tuple[str, ...],
    advice_ta: tuple[str, ...],
) -> str:
    top_signs = signs[:_MAX_SPOKEN_SIGNS]
    for count in range(len(top_signs), -1, -1):
        parts = [headline_ta]
        if count > 0:
            joined_signs = texts_ta.SPOKEN_SIGNS_SEP.join(top_signs[:count])
            parts.append(
                f"{texts_ta.SPOKEN_SIGNS_PREFIX}{joined_signs}{texts_ta.SPOKEN_SIGNS_SUFFIX}"
            )
        parts.extend((advice_ta[0], texts_ta.CALL_FAMILY_LINE, texts_ta.CALL_1930_LINE))
        candidate = texts_ta.SPOKEN_PART_SEP.join(parts)
        if len(candidate) < _MAX_SPOKEN_CHARS:
            return candidate
    # Fallback without signs if constants ever exceed budget
    return texts_ta.SPOKEN_PART_SEP.join(
        (headline_ta, advice_ta[0], texts_ta.CALL_FAMILY_LINE, texts_ta.CALL_1930_LINE)
    )[: _MAX_SPOKEN_CHARS - 1]


def check(text: str) -> Verdict:
    """Evaluate input text against deterministic scam cues and return a Verdict."""
    raw = normalise_tokens(text)
    tokens = [t for t in raw if not t.startswith(_LINKEDIN_TAMIL)]
    # A LinkedIn token becomes a space so its neighbours do not join into one stem match.
    compact = "".join(" " if t.startswith(_LINKEDIN_TAMIL) else t for t in raw)
    link_word = _has_link_word(tokens)

    matched_ids: list[str] = []
    matched_groups: set[Group] = set()
    for cue in CUES:
        if _cue_matches(cue, tokens, compact) or (cue.rule_id == "ASK_LINK" and link_word):
            matched_ids.append(cue.rule_id)
            matched_groups.add(cue.group)

    ids = set(matched_ids)
    call_word = _has_call_word(tokens)
    if not call_word and _is_bank_notice(ids, text, tokens):
        level: Level = "not_sure"
        rule_ids: tuple[str, ...] = (BANK_NOTICE,)
    else:
        caller_asks_otp = "ASK_OTP" in ids and call_word and not _is_otp_warning_only(tokens)
        level = _pick_level(
            ids, matched_groups, _digital_arrest_pattern(ids, tokens, compact), caller_asks_otp
        )
        rule_ids = tuple(matched_ids)
    signs = tuple(texts_ta.SIGNS[rule_id] for rule_id in rule_ids)
    headline_ta = texts_ta.HEADLINES[level]
    advice_ta = _build_advice(level, rule_ids)
    spoken_ta = _build_spoken_ta(headline_ta, signs, advice_ta)

    return Verdict(
        level=level,
        rule_ids=rule_ids,
        signs=signs,
        headline_ta=headline_ta,
        advice_ta=advice_ta,
        spoken_ta=spoken_ta,
    )

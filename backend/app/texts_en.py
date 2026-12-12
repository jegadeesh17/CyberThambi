# English wording of the WhatsApp replies, mirroring texts_ta. Keep every line short and plain.

SIGNS: dict[str, str] = {
    "ASK_PAY": "Asking you to send money",
    "ASK_OTP": "Asking for your OTP or PIN",
    "ASK_INSTALL": "Asking you to install an app (App / APK)",
    "ASK_REMOTE_APP": "Screen-sharing app (AnyDesk / TeamViewer)",
    "ASK_LINK": "Asking you to click a link",
    "ASK_ID_DETAILS": "Asking for bank or Aadhaar details",
    "PRETEXT_POLICE": "Threat from police / CBI / a parcel",
    "PRETEXT_DIGITAL_ARREST": "Digital arrest threat",
    "PRETEXT_EB": "Threat to cut your electricity (EB bill)",
    "PRETEXT_BANK_KYC": "Bank KYC / account blocked claim",
    "PRETEXT_PRIZE": "Prize or lottery bait",
    "PRETEXT_JOB": "Part-time job / deposit offer",
    "PRETEXT_TRADING": "Trading / double-your-money bait",
    "PRETEXT_REFUND": "Asking you to return money sent by mistake",
    "PRETEXT_CHALLAN": "Traffic challan threat",
    "PRETEXT_RECOVERY": "Offer to get your lost money back",
    "PRESSURE_URGENT": "Pressure to act right now",
    "PRESSURE_STAY_ON_CALL": "Not letting you hang up the phone",
    "PRESSURE_SECRET": "Telling you not to tell anyone",
    "PRESSURE_THREAT": "Threat of arrest or account block",
    "BANK_NOTICE": "Looks like an automatic message from your bank",
}

HEADLINES: dict[str, str] = {
    "danger": "Careful! This is very likely a scam.",
    "suspicious": "This looks suspicious. Please be careful.",
    "not_sure": "I am not sure. Please be careful.",
}

ADVICE_CORE: tuple[str, ...] = (
    "Do not send money. Do not tell anyone your OTP. Do not install any app.",
)
NOT_SURE_LINE = (
    "If anyone asks you for money, an OTP or to install an app, stop at once and ask your family."
)
CALL_FAMILY_LINE = "Call your family right now and ask them."
CALL_1930_LINE = "For help, call 1930."

# One line for each thing a message asked for, mirroring texts_ta.ADVICE_BY_RULE.
ADVICE_BY_RULE: dict[str, str] = {
    "ASK_PAY": "Do not send any money, not even a small amount.",
    "ASK_OTP": "Never tell anyone your OTP, PIN or password.",
    "ASK_INSTALL": "Do not install any app they name.",
    "ASK_REMOTE_APP": "Do not install screen-sharing apps like AnyDesk. Never share your screen.",
    "ASK_LINK": "Do not open the link. Delete the message.",
    "ASK_ID_DETAILS": "Do not share your Aadhaar, PAN or bank details.",
    "BANK_NOTICE": (
        "If you did not make this payment or ask for this OTP, call the number on the back of "
        "your card or passbook, not a number in the message."
    ),
}
NEXT_STEP_LINE = "If they next ask for money, an OTP or an app, do not do it."

# Joining pieces for the spoken verdict, mirroring texts_ta.SPOKEN_*.
SPOKEN_SIGNS_PREFIX = "Warning signs: "
SPOKEN_SIGNS_SEP = ", "
SPOKEN_PART_SEP = " "
SPOKEN_SIGNS_SUFFIX = "."

WA_LEVEL_LABELS: dict[str, str] = {
    "danger": "Danger",
    "suspicious": "Suspicious",
    "not_sure": "Not sure",
}
WA_HEARD_PREFIX = "What I heard:"
WA_HEARD_FIX_HINT = "If I heard it wrong, send another voice note or type the message."
WA_ALREADY_PAID = (
    "If you have already sent money, do this right now:\n"
    "1. Call 1930 right now.\n"
    "2. Call your bank and ask them to block that account or payment.\n"
    "3. Report it at cybercrime.gov.in."
)
WA_SIGNS_TITLE = "Warning signs I found:"
WA_ADVICE_TITLE = "What to do:"
WA_CALL_1930_LINE = "For help, call 1930 (the cyber crime helpline)."
WA_REPORT_LINE = "To report it: https://cybercrime.gov.in"
WA_FORWARD_LINE = "Forward this message to your son or daughter right now."
# Second message after a danger verdict, written for the person's son or daughter to read.
# It names at most two warning signs and never repeats what the person said.
WA_FAMILY_CARD_TEMPLATE = (
    "⚠️ Cyber Thambi: I got a call or message that looks like a scam. "
    "Warning signs: {signs}. Please call me right now."
)
WA_FAMILY_CARD_NO_SIGNS = (
    "⚠️ Cyber Thambi: I got a call or message that looks like a scam. Please call me right now."
)
WA_FAMILY_CARD_SIGNS_JOINER = " and "
WA_PRIVACY_LINE = "We do not save your voice or your words."
WA_MORE_DETAIL = "Please tell me a little more: who contacted you, and what did they ask for?"
WA_OFF_TOPIC = (
    "I cannot see a call or message in this. "
    "Please tell me who contacted you and what they asked for. "
    'For example: "The bank called and asked for my OTP".'
)

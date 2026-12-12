from dataclasses import fields

import pytest
from app import scam_rules, texts_en, texts_ta


def test_ask_plus_pretext_is_danger() -> None:
    verdict = scam_rules.check("Bank account blocked, send OTP")
    assert verdict.level == "danger"
    assert "ASK_OTP" in verdict.rule_ids
    assert "PRETEXT_BANK_KYC" in verdict.rule_ids


def test_ask_plus_pressure_is_danger() -> None:
    verdict = scam_rules.check("Send money urgently right now")
    assert verdict.level == "danger"
    assert "ASK_PAY" in verdict.rule_ids
    assert "PRESSURE_URGENT" in verdict.rule_ids


def test_digital_arrest_alone_is_danger() -> None:
    solo = scam_rules.check("டிஜிட்டல் அரெஸ்ட்")
    assert solo.level == "danger"
    assert solo.rule_ids == ("PRETEXT_DIGITAL_ARREST",)

    phrase = scam_rules.check("This is a digital arrest")
    assert phrase.level == "danger"
    assert "PRETEXT_DIGITAL_ARREST" in phrase.rule_ids


def test_digital_arrest_descriptions_in_three_languages_score_danger() -> None:
    samples = (
        "A man on a video call said he was from the CBI and that a parcel with drugs was "
        "found in my name. He said I will be arrested and must stay on the call.",
        "paati oru video call vandhuchu CBI officer nu sonnanga. ungal peyril drugs parcel "
        "pidichirukkom. call a cut panna kudathu nu sonnanga",
        "சிபிஐ ஆபீசர்னு சொன்னாங்க. என் பேர்ல போதை பொருள் பார்சல் புடிச்சிருக்காங்களாம். "
        "கால கட் பண்ணாம இருக்கணும்னு சொன்னாங்க.",
    )
    for sample in samples:
        verdict = scam_rules.check(sample)
        assert verdict.level == "danger", sample
        assert "PRETEXT_POLICE" in verdict.rule_ids, sample


def test_tanglish_order_not_to_cut_video_call_scores_danger() -> None:
    verdict = scam_rules.check("Video call ah cut pannaama irukka sollitaanga")
    assert verdict.level == "danger"
    assert "PRETEXT_DIGITAL_ARREST" in verdict.rule_ids


def test_mumbai_police_video_call_alone_is_suspicious_not_danger() -> None:
    verdict = scam_rules.check("மும்பை போலீஸ் ஆபீசர்கிட்ட லைன் கொடுத்தாங்க, வீடியோ கால்ல வாங்க")
    assert verdict.level == "suspicious"
    assert "PRETEXT_POLICE" in verdict.rule_ids
    assert "PRETEXT_DIGITAL_ARREST" not in verdict.rule_ids


def test_police_visit_asking_for_aadhaar_copy_is_not_danger() -> None:
    verdict = scam_rules.check(
        "பாஸ்போர்ட்டுக்கு போலீஸ் வெரிஃபிகேஷன்னு கான்ஸ்டபிள் வீட்டுக்கு வந்தார். ஆதார் காப்பி காட்டினோம்."
    )
    assert verdict.level == "suspicious"
    assert "ASK_ID_DETAILS" not in verdict.rule_ids


def test_tamil_caller_asking_aadhaar_with_police_pretext_scores_danger() -> None:
    for ask in ("ஆதார் சொல்லுங்க", "ஆதார் கொடுங்க", "ஆதார் அனுப்புங்க", "ஆதார் நம்பர சொல்லு"):
        verdict = scam_rules.check(f"போலீஸ் ஸ்டேஷன்ல இருந்து பேசுறோம், {ask}")
        assert verdict.level == "danger", ask
        assert "ASK_ID_DETAILS" in verdict.rule_ids, ask


def test_tamil_aadhaar_number_request_still_counts_as_id_ask() -> None:
    verdict = scam_rules.check("போலீஸ் உங்க ஆதார் நம்பர் கேட்கிறாங்க")
    assert verdict.level == "danger"
    assert "ASK_ID_DETAILS" in verdict.rule_ids


def test_everyday_police_and_court_talk_is_not_danger() -> None:
    for sample in (
        "Our family land case has a hearing at the district court next Tuesday.",
        "En maaman police la sub inspector ah irukkaar, Sunday veetuku vandhaar.",
        "I sent a parcel to my brother and asked him to call me back.",
    ):
        assert scam_rules.check(sample).level != "danger", sample


def test_education_degree_ed_with_secrecy_or_hold_wording_is_not_danger() -> None:
    for sample in (
        "M.Ed admission confidential list released",
        "B.Ed exam hall ticket, keep your roll number secret",
        "Your B.Ed certificate is ready, hold the line for verification",
    ):
        assert scam_rules.check(sample).level != "danger", sample


def test_enforcement_directorate_with_stay_on_call_pressure_is_danger() -> None:
    verdict = scam_rules.check(
        "Enforcement Directorate officer said money laundering case, "
        "stay on the call and tell no one"
    )
    assert verdict.level == "danger"


@pytest.mark.parametrize(
    "text",
    [
        "Hi, LIC policy premium due on 15th. Kindly pay.",
        "Your insurance policy renewal is due, pay the premium online",
        "Dear customer, pay your bill by Friday",
        "Thank you for your courtesy, please pay at the counter",
        "Your phone warranty is ending, pay the renewal fee",
        "Your train ticket is booked, pay at the counter",
        "Pay at the drugstore",
    ],
)
def test_words_that_merely_start_like_a_police_cue_do_not_fire_the_police_pretext(
    text: str,
) -> None:
    verdict = scam_rules.check(text)
    assert "PRETEXT_POLICE" not in verdict.rule_ids
    assert verdict.level != "danger"


@pytest.mark.parametrize(
    "text",
    [
        "Police called, said there is a case, pay 10000 now",
        "Customs officer called, pay the duty now",
        "Pay the court fine now",
        "Pay for the warrant now",
        "Pay the drugs parcel fee now",
        "TRAI officer called, pay the fine now",
        "Pay now, policekaaran vandhanga",
        "Pay now, police-la irundhu call",
    ],
)
def test_police_cue_words_with_endings_still_fire_the_police_pretext(text: str) -> None:
    verdict = scam_rules.check(text)
    assert "PRETEXT_POLICE" in verdict.rule_ids
    assert verdict.level == "danger"


def test_remote_app_alone_is_danger() -> None:
    verdict = scam_rules.check("Please open AnyDesk")
    assert verdict.level == "danger"
    assert verdict.rule_ids == ("ASK_REMOTE_APP",)


def test_single_other_group_is_suspicious() -> None:
    assert scam_rules.check("Share your OTP").level == "suspicious"
    assert scam_rules.check("You won a lottery prize").level == "suspicious"
    assert scam_rules.check("Do not tell anyone about this").level == "suspicious"


def test_pretext_plus_pressure_without_ask_is_suspicious() -> None:
    verdict = scam_rules.check("EB power cut tonight, act urgent and keep it secret")
    assert verdict.level == "suspicious"
    assert "PRETEXT_EB" in verdict.rule_ids
    assert "PRESSURE_URGENT" in verdict.rule_ids


def test_nothing_matched_is_not_sure_with_empty_rules_and_signs() -> None:
    verdict = scam_rules.check("Helloamma, lunch ready")
    assert verdict.level == "not_sure"
    assert verdict.rule_ids == ()
    assert verdict.signs == ()


def test_advice_always_ends_with_family_and_1930_lines() -> None:
    samples = [
        "digital arrest",
        "lottery prize",
        "good morning",
    ]
    for sample in samples:
        verdict = scam_rules.check(sample)
        assert verdict.advice_ta[-2:] == (
            texts_ta.CALL_FAMILY_LINE,
            texts_ta.CALL_1930_LINE,
        )


def test_risky_verdict_without_an_ask_rule_includes_advice_core() -> None:
    for sample in ("digital arrest", "lottery prize"):
        verdict = scam_rules.check(sample)
        assert verdict.level != "not_sure"
        assert not any(rid.startswith("ASK_") for rid in verdict.rule_ids)
        for line in texts_ta.ADVICE_CORE:
            assert line in verdict.advice_ta
        assert verdict.advice_ta == (
            *texts_ta.ADVICE_CORE,
            texts_ta.CALL_FAMILY_LINE,
            texts_ta.CALL_1930_LINE,
        )


def test_link_sent_message_keeps_the_money_ask_and_names_the_link_in_its_advice() -> None:
    # Known gap, accepted: the Tamil send verb alone still reads as a money ask, so a message that
    # only says a link was sent also gets ASK_PAY. Its advice still names the link first.
    verdict = scam_rules.check("லிங்க் அனுப்பியிருக்காங்க, அதை கிளிக் பண்ணுங்க")
    assert "ASK_LINK" in verdict.rule_ids
    assert "ASK_PAY" in verdict.rule_ids
    assert texts_ta.ADVICE_BY_RULE["ASK_LINK"] in verdict.advice_ta


def test_open_the_link_and_update_kyc_is_danger_with_link_advice_first() -> None:
    verdict = scam_rules.check("please open the link and update your KYC")
    assert verdict.level == "danger"
    assert "ASK_LINK" in verdict.rule_ids
    assert "PRETEXT_BANK_KYC" in verdict.rule_ids
    assert verdict.advice_ta[0] == texts_ta.ADVICE_BY_RULE["ASK_LINK"]
    assert not set(texts_ta.ADVICE_CORE) & set(verdict.advice_ta)


@pytest.mark.parametrize("text", ["நான் லிங்க்ட்இன் பார்த்தேன்", "my LinkedIn profile", "linkedin job post"])
def test_linkedin_is_not_a_link_ask(text: str) -> None:
    assert "ASK_LINK" not in scam_rules.check(text).rule_ids


@pytest.mark.parametrize("text", ["send லிங்க்டின் money", "paym லிங்க்டின் ent"])
def test_linkedin_token_does_not_join_neighbours_into_ask_pay(text: str) -> None:
    assert "ASK_PAY" not in scam_rules.check(text).rule_ids


@pytest.mark.parametrize(
    "text",
    [
        "open the link",
        "Open the links below",
        "link ah click pannunga",
        "athu oru linku",
        "linka thirakkunga",
        "லிங்க்",
    ],
)
def test_whole_word_link_is_a_link_ask(text: str) -> None:
    assert "ASK_LINK" in scam_rules.check(text).rule_ids


def test_link_word_before_another_word_does_not_join_across_the_gap() -> None:
    digital_arrest = scam_rules.check("இந்த லிங்க் டிஜிட்டல் கைது")
    assert digital_arrest.level == "danger"
    assert "ASK_LINK" in digital_arrest.rule_ids
    assert "PRETEXT_DIGITAL_ARREST" in digital_arrest.rule_ids
    for text in ("இந்த லிங்க் டிபாசிட் பண்ணுங்க", "இந்த லிங்க் டு ஓபன் பண்ணுங்க"):
        assert "ASK_LINK" in scam_rules.check(text).rule_ids


@pytest.mark.parametrize(
    "text",
    [
        "Your mobile number is linked with account XX1234 at SBI",
        "your number is linked with bank account",
        "linking account",
        "My PAN is linked to Aadhaar",
        "Aadhaar is linked to money laundering",
    ],
)
def test_linked_and_linking_are_not_a_link_ask(text: str) -> None:
    assert "ASK_LINK" not in scam_rules.check(text).rule_ids


def test_a_linked_account_notice_keeps_its_suspicious_level() -> None:
    verdict = scam_rules.check("Your mobile number is linked with account XX1234 at SBI")
    assert verdict.level == "suspicious"


@pytest.mark.parametrize(
    "text",
    [
        "link your Aadhaar with PAN before 31 March",
        "Link Aadhaar to your bank account to get the subsidy",
        "Last date to link PAN with Aadhaar is 31 March",
        "My mobile number link panna sonnanga",
    ],
)
def test_link_used_as_a_verb_is_not_a_link_ask(text: str) -> None:
    assert "ASK_LINK" not in scam_rules.check(text).rule_ids


@pytest.mark.parametrize(
    "text",
    [
        "open the link",
        "click this link",
        "please send the link",
        "link ah click pannunga",
        "linku anuppunga",
        "the link below",
        "இந்த லிங்க் கிளிக் பண்ணுங்க",
    ],
)
def test_link_as_a_noun_still_is_a_link_ask(text: str) -> None:
    assert "ASK_LINK" in scam_rules.check(text).rule_ids


@pytest.mark.parametrize("text", ["click this link", "linku anuppunga"])
def test_link_ask_survives_exact_word_matching(text: str) -> None:
    assert "ASK_LINK" in scam_rules.check(text).rule_ids


def test_advice_lists_each_asked_thing_at_most_twice_in_cue_order() -> None:
    verdict = scam_rules.check("send OTP, install the app, click the link, share Aadhaar urgent")
    asked = [rid for rid in verdict.rule_ids if rid in texts_ta.ADVICE_BY_RULE]
    assert len(asked) > 2
    specific = [line for line in verdict.advice_ta if line in texts_ta.ADVICE_BY_RULE.values()]
    assert specific == [texts_ta.ADVICE_BY_RULE[rid] for rid in asked[:2]]
    assert verdict.advice_ta[:2] == tuple(specific)


def test_next_step_line_is_omitted_when_money_was_asked() -> None:
    paid = scam_rules.check("send money urgently and tell the OTP")
    assert "ASK_PAY" in paid.rule_ids
    assert texts_ta.NEXT_STEP_LINE not in paid.advice_ta
    otp = scam_rules.check("tell me the OTP urgently")
    assert "ASK_PAY" not in otp.rule_ids
    assert otp.advice_ta == (
        texts_ta.ADVICE_BY_RULE["ASK_OTP"],
        texts_ta.NEXT_STEP_LINE,
        texts_ta.CALL_FAMILY_LINE,
        texts_ta.CALL_1930_LINE,
    )


_ASK_RULE_IDS = tuple(cue.rule_id for cue in scam_rules.CUES if cue.group == "ASK")
_RULE_MIXES: tuple[tuple[str, ...], ...] = (
    (),
    ("PRETEXT_POLICE",),
    ("ASK_PAY",),
    ("ASK_LINK",),
    ("ASK_OTP", "ASK_LINK"),
    ("ASK_PAY", "ASK_OTP", "PRESSURE_URGENT"),
    _ASK_RULE_IDS,
    _ASK_RULE_IDS[1:],
)


def test_every_ask_rule_has_a_specific_advice_line_in_both_languages() -> None:
    # BANK_NOTICE is a verdict label with its own advice line, not an ask.
    assert set(texts_ta.ADVICE_BY_RULE) == {*_ASK_RULE_IDS, "BANK_NOTICE"}
    assert set(texts_en.ADVICE_BY_RULE) == {*_ASK_RULE_IDS, "BANK_NOTICE"}
    assert texts_ta.NEXT_STEP_LINE.strip()
    assert texts_en.NEXT_STEP_LINE.strip()


@pytest.mark.parametrize("level", ["danger", "suspicious", "not_sure"])
@pytest.mark.parametrize("rule_ids", _RULE_MIXES)
def test_tamil_and_english_advice_have_the_same_number_of_lines(
    level: str, rule_ids: tuple[str, ...]
) -> None:
    tamil = scam_rules.advice_lines(level, rule_ids, texts_ta)
    english = scam_rules.advice_lines(level, rule_ids, texts_en)
    assert len(tamil) == len(english)
    assert tamil[-2:] == (texts_ta.CALL_FAMILY_LINE, texts_ta.CALL_1930_LINE)
    assert english[-2:] == (texts_en.CALL_FAMILY_LINE, texts_en.CALL_1930_LINE)


def test_not_sure_advice_ignores_the_rule_ids() -> None:
    lines = scam_rules.advice_lines("not_sure", ("ASK_PAY",), texts_en)
    assert lines == (
        texts_en.NOT_SURE_LINE,
        texts_en.CALL_FAMILY_LINE,
        texts_en.CALL_1930_LINE,
    )


def test_advice_lines_for_a_story_only_verdict_is_advice_core() -> None:
    lines = scam_rules.advice_lines("danger", ("PRETEXT_DIGITAL_ARREST",), texts_en)
    assert lines == (*texts_en.ADVICE_CORE, texts_en.CALL_FAMILY_LINE, texts_en.CALL_1930_LINE)


def test_advice_lines_never_use_a_safe_word_in_either_language() -> None:
    for module in (texts_ta, texts_en):
        for line in (*module.ADVICE_BY_RULE.values(), module.NEXT_STEP_LINE):
            assert "safe" not in line.casefold()
            assert "பாதுகாப்பானது" not in line


@pytest.mark.parametrize("rule_id", _ASK_RULE_IDS)
def test_spoken_ta_with_each_specific_first_advice_line_stays_under_400_chars(
    rule_id: str,
) -> None:
    long_signs = tuple("ச" * 90 for _ in range(3))
    advice = scam_rules.advice_lines("danger", (rule_id,), texts_ta)
    spoken = scam_rules._build_spoken_ta(texts_ta.HEADLINES["danger"], long_signs, advice)
    assert advice[0] == texts_ta.ADVICE_BY_RULE[rule_id]
    assert len(spoken) < 400


def test_not_sure_includes_not_sure_line() -> None:
    verdict = scam_rules.check("vanakkam epdi irukinga")
    assert verdict.level == "not_sure"
    assert texts_ta.NOT_SURE_LINE in verdict.advice_ta
    assert verdict.headline_ta == texts_ta.HEADLINES["not_sure"]


def test_spoken_ta_under_400_chars_for_max_match() -> None:
    # Trigger all 20 cues in a single input
    everything = (
        "pay otp install anydesk click aadhaar police digital arrest eb bank "
        "prize job trading refund challan recover urgent dont cut dont tell jail"
    )
    verdict = scam_rules.check(everything)
    assert len(verdict.rule_ids) == len(scam_rules.CUES)
    assert len(verdict.spoken_ta) < 400
    assert "\n" not in verdict.spoken_ta


def test_determinism_across_repeated_calls() -> None:
    sample = "CBI officer பேசுறேன், digital arrest, OTP சொல்லுங்க"
    results = [scam_rules.check(sample) for _ in range(3)]
    assert results[0] == results[1] == results[2]


def test_short_stem_boundary_rule() -> None:
    # 'pin' (3 chars) must not match inside 'shopping'
    assert "ASK_OTP" not in scam_rules.check("I went shopping today").rule_ids
    # 'otp' (3 chars) matches at token start ('otpa')
    assert "ASK_OTP" in scam_rules.check("unga otpa sollunga").rule_ids
    # 'eb' (2 chars) must not match inside 'website'
    assert "PRETEXT_EB" not in scam_rules.check("visit website").rule_ids


def test_verdict_fields_are_tuples_and_signs_match_constants() -> None:
    verdict = scam_rules.check("AnyDesk and OTP urgent")
    assert isinstance(verdict.rule_ids, tuple)
    assert isinstance(verdict.signs, tuple)
    assert isinstance(verdict.advice_ta, tuple)
    assert verdict.headline_ta == texts_ta.HEADLINES[verdict.level]
    assert verdict.signs == tuple(texts_ta.SIGNS[rid] for rid in verdict.rule_ids)
    assert [f.name for f in fields(scam_rules.Verdict)] == [
        "level",
        "rule_ids",
        "signs",
        "headline_ta",
        "advice_ta",
        "spoken_ta",
    ]


def test_word_count_matches_whitespace_split() -> None:
    assert scam_rules.word_count("") == 0
    assert scam_rules.word_count("   ") == 0
    assert scam_rules.word_count("OTP kettaanga") == 2
    assert scam_rules.word_count("Bank KYC OTP urgent") == 4


def test_colloquial_money_word_in_tamil_script_with_police_pretext_is_danger() -> None:
    verdict = scam_rules.check("சிபிஐ அதிகாரி பேசுறேன், உங்க கேஸ் முடிக்க காசு கொடுங்க")
    assert verdict.level == "danger"
    assert "ASK_PAY" in verdict.rule_ids
    assert "PRETEXT_POLICE" in verdict.rule_ids


def test_colloquial_money_word_in_tanglish_with_police_pretext_is_danger() -> None:
    for text in (
        "CBI officer pesuren, case close panna kaasu kodunga",
        "CBI officer pesuren, case close panna kasu kodunga",
    ):
        verdict = scam_rules.check(text)
        assert verdict.level == "danger"
        assert "ASK_PAY" in verdict.rule_ids
        assert "PRETEXT_POLICE" in verdict.rule_ids


def test_advance_payment_request_with_police_pretext_is_danger() -> None:
    for text in (
        "CBI officer pesuren, advance kodutha dhan case close aagum",
        "சிபிஐ அதிகாரி பேசுறேன், அட்வான்ஸ் கொடுத்தா தான் கேஸ் முடியும்",
    ):
        verdict = scam_rules.check(text)
        assert verdict.level == "danger"
        assert "ASK_PAY" in verdict.rule_ids
        assert "PRETEXT_POLICE" in verdict.rule_ids


def test_relative_mentioning_kaasu_alone_is_not_danger() -> None:
    verdict = scam_rules.check("Anna veetuku kaasu kondu varuvaanga")
    assert verdict.level != "danger"


def test_app_inside_unrelated_words_does_not_ask_to_install() -> None:
    for phrase in (
        "I applied for my passport",
        "Doctor appointment tomorrow",
        "Thatha, approve panna sollunga",
        "Happy birthday paati",
    ):
        verdict = scam_rules.check(phrase)
        assert "ASK_INSTALL" not in verdict.rule_ids, phrase
        assert verdict.level != "danger", phrase


def test_short_stem_followed_by_pan_inside_tanglish_verb_is_not_an_id_request() -> None:
    assert "ASK_ID_DETAILS" not in scam_rules.check("approve panna sollunga").rule_ids


def test_app_as_a_whole_word_still_asks_to_install() -> None:
    for phrase in (
        "install AnyDesk app now",
        "app download pannunga",
        "apps install pannu",
        "app-la click pannunga",
        "send me the apk",
    ):
        assert "ASK_INSTALL" in scam_rules.check(phrase).rule_ids, phrase


def test_genuine_app_mention_is_not_danger_without_other_cues() -> None:
    verdict = scam_rules.check(
        "My granddaughter is helping me set up a video calling app on my phone."
    )
    assert verdict.level == "suspicious"
    assert verdict.rule_ids == ("ASK_INSTALL",)


def test_is_greeting_accepts_greetings_in_three_scripts() -> None:
    for phrase in (
        "hi",
        "Hello!",
        "hii",
        "வணக்கம்",
        "Vanakkam",
        "vanakkam hello",
        "namaste",
        "நமஸ்காரம்",
        "hi hello vanakkam",
    ):
        assert scam_rules.is_greeting(phrase), phrase


def test_is_greeting_rejects_longer_or_mixed_messages() -> None:
    for phrase in (
        "",
        "   ",
        "!!!",
        "hi hello vanakkam namaste",
        "hi bank",
        "hi, bank la irunthu call pannanga OTP kettanga",
        "வணக்கம் போன் வந்தது",
        "high",
        "my son called about dinner",
    ):
        assert not scam_rules.is_greeting(phrase), phrase


def test_has_call_context_true_for_call_and_message_descriptions() -> None:
    for phrase in (
        "my son called about dinner",
        "bank la irunthu call pannanga",
        "Someone sent me an SMS",
        "வங்கியிலிருந்து போன் வந்தது",
        "வாட்ஸ்அப்பில் ஒரு செய்தி வந்தது",
        "courier guy asked for money",
        "police officer",
    ):
        assert scam_rules.has_call_context(phrase), phrase


def test_has_call_context_false_for_everyday_chat_and_empty_text() -> None:
    for phrase in (
        "",
        "   ",
        "இன்னைக்கு ரொம்ப வெயில், பேரன் கல்யாணம் அடுத்த வாரம்",
        "The weather is very hot today",
        "innaikku romba veyil, perran kalyanam adutha vaaram",
        "what should I cook for lunch",
    ):
        assert not scam_rules.has_call_context(phrase), phrase


def test_greeting_and_context_text_keep_their_check_verdicts() -> None:
    assert scam_rules.check("hi").level == "not_sure"
    assert scam_rules.check("my son called about dinner").level == "not_sure"
    assert scam_rules.check("hi, bank la irunthu call pannanga OTP kettanga").level != "not_sure"


def test_payment_made_true_for_paid_phrases_in_three_scripts() -> None:
    for phrase in (
        "OTP sonnen, 20000 anuppiten",
        "20000 anuppitten sir",
        "I paid the electricity bill",
        "I have already paid them",
        "Transferred 5000 to the account",
        "I sent money to him",
        "sent the money yesterday",
        "gpay pannitten",
        "PhonePe panniten",
        "upi pannitten",
        "பணம் அனுப்பிட்டேன்",
        "நேற்று பணம் அனுப்பினேன்",
        "கட்டிட்டேன்",
        "போட்டுட்டேன் சார்",
    ):
        assert scam_rules.payment_made(phrase), phrase


def test_payment_made_true_when_sent_is_followed_by_an_amount() -> None:
    for phrase in (
        "I already sent 20000",
        "sent 20000 to the bank account",
        "transferred Rs 5000",
        "I sent Rs. 5000 to him",
        "sent rs.5000 yesterday",
        "sent ₹5,000",
        "sent ₹ 5,000 to them",
        "Sent 2000 rupees",
        "sent INR 10000",
        "paid 2000 through gpay",
    ):
        assert scam_rules.payment_made(phrase), phrase


def test_payment_made_false_when_sent_is_not_followed_by_an_amount() -> None:
    for phrase in (
        "sent a message",
        "he sent me a link",
        "they sent OTP",
        "sent",
        "send 20000 now",
        "20000 sent",
        "unpaid bill, prepaid card",
    ):
        assert not scam_rules.payment_made(phrase), phrase


def test_payment_made_false_for_scam_descriptions_without_payment_words() -> None:
    for phrase in (
        "",
        "   ",
        "Bank KYC blocked share OTP now",
        "digital arrest CBI call send money now",
        "please pay the fine",
        "unpaid bill, prepaid card",
        "gpay number kettanga",
        "வங்கியிலிருந்து போன் செய்து OTP கேட்டார்கள்",
    ):
        assert not scam_rules.payment_made(phrase), phrase


def test_paid_stems_are_unique_and_pre_normalised() -> None:
    assert len(set(scam_rules.PAID_STEMS)) == len(scam_rules.PAID_STEMS)
    for stem in scam_rules.PAID_STEMS:
        assert stem == scam_rules.normalise_stem(stem), stem


def test_payment_made_does_not_change_the_verdict() -> None:
    text = "OTP sonnen, 20000 anuppiten"
    before = scam_rules.check(text)
    scam_rules.payment_made(text)
    assert scam_rules.check(text) == before
    assert before.level != "not_sure"
    assert scam_rules.check("I paid the school fees").level == "not_sure"


@pytest.mark.parametrize(
    "text",
    [
        "Naan call cut panna poren, appuram pesuren",
        "Amma call cut pannaadha, naan thirumba kooptren",
        "Amazon delivery boy called, parcel with drugstore medicines arriving",
        "News: customs seized a drug parcel at Chennai airport today",
        "My cousin got a job in Mumbai police, he called to share the news",
        "Mumbai police",
        "மும்பை போலீஸ்",
        "போலீஸ் பாஸ்போர்ட் வெரிஃபிகேஷனுக்கு வந்தாங்க, ஆதார் கார்டு காப்பி கேட்டாங்க",
    ],
)
def test_harmless_text_with_digital_arrest_lookalikes_is_not_danger(text: str) -> None:
    assert scam_rules.check(text).level != "danger"


@pytest.mark.parametrize(
    "text",
    [
        "Video call ah cut pannaama irunga",
        "call a cut pannama iruka sonnanga",
        "கால கட் பண்ணாம இருக்கணும்னு சொன்னாங்க",
    ],
)
def test_telling_someone_not_to_cut_the_call_is_a_digital_arrest_cue(text: str) -> None:
    assert "PRETEXT_DIGITAL_ARREST" in scam_rules.check(text).rule_ids
    assert scam_rules.check(text).level == "danger"


def test_drugs_parcel_and_mumbai_police_raise_suspicion_not_solo_danger() -> None:
    for text in ("drug parcel in your name", "Mumbai police officer", "போதைப்பொருள் பார்சல்"):
        verdict = scam_rules.check(text)
        assert "PRETEXT_POLICE" in verdict.rule_ids, text
        assert "PRETEXT_DIGITAL_ARREST" not in verdict.rule_ids, text


def test_payment_made_false_when_the_payment_is_negated() -> None:
    for phrase in (
        "Your electricity bill was not paid, power will be disconnected tonight",
        "I never paid them",
        "I didn't pay, I have not sent 5000",
        "he didn't sent 20000",
        "money was not transferred",
        "bill wasnt paid",
    ):
        assert not scam_rules.payment_made(phrase), phrase
    assert scam_rules.payment_made("I did not hesitate and paid them")


@pytest.mark.parametrize(
    "text",
    [
        "A CBI officer said stay on the call and do not tell anyone",
        "police officer nu sonnanga, yaarkittayum solla kudathu",
        "மும்பை போலீஸ் ஆபீசர் வீடியோ கால்ல உக்காருங்கன்னார், வீட்ல யார்கிட்டயும் சொல்லக்கூடாது",
    ],
)
def test_police_story_with_stay_on_call_or_secrecy_is_the_digital_arrest_pattern(
    text: str,
) -> None:
    assert scam_rules.check(text).level == "danger"


def test_digital_arrest_pattern_needs_both_a_police_story_and_a_pressure_cue() -> None:
    assert scam_rules.check("Police officer called about my complaint").level == "suspicious"
    assert scam_rules.check("Please stay on the call, do not tell anyone").level != "danger"


@pytest.mark.parametrize(
    "text",
    [
        "Dear Customer, your e-statement is ready. This message is confidential.",
        "Dear customer, your policy renewal is due. Keep your policy number confidential.",
        "I called customer care, they said please hold the line",
        "Jio customer care la hold the line sonnaanga",
        "LIC agent said policy details are confidential",
        "Our society secretary said a courier came for you",
        "Your parcel is out for delivery. Keep this confidential.",
        "Gift parcel vandhuchu, amma kitta solladha surprise",
    ],
)
def test_bank_insurer_and_delivery_boilerplate_is_not_danger(text: str) -> None:
    assert scam_rules.check(text).level != "danger"


@pytest.mark.parametrize("word", ["customer", "policy", "secretary", "courtesy", "parcel"])
def test_everyday_words_fire_no_cue_used_by_the_digital_arrest_pattern(word: str) -> None:
    text = f"the {word} said hello"
    tokens = scam_rules.normalise_tokens(text)
    compact = "".join(tokens)
    assert not scam_rules._has_authority(set(), tokens)
    assert not scam_rules._has_pressure(set(), tokens, compact)


def test_secret_counts_as_pressure_only_as_a_whole_word() -> None:
    assert scam_rules.check("CBI officer said keep it secret").level == "danger"
    assert scam_rules.check("CBI officer said it secretly").level == "danger"
    assert scam_rules.check("CBI officer spoke to the society secretary").level != "danger"


def test_a_bare_yaarukittayum_is_not_secrecy_but_with_solla_it_is() -> None:
    assert "PRESSURE_SECRET" not in scam_rules.check("yaarukittayum paesinaen").rule_ids
    assert scam_rules.check("police nu sonnanga, yaarukittayum solla kudathu").level == "danger"


def test_payment_made_false_after_not_yet_or_not_even() -> None:
    for phrase in ("I have not yet paid", "haven't even paid", "I still have not paid"):
        assert not scam_rules.payment_made(phrase), phrase


# --- Real bank notifications are not Danger -------------------------------------------------

BANK_NOTICE_TEXTS = [
    "Sent Rs.265.00\nFrom HDFC Bank A/C *4058\nTo Day to Day\nOn 12/12/26\nRef 671291871923\n"
    "Not You?\nCall 18002586161/SMS BLOCK UPI to 7308080808",
    "Your OTP for login is 482913. Do not share it with anyone. - SBI",
    "Rs 500 debited from your A/c XX1234 on 12-12-26. Avl Bal Rs 10,000. Not you? Call 18001234",
    "Rs.2,000 credited to A/c XX5678 by UPI Ref 123456789012",
    "482913 is your OTP for Amazon login. Do not share it with anyone",
    "உங்கள் OTP 482913. யாருடனும் பகிர வேண்டாம்",
    "SBI never calls you for OTP. Your OTP is 482913, do not share",
    "Rs 1,250 spent on your card XX9876 at Big Bazaar. Txn id 998877. "
    "If not done by you call 18001112222",
    "Rs 700 withdrawn from A/c *1234. Available balance Rs 3,000.",
    "Your one time password for transaction is 4821. Valid for 10 minutes. Never share it.",
    "Dear customer, 123456 is the OTP for your UPI payment. It expires in 5 minutes.",
    "ஓடிபி 482913 உங்கள் வங்கி பரிவர்த்தனைக்கு. யாரிடமும் சொல்ல வேண்டாம்",
]


@pytest.mark.parametrize("text", BANK_NOTICE_TEXTS)
def test_bank_notification_is_not_sure_with_bank_notice_rule(text: str) -> None:
    verdict = scam_rules.check(text)
    assert verdict.level == "not_sure"
    assert verdict.rule_ids == ("BANK_NOTICE",)
    assert verdict.signs == (texts_ta.SIGNS["BANK_NOTICE"],)


def test_bank_notice_verdict_has_its_own_advice_then_family_and_1930() -> None:
    verdict = scam_rules.check(BANK_NOTICE_TEXTS[1])
    assert verdict.advice_ta == (
        texts_ta.ADVICE_BY_RULE["BANK_NOTICE"],
        texts_ta.CALL_FAMILY_LINE,
        texts_ta.CALL_1930_LINE,
    )
    english = scam_rules.advice_lines(verdict.level, verdict.rule_ids, texts_en)
    assert english == (
        texts_en.ADVICE_BY_RULE["BANK_NOTICE"],
        texts_en.CALL_FAMILY_LINE,
        texts_en.CALL_1930_LINE,
    )
    assert texts_ta.NOT_SURE_LINE not in verdict.advice_ta
    assert verdict.headline_ta == texts_ta.HEADLINES["not_sure"]
    assert verdict.advice_ta[0] in verdict.spoken_ta


# Look-alikes that must NOT become a bank notice. Each one lacks a part of the pattern or carries
# a request that a real automatic message never makes.
NOT_BANK_NOTICE_TEXTS = [
    # a transaction word and an account word, but no alert marker
    "I sent Rs 500 to my friend's account",
    "Rs 500 debited, thanks for shopping with us",
    "he paid the bill from his card",
    # an account word and a toll-free number, but no transaction verb
    "Your card is blocked. Call 18001234567 to unblock it",
    "Sir your account will be blocked, call 18001234567 now and update KYC",
    # OTP word without a code, or a code of the wrong length
    "The OTP is your secret, do not share it",
    "Your OTP is 12. Do not share it with anyone",
    "Your OTP is 123456789. Do not share it with anyone",
    "OTP 482913",
    # a code but no delivery phrase
    "OTP 4821 vandhuchu, adha sollunga",
    "I got the OTP 482913 yesterday",
    # a fake alert that carries a link, an app, details, or another story
    "Your A/c XX1234 debited Rs 5000. Not you? click http://bit.ly/abc to block",
    "Your OTP is 482913. Tap the link bit.ly/xyz to cancel",
    "Rs 5000 debited. Install AnyDesk to get refund",
    "Rs 5000 debited from A/c XX1234 Ref 99887. Download the app to block it",
    "Your OTP is 482913. Send your Aadhaar and PAN details to confirm",
    "Rs 5000 credited to your account by mistake. Ref 12345. Please send it back",
    "Prize money Rs 50000 credited to your account Ref 12345. Call 18001234567",
    # the code is requested from the reader
    "Your account will be blocked. Share the OTP 482913 with our executive to stop it",
    "Your OTP is 482913. Tell it to our executive",
    "Your OTP is 482913. Do not worry, share it with our executive",
    "Your OTP is 482913. Please give it to the officer",
    "Your OTP is 482913. Forward it to this number",
    "Your OTP is 482913. Do not share it. The caller will verify, so read it out to him",
    "Tell me the OTP, it is your OTP for login 482913",
    "Your OTP is 482913. OTP sollunga",
    "Your OTP is 482913. adha sollunga",
    "Your OTP is 482913. otp kudunga sir",
    "உங்கள் OTP 482913. உடனே சொல்லுங்க",
    "உங்கள் OTP 482913. அதை அனுப்புங்கள்",
]


@pytest.mark.parametrize("text", NOT_BANK_NOTICE_TEXTS)
def test_look_alikes_are_not_a_bank_notice(text: str) -> None:
    assert "BANK_NOTICE" not in scam_rules.check(text).rule_ids


@pytest.mark.parametrize(
    ("text", "level"),
    [
        (
            "Your A/c XX1234 debited Rs 5000. Not you? click http://bit.ly/abc to block",
            "suspicious",
        ),
        (
            "Your account will be blocked. Share the OTP 482913 with our executive to stop it",
            "danger",
        ),
        ("Rs 5000 debited. Install AnyDesk to get refund", "danger"),
        ("OTP 4821 vandhuchu, adha sollunga", "suspicious"),
    ],
)
def test_fake_alerts_keep_their_normal_level(text: str, level: str) -> None:
    assert scam_rules.check(text).level == level


def test_a_negated_share_in_a_real_otp_sms_does_not_count_as_a_request() -> None:
    for text in (
        "Your OTP is 482913. Do not share or tell it to anyone",
        "Your OTP is 482913. Please don't share it. Never tell anyone",
        "Your OTP is 482913. Valid for 5 minutes. Not to be shared, never ever share it",
        "Your OTP for login is 482913. share panna vendam",
    ):
        assert scam_rules.check(text).rule_ids == ("BANK_NOTICE",), text


# --- A caller asking for an OTP is Danger ---------------------------------------------------


@pytest.mark.parametrize(
    "text",
    [
        "Someone called and ask me to share my OTP",
        "a man called from bank and asked my OTP",
        "Bank la irundhu call panni OTP ketanga",
        "போன் பண்ணி OTP கேட்டாங்க",
        "caller asked for the OTP I received",
        "they are calling me and want my OTP",
        "they are calling me and asking OTP",
        "I got a call from SBI asking for OTP",
        "he rang me and wanted the OTP",
        "Phone call vandhuchu, OTP venum nu sonnanga",
        "phone pannanga OTP ketanga",
        "kooptanga, OTP sollunga nu",
        "அழைப்பு வந்தது, OTP சொல்லுங்கனு கேட்டாங்க",
        "அழைத்து OTP கேட்டார்கள்",
    ],
)
def test_a_call_that_asks_for_an_otp_is_danger(text: str) -> None:
    verdict = scam_rules.check(text)
    assert verdict.level == "danger"
    assert "ASK_OTP" in verdict.rule_ids


@pytest.mark.parametrize(
    ("text", "level"),
    [
        ("I got the OTP", "suspicious"),
        ("please call me", "not_sure"),
        ("my son called about dinner", "not_sure"),
        ("OTP vandhuchu", "suspicious"),
        ("OTP போன்ற விவரம் கேட்டாங்க", "suspicious"),
        ("I need the OTP for the calendar app", "suspicious"),
        ("OTP kettanga, recall pannunga", "suspicious"),
    ],
)
def test_otp_without_a_call_word_keeps_its_level(text: str, level: str) -> None:
    assert scam_rules.check(text).level == level


def test_call_word_without_an_otp_ask_does_not_raise_the_level() -> None:
    for text in ("Bank la irundhu call vandhuchu", "வங்கியிலிருந்து போன் வந்தது"):
        verdict = scam_rules.check(text)
        assert "ASK_OTP" not in verdict.rule_ids
        assert verdict.level != "danger"


@pytest.mark.parametrize(
    "text",
    [
        "I got the OTP, please call me back",
        "I will call my son and ask about this OTP",
        "call me when you get the OTP",
        "OTP vandha call pannu",
        "phone call me about the OTP",
    ],
)
def test_asking_someone_to_call_is_not_a_caller_rule_danger(text: str) -> None:
    # A request to call, or a plan to call, does not say someone contacted the reader.
    assert scam_rules.check(text).level != "danger"


def test_caller_context_beats_the_bank_notice_rule() -> None:
    verdict = scam_rules.check(
        "Your OTP is 482913. Do not share it. A man called me and asked the OTP"
    )
    assert verdict.level == "danger"
    assert "BANK_NOTICE" not in verdict.rule_ids


def test_a_plain_otp_sms_without_a_caller_stays_a_bank_notice() -> None:
    verdict = scam_rules.check("Your OTP is 482913. Do not share it with anyone")
    assert verdict.rule_ids == ("BANK_NOTICE",)


# --- Scams styled as bank alerts keep at least their normal level ---------------------------

_LEVEL_ORDER = {"not_sure": 0, "suspicious": 1, "danger": 2}

ALERT_STYLED_SCAMS = [
    (
        "Rs 20000 credited to your account XX1234 by mistake ref 1234, "
        "transfer it back immediately",
        "danger",
    ),
    (
        "Rs 20000 credited to your account XX1234 by mistake ref 1234, "
        "kindly pay back the amount via UPI to 9876543210",
        "suspicious",
    ),
    (
        "Rs 20000 credited to your account XX1234 by mistake. Ref 12345. "
        "Please return the money to 9876543210",
        "not_sure",
    ),
    (
        "Rs 2500 debited from A/c XX1234 ref 12. Pay Rs 99 penalty now to 9876543210 "
        "or account freeze",
        "danger",
    ),
    (
        "482913 is your OTP for login. Our bank officer will call you, "
        "please confirm the OTP to him",
        "danger",
    ),
    ("Your OTP is 482913. Do not share with anyone except our bank executive", "danger"),
    (
        "Dear customer 482913 is your OTP. Do not share. Our officer will call you to confirm it",
        "suspicious",
    ),
    (
        "Your SBI account XX1234 debited Rs 10 ref 33. KYC expired, account will be blocked "
        "in 24 hours, update immediately",
        "suspicious",
    ),
    (
        "Rs 5000 debited from A/c XX1234. Not you? Call 9876543210 immediately or your account "
        "will be blocked",
        "suspicious",
    ),
    (
        "Rs 10000 sent from your A/c XX4321 ref 22. If not you, call customer care 9876543210 "
        "urgently, do not tell anyone",
        "suspicious",
    ),
    (
        "Rs 49999 debited from your card XX4058 ref 998. To cancel, call 9876543210 "
        "and say the OTP",
        "suspicious",
    ),
    (
        "Your a/c XX1234 will be blocked today, KYC pending. Rs 1 debited ref 4455. "
        "Call 9876543210",
        "suspicious",
    ),
]


@pytest.mark.parametrize(("text", "base_level"), ALERT_STYLED_SCAMS)
def test_a_scam_styled_as_a_bank_alert_is_not_a_bank_notice(text: str, base_level: str) -> None:
    verdict = scam_rules.check(text)
    assert "BANK_NOTICE" not in verdict.rule_ids
    assert _LEVEL_ORDER[verdict.level] >= _LEVEL_ORDER[base_level]


@pytest.mark.parametrize(
    "text",
    [
        "Rs 500 debited from your A/c XX1234 ref 12. Do not transfer money to anyone",
        "482913 is your OTP. Do not say it to anyone",
    ],
)
def test_a_negated_transfer_or_pay_warning_does_not_block_a_bank_notice(text: str) -> None:
    assert scam_rules.check(text).rule_ids == ("BANK_NOTICE",)


# --- Caller rule edge cases -----------------------------------------------------------------


@pytest.mark.parametrize(
    "text",
    [
        "போன்ல OTP வரலை",
        "Amma call panni sonnanga OTP yaarukum sollaadhe nu",
        "அம்மா போன் பண்ணி OTP யாருக்கும் சொல்லாதே என்றார்",
        "Someone called and said do not share the OTP with anyone",
        "அழைப்பு வந்தது, OTP யாருக்கும் சொல்ல வேண்டாம் என்றார்கள்",
        "A man called and told me never share your OTP",
        "I called customer care about my OTP",
        "customer care ku call panni kettaen OTP vara illai",
        "naan call panni OTP kettaen",
        "I rang customer care and asked about the OTP",
    ],
)
def test_the_caller_rule_does_not_fire_on_a_warning_or_my_own_call(text: str) -> None:
    assert scam_rules.check(text).level != "danger"


@pytest.mark.parametrize(
    "text",
    [
        "போன்ல OTP கேட்டாங்க",
        "phone la OTP ketta anga, call panni",
        "Someone called me and asked the OTP",
        "he called me and wanted my OTP",
        "a man called me, asked for OTP",
        "they rang me and asked OTP",
    ],
)
def test_the_caller_rule_still_fires_on_an_incoming_call_asking_for_otp(text: str) -> None:
    assert scam_rules.check(text).level == "danger"


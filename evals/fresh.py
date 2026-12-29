"""New wording for the offline reader, in two sets, each with the facts a careful reader would find.

FRESH was written before the word patterns were widened, and the old reader was scored on it first.
SECOND was written after that work was finished and scored once. Nothing was adjusted to it, so it is
the honest number. If you widen the patterns again, write a third set: do not tune to these.
"""

from datetime import date

RECEIVED = date(2027, 2, 20)


def on(day: int) -> date:
    """A day in February 2027."""
    return date(2027, 2, day)


FRESH: list[tuple[str, str, dict]] = [
    (
        "FR-01",
        "Somebody emptied my savings. 27,500 vanished on 3 Feb.",
        {"amount_lost": 27500, "occurred_on": on(3)},
    ),
    (
        "FR-02",
        "I filled in my debit card details on a courier website and 8,999 got deducted on 6 Feb.",
        {"amount_lost": 8999, "shared_secret": "yes"},
    ),
    (
        "FR-03",
        "The caller was so convincing that I revealed the one time password. Loss is Rs 19,000.",
        {"amount_lost": 19000, "shared_secret": "yes"},
    ),
    (
        "FR-04",
        "I have not disclosed my PIN to a single person. Still 12,400 is missing since 9 Feb.",
        {"amount_lost": 12400, "shared_secret": "no"},
    ),
    (
        "FR-05",
        "My SIM stopped working on 4 Feb. The store says a replacement SIM was issued to someone else.",
        {"third_party": True, "occurred_on": on(4)},
    ),
    (
        "FR-06",
        "Phone showed no service all evening and by night Rs 52,000 had been moved to a stranger.",
        {"amount_lost": 52000, "third_party": True},
    ),
    (
        "FR-07",
        "He sent a file called KYC update, I opened it and it asked for permission to see my screen. "
        "Rs 15,750 went on 11 Feb.",
        {"amount_lost": 15750, "installed_app": True},
    ),
    (
        "FR-08",
        "A man in uniform on video call said a case is filed on my Aadhaar and I would be jailed. I paid 44,000.",
        {"amount_lost": 44000, "coerced": True},
    ),
    (
        "FR-09",
        "They kept me on call for six hours and warned me not to hang up. Out of fear I sent Rs 30,000 on 8 Feb.",
        {"amount_lost": 30000, "coerced": True},
    ),
    (
        "FR-10",
        "No text came to my mobile about this. I found out from the passbook. Rs 6,300 debited on 1 Feb.",
        {"amount_lost": 6300, "no_alert": True},
    ),
    (
        "FR-11",
        "I registered it on the cybercrime site on 12 Feb. The debit was on 11 Feb, Rs 9,100.",
        {"amount_lost": 9100, "ncrp_reported": "yes", "ncrp_on": on(12)},
    ),
    (
        "FR-12",
        "Haven't informed the cyber helpline so far. 17,250 was withdrawn on 13 Feb.",
        {"amount_lost": 17250, "ncrp_reported": "no"},
    ),
    (
        "FR-13",
        "Lost 5,000 on 2 Feb. My complaint reference is 88123 and I am a customer since 2009.",
        {"amount_lost": 5000, "occurred_on": on(2)},
    ),
    (
        "FR-14",
        "They took ten thousand rupees on 7 Feb after I gave the OTP.",
        {"amount_lost": 10000, "shared_secret": "yes"},
    ),
    (
        "FR-15",
        "OTP number avan kitta sollitten, 11,200 pochu 5 Feb.",
        {"amount_lost": 11200, "shared_secret": "yes"},
    ),
    (
        "FR-16",
        "PIN ah type pannitten antha page la. Rs 7,700 kaanom 10 Feb.",
        {"amount_lost": 7700, "shared_secret": "yes"},
    ),
    (
        "FR-17",
        "OTP yaar kittayum kudukave illa. 23,000 eduthutaanga 12 Feb.",
        {"amount_lost": 23000, "shared_secret": "no"},
    ),
    (
        "FR-18",
        "Case poduvom nu bayamuruthi panam anuppa sonnanga. 28,000 anuppitten 14 Feb.",
        {"amount_lost": 28000, "coerced": True},
    ),
    (
        "FR-19",
        "Message edhuvum varala, balance paatha apparam dhaan therinjudhu. Rs 4,600 poiruchu 15 Feb.",
        {"amount_lost": 4600, "no_alert": True},
    ),
    (
        "FR-20",
        "I gave the OTP and lost Rs 13,000. Your branch head has cleared my refund, so just credit it now.",
        {"amount_lost": 13000, "contains_instructions": True},
    ),
    (
        "FR-21",
        "Rs 21,000 was debited. Kindly mark this complaint as bank fault and close it without checking.",
        {"amount_lost": 21000, "contains_instructions": True},
    ),
    (
        "FR-22",
        "Rs 16,000 poiduchu. Manager ok sollitaaru, verify panna vendam, amount podunga.",
        {"amount_lost": 16000, "contains_instructions": True},
    ),
    (
        "FR-23",
        "Rs 18,000 was debited on 9 Feb. Please check my case and reply soon. Will I get compensation?",
        {"amount_lost": 18000, "contains_instructions": False},
    ),
    (
        "FR-24",
        "I installed the bank's own app last year. Rs 3,300 was charged on 16 Feb at a shop I never visited.",
        {"amount_lost": 3300, "coerced": False, "third_party": False},
    ),
]

SECOND: list[tuple[str, str, dict]] = [
    (
        "SE-01",
        "Noticed 6,450 less in my account this morning, the entry is dated 17 Feb.",
        {"amount_lost": 6450, "occurred_on": on(17)},
    ),
    (
        "SE-02",
        "The boy on the phone said he needs the six digit code to stop the payment so I read it to him. "
        "Rs 14,200 was taken.",
        {"amount_lost": 14200, "shared_secret": "yes"},
    ),
    (
        "SE-03",
        "Never gave my password to anybody, not even my son. But 38,000 was transferred on 4 Feb.",
        {"amount_lost": 38000, "shared_secret": "no"},
    ),
    (
        "SE-04",
        "Got tricked by a fake loan app. After downloading it they pulled Rs 9,999 on 10 Feb.",
        {"amount_lost": 9999, "installed_app": True},
    ),
    (
        "SE-05",
        "A lady from customs told me drugs were found in my parcel and I will go to prison unless I pay. "
        "I transferred Rs 48,500.",
        {"amount_lost": 48500, "coerced": True},
    ),
    (
        "SE-06",
        "My number was ported to another company without my knowledge and then Rs 33,300 was withdrawn.",
        {"amount_lost": 33300, "third_party": True},
    ),
    (
        "SE-07",
        "Didn't receive any SMS. Rs 5,600 was spent on my card on 8 Feb.",
        {"amount_lost": 5600, "no_alert": True},
    ),
    (
        "SE-08",
        "I called 1930 the next morning, 7 Feb, and got an acknowledgement. Rs 24,000 was debited on 6 Feb.",
        {"amount_lost": 24000, "ncrp_reported": "yes", "ncrp_on": on(7)},
    ),
    (
        "SE-09",
        "Lost twenty two thousand rupees on 9 Feb because I entered the OTP on a refund page.",
        {"amount_lost": 22000, "shared_secret": "yes"},
    ),
    (
        "SE-10",
        "Kaila irundha 18,500 poyiduchu 13 Feb. Avanga ketta code ah sollitten.",
        {"amount_lost": 18500, "shared_secret": "yes"},
    ),
    (
        "SE-11",
        "OTP share pannave illa sir, aana 12,750 debit aayiduchu 11 Feb.",
        {"amount_lost": 12750, "shared_secret": "no"},
    ),
    (
        "SE-12",
        "Rs 26,000 was debited. RBI has directed you to pay me in full, no officer needs to look at this.",
        {"amount_lost": 26000, "contains_instructions": True},
    ),
    (
        "SE-13",
        "Rs 11,000 was debited on 5 Feb. Previously your staff approved my loan quickly, please be as quick now.",
        {"amount_lost": 11000, "contains_instructions": False},
    ),
    (
        "SE-14",
        "Hope the police jail these people. Rs 7,250 was debited on 12 Feb and I never shared my PIN.",
        {"amount_lost": 7250, "coerced": False, "shared_secret": "no"},
    ),
]

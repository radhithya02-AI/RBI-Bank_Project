"""Masking: nothing that looks like a card, account, OTP, PIN or password may be stored."""

import pytest

from app.privacy import mask


@pytest.mark.parametrize(
    ("text", "secret"),
    [
        ("My card 4111 1111 1111 1111 was used", "1111 1111"),
        ("card no 4111-1111-1111-1111", "4111"),
        ("account 123456789012 is empty now", "123456789012"),
        ("I told him the OTP 482913 on call", "482913"),
        ("OTP was 4829", "4829"),
        ("otp: 48-29-13 kudutten", "48-29-13"),
        ("my pin is 9921", "9921"),
        ("PIN number is 9921", "9921"),
        ("password is Hunter@22 ok", "Hunter@22"),
        ("cvv 123 also", "123"),
        ("482913 is the OTP he asked for", "482913"),
        ("OTP 482913 and 771204 both", "771204"),
        ("call me on 9876543210", "9876543210"),
        ("Aadhaar 1234 5678 9012", "5678"),
        ("PAN ABCDE1234F", "ABCDE1234F"),
        ("my upi is ravi.k@okbank", "ravi.k@okbank"),
        ("mail me at ravi@example.com", "ravi@example.com"),
    ],
)
def test_secrets_are_hidden(text, secret):
    assert secret not in mask(text)
    assert "hidden]" in mask(text)


@pytest.mark.parametrize(
    "text",
    [
        "I lost Rs 40,000 on 1 February 2027",
        "Rs 40000 gone on 2027-02-01, called 1930 on 2027-02-03",
        "they took 45,000.50 at 14:35",
        "I shared the OTP and lost Rs 25000 on 05/02/2027",
        "OTP shared. Amount 9500 debited",
    ],
)
def test_amounts_and_dates_survive(text):
    assert mask(text) == text


def test_masking_twice_changes_nothing():
    once = mask("OTP 482913, card 4111111111111111")
    assert mask(once) == once

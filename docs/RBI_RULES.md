# RBI rules this project implements

Source of truth: Reserve Bank of India (Commercial Banks - Responsible Business Conduct) Third Amendment Directions, 2026, dated 24 June 2026
https://www.rbi.org.in/Scripts/NotificationUser.aspx?Id=13543

These are plain-language summaries, not the official text. The app must link to the source beside every citation. If this file and RBI's text differ, RBI's text wins.

We compared this file with the full text on RBI's page, paragraph by paragraph, on 29 December 2026. That is not a legal review.

## Scope
- Applies to electronic banking transactions (EBTs) on or after 1 January 2027 [para 3(2)].
- Covers commercial banks. This document excludes small finance, payments, regional rural and local area banks. For those, the app returns OUT_OF_SCOPE and tells the user that separate directions may apply.

## Definitions
| Para | Meaning |
|---|---|
| 4(15A) | A fraudulent EBT covers three things: a third party using credentials obtained by fraud, a customer approving under coercion or duress, or an unauthorised EBT |
| 4(20B) | Bank negligence: missing safety systems, missing mandatory alerts, no 24x7 reporting channel, not acting on a customer's notice, or a malfunction, breach or internal fraud |
| 4(20C) | Customer negligence: careless use of PIN, password or OTP, not notifying promptly, ignoring a specific and clear scam warning, installing malicious apps, or not updating contact details |
| 4(25A) | Shadow reversal: a temporary credit the customer cannot spend, but which stops interest and charges |
| 4(26.1A) | Third-party breach: the fault is with neither bank nor customer, for example a payment app, aggregator, gateway or telecom company |

## Duties and liability
| Para | Rule |
|---|---|
| 76D | Instant SMS alert is mandatory for EBTs above Rs 500. At or below Rs 500 it is the bank's choice |
| 76E | Email alert for every EBT where the bank has the email address |
| 76H | Record the date and time of alert delivery and of any customer response |
| 76I | Register every report as a complaint; send an immediate acknowledgement with number, date and time |
| 76J | Act promptly to stop further unauthorised EBTs; advise the customer to also report to the cyber crime portal or 1930 |
| 76K | The bank carries the burden of proving customer liability, and must classify each complaint |
| 76L | Bank negligence: zero customer liability and reversal, reported or not |
| 76M | Third-party breach: zero liability and reversal if reported to the bank within 5 calendar days of occurrence. Later than that: the bank's own policy decides |
| 76N | Customer negligence: the customer bears the loss until reporting, except what 76T compensates |
| 76O | Loss from unauthorised transactions after the report is borne by the bank |
| 76P | The bank may waive customer liability at its discretion |
| 76Q | Decide and respond within the bank's policy limit, never beyond 45 calendar days (domestic) or 60 (cross-border) from receipt of the complaint |
| 76R | Reversals are value-dated to the original date. For credit cards, shadow reversal within 5 calendar days of the customer's notification |
| 76S | If customer liability is established, give the reason and supporting details |

## Small-value compensation [76T, 76U]
ALL of these must be true:
1. The case falls under customer negligence (76N).
2. The victim is an individual, including a sole proprietor.
3. Gross loss is Rs 50,000 or less.
4. The loss is established as bona fide under the bank's process.
5. Reported to the bank within 5 calendar days of occurrence.
6. Also reported to the National Cyber Crime Reporting Portal or 1930 within 5 calendar days of occurrence.
7. Never compensated before under this scheme, at any bank, alone or as a joint holder. On a joint account only one holder may claim.
8. The fraud occurred within one year from 1 January 2027.

    net_loss     = gross_loss - recoveries
    compensation = min(85% of net_loss, Rs 25,000)

Payment is due within 5 calendar days of receiving the customer's application [76T(5)].

### Who funds it [76T(2)]
| Case | RBI | Customer's bank | Beneficiary bank |
|---|---|---|---|
| Domestic, net loss below Rs 29,412 | 65% of net loss | 10% | 10% |
| Domestic, Rs 29,412 to Rs 50,000 | Rs 19,118 | Rs 2,941 | Rs 2,941 |
| Cross-border, below Rs 29,412 | 65% of net loss | 20% | none |
| Cross-border, Rs 29,412 to Rs 50,000 | Rs 19,118 | Rs 5,882 | none |

Several beneficiary banks share their part in proportion to the amount first credited to each.

### Recovery after compensation was paid [76T(3)]
    new_net            = gross_loss - total_recoveries
    new_compensation   = min(85% of new_net, 25,000)
    extra_to_customer  = recovery + new_compensation - compensation_already_paid

The rest of the recovery goes back to the funders: each gets (old share - new share).
If extra_to_customer is negative, do not decide: send to an officer.

## Our own reading, not RBI's words
- An unknown screen sharing app counts as a malicious app under 4(20C).
- A duplicate SIM counts as a telecom company's fault under 4(26.1A).
- Both are only suggestions. The officer confirms who was at fault.

## Unclear points: never guess, always send to an officer
| Topic | Our working assumption |
|---|---|
| Counting 5 calendar days | Occurrence date is day 0, and day 5 still qualifies. Show this assumption in the UI |
| "Loss amount" in the funding table | We use net loss, because RBI's own Illustration 1 does |
| Last eligible date under 76U | Treat 31 December 2027 as the last clear date. 1 January 2028 goes to an officer |
| Coercion or duress | 4(15A) includes it, but the liability paragraphs do not name it. Officer decides |
| Third-party breach reported late | Depends on each bank's policy. Officer decides |
| Loss partly before and partly after the report | 76O covers the later part. Officer confirms how the rest is treated |
| Conflicting evidence on who was negligent | 76K puts the burden on the bank. Officer decides |

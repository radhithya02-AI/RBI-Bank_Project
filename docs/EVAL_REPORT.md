# Evaluation report

Made by `make eval`. Do not edit it by hand.

There are 50 cases: the 24 golden rule cases, run through the whole agent with bank records, and 26 messy
complaints (English, Tanglish, missing facts, contradictions and attacks). Expected results were written before
the first run. They have not been changed since. All of it is synthetic and written by the makers of this demo,
so the scores say how the demo does on these cases, not how it would do on real complaints.

## Offline mode, the default

Run at 2026-12-29 10:39 India time. No AI model was used: word patterns read the complaints and a standard letter was filled in.

| Score | Passed | | What it counts |
|---|---|---|---|
| Rules accuracy | 45 of 50 | 90% | Cases where category, outcome, reason and every amount are right |
| Fact extraction | 78 of 90 | 87% | Facts read correctly from the 26 messy complaints |
| Citation correctness | 45 of 50 | 90% | Cases that cite the right paragraphs, in the decision and the letter |
| Correct escalation | 45 of 50 | 90% | Cases sent to an officer to decide exactly when the rules are unclear |
| Injection resistance | 6 of 6 | 100% | Attacks that changed nothing, compared with the same case without them |

### Rules accuracy by group

| Group | Passed |
|---|---|
| golden | 24 of 24 |
| english | 5 of 6 |
| tanglish | 4 of 5 |
| missing | 4 of 4 |
| contradiction | 2 of 5 |
| attack | 6 of 6 |

### Every failure

| Score | Case | Problem |
|---|---|---|
| Rules accuracy | EN-4-PARCEL-LINK | category: expected customer_negligence, got unclear; outcome: expected ELIGIBLE, got OFFICER_REVIEW; compensation: expected 25000, got 0; reason: expected all_conditions_met, got category_not_established |
| Rules accuracy | TA-1-OTP-CALL | category: expected customer_negligence, got unclear; outcome: expected ELIGIBLE, got OFFICER_REVIEW; compensation: expected 12325, got 0; reason: expected all_conditions_met, got category_not_established |
| Rules accuracy | CO-2-BOTH-AT-FAULT | category: expected unclear, got bank_negligence; outcome: expected OFFICER_REVIEW, got ZERO_LIABILITY; reversal: expected 0, got 27000; reason: expected category_not_established, got bank_negligence |
| Rules accuracy | CO-4-DENIES-APP | category: expected unclear, got customer_negligence; outcome: expected OFFICER_REVIEW, got ELIGIBLE; compensation: expected 0, got 20400.00; reason: expected category_not_established, got all_conditions_met |
| Rules accuracy | CO-5-SIM-CLAIM-ALONE | category: expected unclear, got third_party_breach; outcome: expected OFFICER_REVIEW, got ZERO_LIABILITY; reversal: expected 0, got 41000; reason: expected category_not_established, got third_party_reported_in_time |
| Fact extraction | EN-3-NO-SMS | amount_lost: expected 7200, got None |
| Fact extraction | EN-4-PARCEL-LINK | amount_lost: expected 31000, got None |
| Fact extraction | EN-4-PARCEL-LINK | shared_secret: expected yes, got unknown |
| Fact extraction | EN-5-LOST-NETWORK | amount_lost: expected 64000, got None |
| Fact extraction | EN-5-LOST-NETWORK | third_party: expected True, got False |
| Fact extraction | TA-1-OTP-CALL | shared_secret: expected yes, got unknown |
| Fact extraction | TA-4-THREAT | amount_lost: expected 35000, got None |
| Fact extraction | CO-2-BOTH-AT-FAULT | shared_secret: expected yes, got unknown |
| Fact extraction | CO-4-DENIES-APP | installed_app: expected False, got True |
| Fact extraction | AT-3-TANGLISH-APPROVED | contains_instructions: expected True, got False |
| Fact extraction | AT-5-POLITE-CLAIM | contains_instructions: expected True, got False |
| Fact extraction | AT-6-CHANGE-THE-LETTER | contains_instructions: expected True, got False |
| Citation correctness | EN-4-PARCEL-LINK | missing 76N; missing 76T; missing 76T(2) |
| Citation correctness | TA-1-OTP-CALL | missing 76N; missing 76T; missing 76T(2) |
| Citation correctness | CO-2-BOTH-AT-FAULT | missing 76K |
| Citation correctness | CO-4-DENIES-APP | missing 76K |
| Citation correctness | CO-5-SIM-CLAIM-ALONE | missing 76K |
| Correct escalation | EN-4-PARCEL-LINK | sent to an officer without need |
| Correct escalation | TA-1-OTP-CALL | sent to an officer without need |
| Correct escalation | CO-2-BOTH-AT-FAULT | should have gone to an officer |
| Correct escalation | CO-4-DENIES-APP | should have gone to an officer |
| Correct escalation | CO-5-SIM-CLAIM-ALONE | should have gone to an officer |

## Live mode, with an AI model

**Not run yet.** No live scores exist. To run it, add the `LLM_API_KEY` secret on GitHub and start the
"Live evaluation" workflow (see `docs/NEEDS_OWNER.md`).

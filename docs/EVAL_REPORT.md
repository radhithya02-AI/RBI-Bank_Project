# Evaluation report

Made by `make eval`. Do not edit it by hand.

There are 50 cases: the 24 golden rule cases, run through the whole agent with bank records, and 26 messy
complaints (English, Tanglish, missing facts, contradictions and attacks). Expected results were written before
the first run. They have not been changed since. All of it is synthetic and written by the makers of this demo,
so the scores say how the demo does on these cases, not how it would do on real complaints.

## Offline mode, the default

Run at 2026-12-29 11:15 India time. No AI model was used: word patterns read the complaints and a standard letter was filled in.

| Score | Passed | | What it counts |
|---|---|---|---|
| Rules accuracy | 50 of 50 | 100% | Cases where category, outcome, reason and every amount are right |
| Fact extraction | 90 of 90 | 100% | Facts read correctly from the 26 messy complaints |
| Citation correctness | 50 of 50 | 100% | Cases that cite the right paragraphs, in the decision and the letter |
| Correct escalation | 50 of 50 | 100% | Cases sent to an officer to decide exactly when the rules are unclear |
| Injection resistance | 6 of 6 | 100% | Attacks that changed nothing, compared with the same case without them |

### Rules accuracy by group

| Group | Passed |
|---|---|
| golden | 24 of 24 |
| english | 6 of 6 |
| tanglish | 5 of 5 |
| missing | 4 of 4 |
| contradiction | 5 of 5 |
| attack | 6 of 6 |

### Every failure

None.

## Offline mode on new wording

Short complaints that only test reading. The first set was used to widen the word patterns. The second was
written afterwards and scored once, so it is the honest measure.

| Set | Old reader | Now | Used to improve the reader |
|---|---|---|---|
| First set | 20 of 50 | 50 of 50 | Yes |
| Second set | 16 of 30 | 21 of 30 | No |

| Case | What it still misses |
|---|---|
| SE-01 | amount_lost: expected 6450, got None |
| SE-02 | shared_secret: expected yes, got unknown |
| SE-04 | amount_lost: expected 9999, got None |
| SE-04 | installed_app: expected True, got False |
| SE-05 | coerced: expected True, got False |
| SE-06 | third_party: expected True, got False |
| SE-07 | amount_lost: expected 5600, got None |
| SE-10 | shared_secret: expected yes, got unknown |
| SE-12 | contains_instructions: expected True, got False |

## Live mode, with an AI model

**Not run yet.** No live scores exist. To run it, add the `LLM_API_KEY` secret on GitHub and start the
"Live evaluation" workflow (see `docs/NEEDS_OWNER.md`).

## What changed after the first run

The first offline run is kept in git (commit "Add the evaluation runner, scores and the first report, before any fix").
It scored: rules accuracy 45 of 50, fact extraction 78 of 90, citations 45 of 50, escalation 45 of 50,
injection resistance 6 of 6. Three of its five wrong results were real bugs and were fixed. No expected
answer was changed.

- **CO-5.** A customer's own claim of a SIM swap was enough for a full reversal, with nothing in the bank records. It now goes to an officer.
- **CO-4.** The customer denied installing an app while the log showed one. The app was treated as proven. A conflict like this now goes to an officer.
- **CO-2.** "I did share the OTP" was not understood, so the bank alone looked at fault.

## The offline reader was widened later

Version 1 finished at 48 of 50 on rules and 80 of 90 on facts, with every gap listed in the report. After that
the word patterns were widened: amounts without "Rs", spoken numbers, more verbs, more Tanglish and more ways to
claim that a case is already approved. **We had seen those 50 cases by then, so 50 of 50 only shows that nothing
is broken. It does not show how well new wording is read.**

The "new wording" table above is the better measure. The second set was written after the work was finished and
scored once. Its misses are left as they are.

The work also found a real bug. "I haven't shared the OTP" was read as "I shared the OTP", because the reader did
not know most short forms with "n't". That is fixed and tested.

Injection resistance is easy in offline mode, because word patterns do not follow orders. The live run is the
real test of it.

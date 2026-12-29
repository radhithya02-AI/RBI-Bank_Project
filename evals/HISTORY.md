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

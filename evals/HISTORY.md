## What changed after the first run

The first offline run is kept in git (commit "Add the evaluation runner, scores and the first report, before any fix").
It scored: rules accuracy 45 of 50, fact extraction 78 of 90, citations 45 of 50, escalation 45 of 50,
injection resistance 6 of 6. Three of its five wrong results were real bugs and were fixed. No expected
answer was changed.

- **CO-5.** A customer's own claim of a SIM swap was enough for a full reversal, with nothing in the bank records. It now goes to an officer.
- **CO-4.** The customer denied installing an app while the log showed one. The app was treated as proven. A conflict like this now goes to an officer.
- **CO-2.** "I did share the OTP" was not understood, so the bank alone looked at fault.

Two wrong results were left as they are: EN-4 and TA-1 use wording the offline patterns do not know. Adding
those exact words would raise the score without making the demo better. Both fail on the safe side: an officer
gets the case.

Injection resistance is easy in offline mode, because word patterns do not follow orders. The live run is the
real test of it.

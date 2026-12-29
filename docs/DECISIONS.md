# Decisions

Ordinary technical choices, with the reason. Newest phase at the bottom.

## Setup
- **Repository name.** The kit says `fraud-claims-agent`. The connected repository is `RBI-Bank_Project`, so the build happens there and the product is called Fraud Claims Agent. Renaming is listed in `NEEDS_OWNER.md`.
- **CI from phase 1.** The spec lists the CI workflow in phase 6. Adding it now means every phase pull request is checked on GitHub too.
- **Plain pip and a virtual environment.** No extra package manager to install or explain.

## Phase 1: Rules
- **Every failed condition is recorded, and the first one is the reason.** The screen can then show all eight.
- **A clear failure wins over a missing fact.** If the gross loss is above Rs 50,000, no other answer can change the result.
- **Unknown is different from "did not happen".** An unknown fact goes to an officer. A report that was not made fails its condition.
- **Rounding.** Compensation is rounded down to the paisa, so it can never pass 85%. The two banks' shares are rounded down and RBI takes the remainder, so shares always add up.
- **Zero-liability reversal** is the gross loss less money already recovered, so nothing is paid twice.
- **After 1 January 2028** the scheme year is over, so the case is not eligible. 1 January 2028 itself is unclear and goes to an officer.
- **Any loss after the report** in a customer negligence case goes to an officer, as listed under the unclear points.
- **A report dated before the fraud** is a conflict and goes to an officer.

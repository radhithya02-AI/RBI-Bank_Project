# Progress

| Phase | Status | Pull request |
|---|---|---|
| 1. Rules | Done | #1 |
| 2. Bank data and tools | Next | |
| 3. Agent | Not started | |
| 4. Website | Not started | |
| 5. Testing | Not started | |
| 6. Launch pack | Not started | |

## Phase 1: Rules
- `backend/app/rules/`: engine, eight compensation conditions, funding split, recovery after compensation, deadlines and paragraph summaries.
- All 24 golden cases and both golden deadlines pass, plus property tests on limits and shares.
- The RBI page was checked through a page summary, not a full copy. The rule summaries and all three illustrations matched `docs/RBI_RULES.md`.

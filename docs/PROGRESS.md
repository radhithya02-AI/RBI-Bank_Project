# Progress

| Phase | Status | Pull request |
|---|---|---|
| 1. Rules | Done | #1 |
| 2. Bank data and tools | Done | #2 |
| 3. Agent | Next | |
| 4. Website | Not started | |
| 5. Testing | Not started | |
| 6. Launch pack | Not started | |

## Phase 1: Rules
- `backend/app/rules/`: engine, eight compensation conditions, funding split, recovery after compensation, deadlines and paragraph summaries.
- All 24 golden cases and both golden deadlines pass, plus property tests on limits and shares.
- The RBI page was checked through a page summary, not a full copy. The rule summaries and all three illustrations matched `docs/RBI_RULES.md`.

## Phase 2: Bank data and tools
- `backend/app/bank/`: tables, seeded generator and the 12 fraud stories. 40 customers, about 1,500 transactions.
- `backend/app/tools/`: MCP server with six read tools and two write tools, and the client the agent uses.
- `backend/app/privacy.py`: masking, applied before a complaint or note is saved.
- Tested: the same seed gives the same rows in every table, and every tool answers through a real MCP client in a separate process.

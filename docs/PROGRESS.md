# Progress

| Phase | Status | Pull request |
|---|---|---|
| 1. Rules | Done | #1 |
| 2. Bank data and tools | Done | #2 |
| 3. Agent | Done | #3 |
| 4. Website | Next | |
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

## Phase 3: Agent
- `backend/app/agent/graph.py`: the LangGraph workflow, paused at the officer step with a checkpointer that survives a restart.
- Offline provider (patterns and a standard letter) and Claude provider (Anthropic SDK, tested only with a fake client).
- Rule search with BM25, evidence collection through MCP, a letter self-check, officer routes and a daily spending limit.
- Tested: all 12 stories reach the officer with the expected result, a case paused in one process is approved in another, a wrong draft is caught, retried and then replaced, and every tool failure goes to the officer.
- Not run: the live model. It needs a key and is planned for GitHub Actions.

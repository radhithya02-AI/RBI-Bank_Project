# Progress

| Phase | Status | Pull request |
|---|---|---|
| 1. Rules | Done | #1 |
| 2. Bank data and tools | Done | #2 |
| 3. Agent | Done | #3 |
| 4. Website | Done | #4 |
| 5. Testing | Done, live run waits for a key | #5 |
| 6. Launch pack | Done | #6 |
| 7. Polish and repository design | Done | #8 |

## Phase 1: Rules
- `backend/app/rules/`: engine, eight compensation conditions, funding split, recovery after compensation, deadlines and paragraph summaries.
- All 24 golden cases and both golden deadlines pass, plus property tests on limits and shares.
- The rule summaries and all three illustrations matched RBI's page. In phase 7 they were compared with the full text.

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

## Phase 4: Website
- `backend/app/api/`: the public check, the bank demo, visitor cookies and the server that also serves the built website.
- `frontend/src/`: public checker, complaint form, customer view, officer queue, case page, audit log and About page.
- Browser tests in `frontend/e2e/` cover both sides, the keyboard, a phone screen, sideways scrolling, console errors and automatic accessibility checks (axe) on every page.
- Design audit, direction and tokens are in `docs/DESIGN.md`. Screenshots were checked at 1440 and 390 pixels.
- Found by the browser tests and fixed: an unhelpful message when the officer had not confirmed the loss is genuine, and the banner sitting outside the page's landmarks.

## Phase 5: Testing
- `evals/`: 50 cases. The expected results were committed before the runner existed.
- `make eval` runs them in about 15 seconds and writes `docs/EVAL_REPORT.md`, with every failure listed.
- First run 45 of 50 on rules accuracy. Three real bugs fixed, now 48 of 50. The other two are left and explained in the report.
- `.github/workflows/live-eval.yml` runs the same cases with the AI model. Not run yet: it needs the owner's key.

## Phase 6: Launch pack
- `backend/app/api/protect.py`: request limit, size limit and browser safety headers. `backend/app/bank/reset.py`: the daily reset.
- `Dockerfile`, `render.yaml`, `.env.example`, MIT licence and `scripts/smoke.py`. GitHub Actions builds the container and runs the smoke test in it.
- The production build also passed the smoke test here, with SQLite and with Postgres 16.
- README with screenshots and `docs/LAUNCH.md`.
- Not done, because only the owner can: deploying, the live AI run, the video and the posts. See `docs/NEEDS_OWNER.md`.
- A last check against the project rules found that an officer's note and a customer's answer reached the agent's saved state before masking. Fixed, with a test that searches the saved files.

## Phase 7: Polish
- Hosted briefly on Render to prove that it works, then switched off at the owner's request. The project lives on GitHub only.
- The offline reader understands more wording. `evals/fresh.py` holds two sets of new complaints: 21 of 30 facts on the set it was not adjusted to, 16 before.
- Real bug fixed: "I haven't shared the OTP" was read as "I shared the OTP".
- `docs/RBI_RULES.md` was compared with RBI's full text. All rules and amounts matched. Three examples in our summaries were not RBI's words: one was removed and two are now marked as our own reading.
- The README and its artwork were redesigned: banner, section plates, mounted screens, diagram and colophon. Images are in `docs/media/`.
- Stopped at the owner's request: hosting, the AI model on the site and the live AI run.

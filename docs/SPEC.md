# Build specification

## Problem
From 1 January 2027 banks must classify each online-fraud complaint, carry the burden of proof, and answer within 45 days (60 if cross-border). Staff must combine rules, dates, transactions and evidence for every case.

## Product
Two sides, one web app.
1. **Public checker** (no login): "Lost money to online fraud? Check what you may be owed." A short form gives an estimate with the reasons, paragraph links, next steps and the 1930 / cybercrime.gov.in reminder. Rules engine only, so it is free to run and always available. It saves nothing.
2. **Bank demo**: a customer files a complaint against a synthetic account. The agent collects evidence and drafts a decision. An officer approves, edits, rejects or asks for more information.

## Stack
| Part | Choice | Why |
|---|---|---|
| API | FastAPI, Pydantic, SQLAlchemy | Simple and widely used |
| Database | SQLite by default, Postgres through `DATABASE_URL` | The demo runs with no database account |
| Agent | LangGraph with a persistent checkpointer | Clear steps, can pause for the officer |
| Tools | MCP Python SDK server | The agent reaches bank data only through MCP |
| RAG | One chunk per RBI paragraph, BM25 search, optional small local embeddings | The rule set is tiny. Keep embeddings only if they measurably improve retrieval |
| Model | `claude-sonnet-5-6` through the Anthropic SDK, model name set by `LLM_MODEL` | Extraction and drafting |
| Web | React, TypeScript, Vite, Tailwind CSS, lucide icons, served by FastAPI | One container to deploy. The unslop design skill works directly on React and Tailwind |
| Deploy | Dockerfile and `render.yaml` | One service |

Use current stable versions and check the official docs of LangGraph, MCP and the Anthropic SDK before writing code against them. Pin versions.

## Model modes
- `LLM_PROVIDER=offline` (default): a deterministic extractor and template drafter. The whole app, tests and demo must work with no API key. The UI must say "Offline mode, no AI model used".
- `LLM_PROVIDER=anthropic`: uses `LLM_API_KEY`.
- Do not call the live model from the cloud build session: Console API keys are blocked there by default. Test the live client with mocks. Live evaluation runs in GitHub Actions with a repository secret.

## Agent graph
`intake -> mask -> extract facts -> collect evidence (MCP) -> retrieve rules (RAG) -> suggest category -> rules engine -> draft -> self-check -> officer (pause) -> close`

- The model may suggest a category with evidence for and against. It may not set the final category: the officer confirms it, because the burden of proof is on the bank.
- Self-check rejects a draft whose amounts, dates or paragraph numbers differ from the rules engine or the retrieved rules. One retry, then use the template draft.
- Tool failure or missing evidence: say what is missing and go to the officer. Never fill gaps.

## MCP tools
Read: `get_customer`, `get_transactions`, `get_alert_log`, `get_login_history`, `get_prior_claims`, `get_case`.
Write: `add_case_note`, `block_channel_demo`. Writes are logged, idempotent and only touch synthetic data. No tool can approve a case or move money.

## Memory
Case timeline, evidence, deadlines, officer decisions and past compensation persist across restarts of a session. Past compensation must affect the next claim by the same synthetic customer.

## Phases

### Phase 1: Rules
Rules engine, deadlines, funding split and recovery after compensation.
**Done when:** every case in `GOLDEN_CASES.json` passes, plus property tests (compensation never above Rs 25,000 or 85% of net loss; shares add up to the compensation).

### Phase 2: Bank data and tools
Seeded generator: 40 customers, about 1,500 transactions, alert and login logs, 12 ready-made fraud stories. Include missing alerts, late reports, prior claims, joint accounts, cross-border and conflicting evidence. MCP server with tests.
**Done when:** the same seed gives the same data, and every tool is tested through a real MCP client.

### Phase 3: Agent
Graph, RAG, memory, masking, offline and Anthropic providers.
**Done when:** all 12 stories run to the officer step offline, a paused case resumes after a process restart, and the self-check catches a deliberately wrong draft.

### Phase 4: Website
Public checker, complaint form, officer queue sorted by deadline, case page (evidence, rule citations, calculation shown step by step, draft, approve / edit / reject / ask), audit log, About page. Works on a phone and by keyboard. Banner on every page: "Independent demo. Synthetic data. Not legal advice. Not affiliated with RBI."
**Done when:** end-to-end browser tests cover both sides, the unslop pass below is finished, and you have looked at screenshots at phone and desktop width and fixed what looks wrong.

**Design with unslop.** Read `.claude/skills/unslop/SKILL.md` and its `references/` before writing any page, and follow its nine passes in order.
- Build the pages with its direction from the start, then run its audit on the finished screens.
- The owner has approved in advance: write the audit and the five-line direction in `docs/DESIGN.md`, then continue without waiting.
- Skip image generation, the story video and anything that costs money.
- Put colours, type, spacing and radii in the Tailwind theme as named tokens, so pages use tokens and not one-off values.
- Officer pages are a work tool: neutral surfaces, dense but readable, with the deadline and the calculation as the main moments.
- Where unslop and `CLAUDE.md` disagree, `CLAUDE.md` wins. The demo banner, rule citations and accessibility stay.
- Keep the unslop credit (`NOTICE.md`, CC BY 4.0) and mention it in the README.

### Phase 5: Testing
50 agent cases in `evals/`: the golden rule cases plus messy English and Tanglish complaints, missing facts, contradictions, prompt injection and fake "already approved" claims. Expected results are written before running. Report separately: rules accuracy, fact extraction, citation correctness, correct escalation, injection resistance. `make eval` writes `docs/EVAL_REPORT.md` with every failure listed. Label offline and live results separately. The live part says "not run yet" until it has been run.
Add a manual GitHub Actions workflow `live-eval.yml` that uses the `LLM_API_KEY` secret.
**Done when:** the report exists and comes from a real run. Fix real bugs, but never tune expected answers.

### Phase 6: Launch pack
- Rate limit per visitor, daily model-spend cap that falls back to offline mode, input size limits, security headers, separate data per demo visitor, daily reset.
- `Dockerfile`, `render.yaml`, CI workflow, MIT licence, `.env.example`.
- README: problem, 30-second demo steps, screenshots, architecture diagram, results, limits, how to run.
- `docs/INTERVIEW_GUIDE.md` already exists. Correct it to match what was really built: file names, any changed choice, and the real scores in the marked places. Keep the simple language.
- `docs/LAUNCH.md`: exact deploy steps, 2-minute video script, LinkedIn post draft, message template for banking software companies. Use placeholders for the live link and for any result not yet measured.
**Done when:** the container builds or, if Docker is unavailable, the production build starts and passes a smoke test, and a fresh clone runs with the README steps.

## Out of scope
Real bank connections, real money, user accounts, RBI submission, other bank types.

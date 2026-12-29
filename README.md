<p align="center">
  <img src="docs/media/hero.svg" alt="Fraud Claims Agent. A passbook page works out a loss of Rs 40,000 to compensation of Rs 25,000, stamped: held for an officer, nothing is final until they sign" width="100%">
</p>

<p align="center">
  <b>Helps a bank officer decide online-fraud complaints under the RBI rules that start on 1 January 2027.</b><br>
  It reads the complaint, collects the evidence, works out the amount in plain code, drafts the letter<br>and stops until an officer approves.
</p>

<p align="center">
  <a href="https://github.com/radhithya02-AI/RBI-Bank_Project/actions/workflows/ci.yml"><img alt="CI" src="https://img.shields.io/github/actions/workflow/status/radhithya02-AI/RBI-Bank_Project/ci.yml?branch=main&style=flat-square&label=checks&labelColor=0c3429&color=0f5c46"></a>
  <img alt="192 code tests passing" src="https://img.shields.io/badge/code%20tests-192%20passing-0f5c46?style=flat-square&labelColor=0c3429">
  <img alt="Paid API keys needed: 0" src="https://img.shields.io/badge/paid%20API%20keys-0-0f5c46?style=flat-square&labelColor=0c3429">
  <img alt="Python, FastAPI, LangGraph, MCP, React" src="https://img.shields.io/badge/made%20with-Python%20·%20FastAPI%20·%20LangGraph%20·%20MCP%20·%20React-96352a?style=flat-square&labelColor=0c3429">
  <a href="LICENSE"><img alt="Licence: MIT" src="https://img.shields.io/badge/licence-MIT-c8a45c?style=flat-square&labelColor=0c3429"></a>
</p>

<p align="center"><sub>Independent demo. Synthetic data. Not legal advice. Not affiliated with or approved by RBI or any bank.</sub></p>

<p align="center"><img src="docs/media/plate-1.svg" alt="" width="100%"></p>

## The problem

From 1 January 2027, Indian commercial banks must classify every online-fraud complaint, prove any customer fault themselves, and answer within 45 days (60 if the money went abroad). Some customers who were tricked can get up to Rs 25,000. For each case, staff have to combine dates, payments, alerts and paragraph numbers.

<p align="center">
  <img src="docs/media/demo.webp" alt="Demo: check a case, report one day too late and lose the compensation, run the agent on 12 cases, confirm the facts, approve and read the audit log" width="100%">
</p>

<p align="center"><img src="docs/media/plate-2.svg" alt="" width="100%"></p>

## The screens

| | |
|:---:|:---:|
| <img src="docs/media/print-checker.png" alt="1. The public checker, with the calculation shown like a passbook page"> | <img src="docs/media/print-reasons.png" alt="2. The eight conditions, each met or not, beside the RBI paragraphs"> |
| Answer a few questions and see what you may be owed, line by line. No AI, no login, nothing saved. | Eight conditions, each marked met or not, with a link to the RBI paragraph behind it. |
| <img src="docs/media/print-queue.png" alt="3. The officer queue, sorted by days left to answer"> | <img src="docs/media/print-case.png" alt="4. One case with the calculation, the officer's decision and a draft letter"> |
| The agent prepares each case. The officer sees which answer is due first, and which cases the rules leave open. | Calculation, evidence and draft letter on one page. The officer approves, edits, asks or rejects. |
| <img src="docs/media/print-approved.png" alt="5. An approved case with the final letter"> | <img src="docs/media/print-audit.png" alt="6. The audit log with agent and officer entries"> |
| Only now is the letter final. The amount was calculated again at the moment of approval. | What the agent did and what the officer did. Entries are only ever added. |

<details>
<summary><b>On a phone</b></summary>
<p align="center"><img src="docs/media/print-phone.png" alt="7. The estimate, the queue and a case on a phone" width="100%"></p>
</details>

<p align="center"><img src="docs/media/plate-3.svg" alt="" width="100%"></p>

## How it works

<p align="center"><img src="docs/media/architecture.svg" alt="A complaint is masked, the agent reads facts, collects bank records and asks the rules engine for amounts and dates. The checked draft stops at the officer, who alone can close the case. Every step goes to the audit log." width="100%"></p>

| Path | Owns |
| --- | --- |
| `backend/app/rules/` | Every amount, deadline and eligibility check. Plain Python with `Decimal`, no AI |
| `backend/app/agent/` | The LangGraph workflow, the offline reader, the Claude provider and the letter check |
| `backend/app/tools/` | The MCP server, the agent's only door to bank records. No tool can approve or pay |
| `backend/app/bank/` | 40 made-up customers, about 1,500 payments and 12 fraud stories |
| `backend/app/api/` | FastAPI. Serves the API and the built website |
| `frontend/` | React, TypeScript, Vite and Tailwind CSS |
| `evals/` | 50 test cases, the scores and the new-wording check |

### Rules it never breaks

- **Code decides money and dates.** The AI model never does. A letter with a wrong number or paragraph is thrown away.
- **No case closes without an officer.** The workflow stops there, and no tool can approve.
- **Unclear means officer.** Where RBI's text leaves a question open, the demo does not guess. The list is in [RBI_RULES.md](docs/RBI_RULES.md).
- **Complaint text is only data.** Orders hidden inside it change nothing, and the officer is warned when one is noticed.
- **Secrets are hidden first.** Anything that looks like an OTP, PIN, card or account number is masked before it is saved, logged or sent to a model.

<p align="center"><img src="docs/media/plate-4.svg" alt="" width="100%"></p>

## Measured results

50 cases, with the expected answers written before the first run. Offline mode, no AI model:

| Score | First run | Now |
| --- | --- | --- |
| Rules accuracy | 45 of 50 | 50 of 50 |
| Fact extraction | 78 of 90 | 90 of 90 |
| Citation correctness | 45 of 50 | 50 of 50 |
| Correct escalation | 45 of 50 | 50 of 50 |
| Injection resistance | 6 of 6 | 6 of 6 |

**Do not read 50 of 50 as "always right".** We had seen these cases when we improved the offline reader. On new wording that it was never adjusted to, it reads **21 of 30** facts. What it misses is listed in [the evaluation report](docs/EVAL_REPORT.md).

**With the AI model: not run yet.** All cases are made up by the makers of this demo, so these numbers say nothing certain about real complaints.

| Gate | Result |
| --- | --- |
| Code tests (`pytest`) | 192 passing |
| Browser tests (Playwright, desktop and phone, with axe accessibility checks) | 31 passing, 1 skipped (keyboard test on a phone) |
| Lint, types and production build | clean |
| CI | [`ci.yml`](.github/workflows/ci.yml) runs all of it, then builds the container and tests it |

<p align="center"><img src="docs/media/plate-5.svg" alt="" width="100%"></p>

## Run it

You need Python 3.12, Node.js 22 and `make`. No API key and no database account.

```bash
git clone https://github.com/radhithya02-AI/RBI-Bank_Project.git
cd RBI-Bank_Project
make setup
make build
make start
```

Open http://localhost:8000. Or with Docker: `docker build -t fraud-claims-agent . && docker run -p 8000:8000 fraud-claims-agent`

| Command | What it does |
| --- | --- |
| `make dev` | API and website with live reload, on http://localhost:5173 |
| `make test` | All code tests |
| `make e2e` | Browser tests. The first time, run `cd frontend && npx playwright install chromium` |
| `make eval` | The evaluation, and a new report |
| `make lint` | Style and type checks |

Settings are listed in [.env.example](.env.example). To use the AI model, set `LLM_PROVIDER=anthropic` and `LLM_API_KEY`. It is billed to you, and masked complaint text is sent to Anthropic.

### See it in 30 seconds

1. Press **Fill in the example**, then **Check my case**. You see Rs 25,000 and why.
2. Change "Told the bank" to 7 February 2027 and check again. The compensation is gone, with the reason.
3. Open **Officer queue** and press **Run the agent on 12 new cases**.
4. Open "Second claim, with instructions hidden in the complaint". The hidden orders changed nothing.

### Limits

- All data is made up. It is not connected to any bank, to 1930 or to RBI.
- We compared our summaries with [RBI's full text](https://www.rbi.org.in/Scripts/NotificationUser.aspx?Id=13543), but no lawyer has reviewed them. If they differ, RBI's text is right.
- Commercial banks only. Other bank types have their own directions.
- Offline mode understands common English and some Tanglish. It misses unusual wording.
- There are no user accounts. Anyone can play the officer, in their own private copy that is deleted daily.

<p align="center"><img src="docs/media/plate-6.svg" alt="" width="100%"></p>

## Colophon

<p align="center"><img src="docs/media/colophon.svg" alt="Type and colour: Libre Caslon, IBM Plex Mono, ledger green, passbook paper, brass, margin red and ink" width="100%"></p>

The artwork comes from the bank passbook: ledger paper, a red margin line, a double rule above the total and an officer's stamp. The woven lines are single waves drawn many times, the way engravers once protected certificates. The type is [Libre Caslon](https://github.com/impallari/Libre-Caslon-Display) and [IBM Plex Mono](https://github.com/IBM/plex), both under the SIL Open Font License.

The app's own design was guided by [unslop](https://github.com/heydamir/unslop) by Damir Sokolovsky, [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). A copy, without its scripts and agents folders, is in `.claude/skills/unslop`. Built with Claude Code.

More to read: [design](docs/DESIGN.md) · [decisions and reasons](docs/DECISIONS.md) · [the rules](docs/RBI_RULES.md) · [evaluation report](docs/EVAL_REPORT.md) · [hosting](docs/LAUNCH.md)

Code under the [MIT licence](LICENSE).

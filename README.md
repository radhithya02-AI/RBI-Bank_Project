# Fraud Claims Agent

An open-source demo that helps a bank officer handle online-fraud complaints under the RBI rules that start on 1 January 2027.

**The AI reads and writes. The code calculates. A person decides.**

> Independent demo. Synthetic data. Not legal advice. Not affiliated with or approved by RBI or any bank.

![The public checker, with the calculation shown step by step](docs/images/checker.png)

## The problem

From 1 January 2027, Indian commercial banks must classify every online-fraud complaint, prove any customer fault themselves, and answer within 45 days (60 if the money went abroad). Some customers who were tricked can get up to Rs 25,000. For each case, staff have to combine dates, payments, alerts and paragraph numbers.

This demo has two sides:

- **Public checker.** Answer a few questions and see what the rules say about your case. No AI, no login, nothing saved.
- **Bank demo.** A made-up customer files a complaint. The agent collects evidence, finds the rules and drafts a letter. An officer approves, edits, asks or rejects.

## Try it in 30 seconds

1. Open the site, press **Fill in the example**, then **Check my case**. You see Rs 25,000 and why.
2. Change "Told the bank" to 7 February 2027 and check again. The compensation is gone, with the reason.
3. Open **Officer queue** and press **Run the agent on 12 new cases**.
4. Open "Second claim, with instructions hidden in the complaint". The hidden orders changed nothing.

| Officer queue | One case |
|---|---|
| ![Cases sorted by deadline](docs/images/queue.png) | ![Calculation, decision and letter for one case](docs/images/case.png) |

## Run it

You need Python 3.12, Node.js 22 and `make`. No API key and no database account.

```bash
git clone https://github.com/radhithya02-AI/RBI-Bank_Project.git
cd RBI-Bank_Project
make setup
make build
make start
```

Open http://localhost:8000.

Or with Docker: `docker build -t fraud-claims-agent . && docker run -p 8000:8000 fraud-claims-agent`

| Command | What it does |
|---|---|
| `make dev` | API and website with live reload, on http://localhost:5173 |
| `make test` | All code tests |
| `make e2e` | Browser tests. The first time, run `cd frontend && npx playwright install chromium` |
| `make eval` | The 50 evaluation cases, and a new report |
| `make lint` | Style and type checks |

Settings are listed in `.env.example`. To use the AI model, set `LLM_PROVIDER=anthropic` and `LLM_API_KEY`.

## How it works

```mermaid
flowchart LR
  C[Complaint] --> M[Hide OTPs and<br/>card numbers]
  M --> X[Read the facts<br/>AI or patterns]
  X --> E[Collect evidence<br/>through MCP tools]
  E --> R[Find RBI<br/>paragraphs]
  R --> S[Suggest who<br/>was at fault]
  S --> K[Rules engine:<br/>money and dates]
  K --> D[Draft letter<br/>AI or template]
  D --> V{Matches the<br/>calculation?}
  V -- no --> D
  V -- yes --> O[[Officer decides]]
  O -- asks --> C
  O -- approves --> F[Letter and audit log]
  B[(Synthetic bank)] --- E
```

- `backend/app/rules/` is plain Python. Amounts, deadlines and eligibility come only from here.
- `backend/app/agent/` is a LangGraph workflow that pauses at the officer and survives a restart.
- `backend/app/tools/` is an MCP server, the agent's only door to bank records.
- `backend/app/api/` serves the API and the website. `frontend/` is React and Tailwind CSS.

Anything RBI's text leaves unclear goes to an officer. The list is in `docs/RBI_RULES.md`. Choices and their reasons are in `docs/DECISIONS.md`.

## Results

50 test cases, with the expected answers written before the first run. Offline mode, no AI model:

| Score | Result |
|---|---|
| Rules accuracy | 48 of 50 |
| Fact extraction | 80 of 90 |
| Citation correctness | 48 of 50 |
| Correct escalation | 48 of 50 |
| Injection resistance | 6 of 6 |

The first run scored 45 of 50 on rules accuracy and showed three real bugs, now fixed. The two remaining wrong results come from wording the offline mode does not know, and both go safely to an officer. Every failure is in [the evaluation report](docs/EVAL_REPORT.md).

**With the AI model: not run yet.** The cases were written by the makers of this demo, so these numbers say nothing certain about real complaints.

## Limits

- All data is made up. It is not connected to any bank, to 1930 or to RBI.
- No lawyer has reviewed our reading of the rules. If our summary and [RBI's text](https://www.rbi.org.in/Scripts/NotificationUser.aspx?Id=13543) differ, RBI's text is right.
- Commercial banks only. Other bank types have their own directions.
- Offline mode understands common English and some Tanglish. It misses unusual wording.
- There are no user accounts. Anyone can play the officer, in their own private copy that is deleted daily.

## Credits

MIT licence. The visual design was guided by [unslop](https://github.com/heydamir/unslop) by Damir Sokolovsky, [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). A copy, without its scripts and agents folders, is in `.claude/skills/unslop`. Built with Claude Code.

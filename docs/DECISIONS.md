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

## Phase 2: Bank data and tools
- **Demo date.** The data sits in early 2027, so the demo has a fixed "today" (1 March 2027, `DEMO_DATE`). Otherwise deadlines would look overdue as real time passes.
- **Money is stored as whole paise.** SQLite has no exact decimal type.
- **Workspaces.** Bank records are shared and read-only. Cases, notes and payouts belong to one visitor's workspace, which prepares for "separate data per demo visitor" in phase 6.
- **Masking moved up from phase 3**, because complaints are first saved here.
- **The MCP server runs inside the app** and is called through the real MCP client. `MCP_SERVER_URL` points the agent at a separate server instead.
- **MCP SDK v2.** The class is `MCPServer`; older tutorials call it `FastMCP`.
- **Stories carry their expected result**, written before the agent existed.

## Phase 3: Agent
- **The model's category must agree with the evidence.** If the model says one thing and the bank records point elsewhere, the category becomes "unclear" and an officer decides. This also limits what a manipulated model could do.
- **Amounts and fraud dates come from bank records**, not from the complaint. A mismatch is shown as a warning.
- **"Genuine loss" is provisional** until the officer ticks it. Compensation cannot be approved without that.
- **Officer routes, not typed amounts.** For unclear cases the officer can waive liability [76P], find the customer liable, or split a loss that continued after the report [76O]. Code works out the amount each time.
- **Splitting a loss after the report** treats the earlier part as its own loss for the Rs 50,000 limit. This is our assumption, shown on screen and confirmed by the officer.
- **Reject** means the officer takes the case over by hand. No letter is sent.
- **Self-check** looks at every number, date and paragraph in a letter. Two failed drafts lead to the standard letter.
- **BM25 is written out in one short file**, so there is no extra library and it can be explained line by line. No embeddings: nothing so far shows they would help.
- **A model failure of any kind**, including a refusal or the daily limit, switches that one step to offline mode and says so on the case. No second model is called.
- **Low effort setting** for the model: extraction and short letters do not need long reasoning. To be checked in the live evaluation.

## Phase 4: Website
- **One server.** FastAPI serves both the API and the built website, so there is one thing to deploy and no cross-site setup.
- **Visitors are told apart by a random cookie.** No sign-up, no names.
- **The public checker calls the rules engine only.** It saves nothing and uses no AI. Its titles say "may", because the bank still has to establish that the loss is genuine.
- **The officer sees a preview** from the rules engine for each choice. Approving calculates it again, so the page is never trusted.
- **Money travels as text**, because JavaScript numbers can lose paise.
- **TypeScript 6**, because the lint tool does not support version 7 yet.
- **Rule search keeps only close matches.** Paragraphs that score under 40% of the best hit are left out. Officers saw unrelated paragraphs before.

## Phase 5: Testing
- **Five scores, never one.** One blended number would hide a dangerous mistake behind many easy cases.
- **Fact extraction is scored only on the 26 messy complaints.** The golden complaints follow a template and would lift the score.
- **Injection resistance compares twins.** Each attack case also runs without its attack text, and the result must be the same.
- **A customer's claim alone does not settle whose fault it was.** An admission does count, because it is against the customer's own interest.
- **Known wording gaps stay in the report** instead of being patched with the test's own words.

## Phase 6: Launch pack
- **Request limits live in memory and go by address.** Enough for one small server. The address can be faked, so the spending limits are the real guard against cost.
- **The daily reset runs on the first visit of each day**, so no scheduler is needed.
- **SQLite on the free Render plan.** Its files disappear when the service sleeps, which is fine for made-up data that is rebuilt at start. Postgres works through `DATABASE_URL`.
- **No public API documentation page.** It loads scripts from another site, which our browser safety headers forbid. The description is at `/api/openapi.json`.
- **The container is built and tested on GitHub**, because the build machine had no Docker.

## Phase 7: Polish
- **New wording is measured on a set nobody tuned to.** Improving a reader on cases you have seen makes the score meaningless, so the README shows both numbers.
- **A bare number counts as money only in a sentence about losing money**, and never when it looks like a year or follows a word such as "reference".
- **"They asked for the OTP, I gave it"** is read as one statement. Only the part right after a request is joined.
- **GitHub only.** The owner chose not to keep the demo online.
- **Lettering in the artwork is drawn as shapes**, because GitHub does not load fonts inside images.

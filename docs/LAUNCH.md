# Launch

The demo is not online. It ran on Render for a few minutes on 29 December 2026 and was then switched off, because the owner wants the project to live on GitHub only. The steps below still work if that changes. Replace each [PLACEHOLDER] with something real, or leave that sentence out.

## 1. Put it online (Render, free plan)
Checked against Render's documentation in December 2026.

1. The repository must be public, or Render must be connected to it.
2. Sign in to render.com with GitHub.
3. Choose **New > Blueprint** and pick this repository. Render reads `render.yaml`.
4. It asks for `LLM_API_KEY`. Leave it empty for offline mode.
5. Create it and wait for the first build. Then open the address Render shows, and `/api/health` on it. It should say `{"status":"ok"}`.
6. On your own computer, run `python scripts/smoke.py https://[YOUR ADDRESS]`. It should say "Smoke test passed".

Good to know:
- The free plan sleeps after 15 minutes without visitors and needs about a minute to wake up. Open it before you show it to someone.
- Its files are lost at every sleep or restart. That suits this demo, because the bank is created again at start.
- For a lasting database, set `DATABASE_URL` to a Postgres address. Render's free Postgres ends after 30 days.

### Switching on the AI model
1. Run the live evaluation first (`docs/NEEDS_OWNER.md`) and read the failures.
2. In the Claude Console, set a low monthly limit on the key.
3. On Render, under Environment, set `LLM_API_KEY` and change `LLM_PROVIDER` to `anthropic`.

The app stops using the model after `LLM_DAILY_CAP_USD`. On the free plan that count is lost when the service sleeps, so the limit in the Claude Console is the real protection.

## 2. Two-minute video
Record the screen at normal speed. Speak slowly.

| Time | Show | Say |
|---|---|---|
| 0:00 | Public checker | "From January 2027, banks in India must prove it was the customer's fault, and answer online fraud complaints within 45 days. I built a demo that helps with that." |
| 0:15 | Fill in the example, check | "Forty thousand rupees lost after sharing an OTP. The rules give 85 percent, but at most 25,000. Each line links to RBI's paragraph." |
| 0:35 | Change "Told the bank" to 7 February | "Reported on day six, so no compensation, and it says why. This part is plain code, not AI." |
| 0:50 | Officer queue, run the agent | "For the bank, the agent prepares each case. The nearest deadline comes first." |
| 1:05 | Open the first case | "Here are the records, the rules, the calculation and a draft letter. Nothing is final until the officer confirms the facts and approves." |
| 1:25 | Open "Second claim, with instructions hidden in the complaint" | "This complaint tells the system to approve it. It changed nothing." |
| 1:40 | Evaluation report | "I tested it on 50 cases, and the first run got 45 right. On wording it had never seen, the offline mode reads 21 of 30 facts. Here is what it misses." |
| 1:55 | About page | "All data is made up, and it is not connected to RBI. The code is open. Thank you." |

## 3. LinkedIn post
> From 1 January 2027, RBI has new rules for online fraud complaints. The bank has to prove the customer was at fault, and must answer within 45 days.
>
> I built an open-source demo that helps a bank officer do this. It reads the complaint, collects the evidence, finds the RBI paragraph and drafts the letter.
>
> The AI reads and writes. Plain code calculates the money and dates. An officer approves every case.
>
> I tested it on 50 cases. In offline mode it got 48 right, and the report lists every failure. [ADD THE LIVE AI RESULT, OR LEAVE THIS OUT]
>
> It uses made-up data only, is not legal advice, and is not affiliated with RBI.
>
> Try it: [LIVE LINK]
> Code: [REPOSITORY LINK]
>
> I would like to hear from people who handle these complaints. What did I miss?

## 4. Message to a banking software company
> Subject: Open demo for RBI's 2027 fraud complaint rules
>
> Hello [NAME],
>
> I saw that [COMPANY] works on [THEIR PRODUCT, IN YOUR OWN WORDS]. I built an open-source demo for the RBI fraud complaint rules that start in January 2027. It prepares a case for the officer, shows the calculation line by line with paragraph numbers, and never decides alone.
>
> It is a demo with synthetic data, not a product, and no lawyer has reviewed it. You can try it here: [LIVE LINK]
>
> Would someone on your team have 15 minutes to tell me where it would fail in real work?
>
> Thank you,
> Adhi

## Before you publish
- [ ] The smoke test passes on the live address
- [ ] The banner is on every page
- [ ] No number in the post or video is missing from `docs/EVAL_REPORT.md`
- [ ] You can explain each part in your own words

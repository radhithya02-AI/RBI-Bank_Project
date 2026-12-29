# Needs the owner

Things only Adhi can do. **On 29 December 2026 Adhi decided to keep the project on GitHub only, so items 1 to 4 are not needed now.** They stay here in case that changes.

1. **Create an Anthropic API key with a small spending limit.** In the Claude Console, set the monthly limit first (5 US dollars is enough to start), then create the key. Never paste it in chat or in a file in this repository.
2. **Run the live evaluation.** On GitHub: Settings > Secrets and variables > Actions > New repository secret. Name `LLM_API_KEY`, value: the key. Then Actions > Live evaluation > Run workflow. Our rough estimate is 2 US dollars, not measured. The workflow stops using the model at 5. Download the `live-results` file from the finished run, put `live.json` in `evals/results/`, run `python -m evals.report` as the Makefile does, and commit. Until then the report says "Not run yet".
3. **Put it online.** Follow part 1 of `docs/LAUNCH.md`. It works in offline mode without any key.
4. **Decide about AI mode on the live site**, after reading the live results. Part 1 of `docs/LAUNCH.md` has the steps.
5. **Read the code, phase by phase**, until you can explain each part.
6. **Record the two-minute video and publish the LinkedIn post.** Script and draft are in `docs/LAUNCH.md`.
7. **Before anyone uses it for real cases:** ask a banking lawyer to review `docs/RBI_RULES.md` against RBI's text. We compared it with RBI's full text, but we are not lawyers. For a demo with made-up data this is not needed.
8. **Optional: rename the repository** to `fraud-claims-agent` in GitHub, under Settings > General. Afterwards, change the address in the README and check that the Claude project still points to it in Project settings. GitHub redirects old links.
9. **Optional: add the preview picture** people see when the repository is shared. GitHub only allows this by hand: Settings > General > Social preview, then upload `docs/media/social-preview.png`.

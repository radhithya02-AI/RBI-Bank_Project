# Needs the owner

Things only Adhi can do, in this order.

1. **Create an Anthropic API key with a small spending limit.** In the Claude Console, set the monthly limit first (5 US dollars is enough to start), then create the key. Never paste it in chat or in a file in this repository.
2. **Run the live evaluation.** On GitHub: Settings > Secrets and variables > Actions > New repository secret. Name `LLM_API_KEY`, value: the key. Then Actions > Live evaluation > Run workflow. We expect it to cost about 2 US dollars or less, and the workflow stops using the model at 5. Download the `live-results` file from the finished run, put `live.json` in `evals/results/`, run `python -m evals.report` as the Makefile does, and commit. Until then the report says "Not run yet".
3. **Optional: rename the repository** to `fraud-claims-agent` in GitHub, under Settings > General. Afterwards, check that the Claude project still points to it in Project settings. GitHub redirects old links.

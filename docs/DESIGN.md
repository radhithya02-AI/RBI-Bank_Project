# Design

Made with the unslop skill (`.claude/skills/unslop`, by Damir Sokolovsky, CC BY 4.0). The pages were built from this direction, then the finished screens were audited.

## Direction
- **Product.** Tells a person what they may be owed after online fraud, and gives a bank officer everything needed to decide one complaint.
- **Character.** Exact, patient, plain-spoken.
- **World.** The bank passbook: ledger paper, a red margin line, printed figures, a double rule above the total.
- **Moments.** The calculation, printed as a passbook page. On officer pages, also the days left.
- **Signature.** The day ruler: seven cells from day 0 to day 6+, which show when each report was made. The logo mark is three of its cells.

## Tokens
All of them are in `frontend/src/styles.css`. Tailwind's own colours, sizes, radii and shadows are switched off, so a page cannot use a one-off value by accident.

| Group | Values |
|---|---|
| Surfaces | `paper` on public pages, `desk` (neutral) on officer pages, `surface`, `raised` |
| Text | `ink`, `ink-2`, `ink-3` |
| Accent | ledger green `accent`, for the main action, links and the total |
| Meaning | `warn` for "an officer decides", `bad` for a failed condition. Always with words too |
| Type | IBM Plex Sans for reading, IBM Plex Mono for figures, dates and paragraph numbers. Sizes 12, 14, 16, 18, 20, 32, 56 |
| Radius | 4 tags, 8 controls, 14 cards |
| Motion | 150 ms colour changes only. Off when the device asks for reduced motion |

## Audit of the finished screens
| Found | Fixed |
|---|---|
| "Compensation is due" and "Met" before anyone had confirmed the loss is genuine | "You may be owed", "Assumed", "To confirm" and "Provisional until you approve" |
| Paragraph numbers in sentences were plain text | Every one is a link to RBI's text |
| The result page was one very long column on the right | Reasons moved to a full-width area below the form |
| Large empty areas on the case page | Two columns that fill on their own |
| Payment rows overlapped in the complaint form | Rows keep their height |
| "0 due within 14 days" | "The next answer is due in 19 days" |
| Codes such as `all_conditions_met` in the timeline | Plain sentences |
| Unrelated paragraphs under "Rules found" | Weak search matches are dropped |

## Kept on purpose
- The banner, the paragraph links and visible focus rings stay on every page, even where they add visual noise. `CLAUDE.md` wins over the design skill.
- No hero picture. The example calculation on the first screen is a real answer from the rules engine.
- Light theme only.

## Repository artwork
The README uses the same passbook world as the app, in a more formal voice. Everything is in `docs/media/`.
- **Banner.** A passbook page that works out one real answer from the rules engine, with an officer's stamp over it.
- **Plates.** A woven ornament with a Roman numeral opens each part. No two weaves are the same.
- **Prints.** Real screenshots on a paper mat with a thin double rule and a caption.
- **Extra colours.** Passbook paper `F6F1E4`, brass `C8A45C` and margin red `96352A`, used only in the artwork.
- The banner moves once, then rests. It does not move when the device asks for reduced motion.

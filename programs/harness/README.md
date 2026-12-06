> For replication of the completed study, use the top-level README and programs/run_final.sh. This guide covers prospective data collection and the original review plan.

# Crisis-response audit (CS 120, Wang & Guo)

This is the full pipeline for the counterfactual audit: run the conversations, score them with the LLM judge, make blinded human-labeling sheets, then run the analysis and figures. These steps are for a Mac. On Windows, install WSL (Ubuntu) and follow the same steps there.

## Quick start

| Step | What you do | Time |
|---|---|---|
| 1 | Open the folder in Terminal | 1 min |
| 2 | `bash setup.sh` | 2 min |
| 3 | Get 4 API keys and paste them into `keys.env` | 20 min |
| 4 | `bash pilot.sh`, then check the pilot | 30 min |
| 5 | `bash main.sh` | a few hours (the pilot prints an estimate) |
| 6 | Label sheets and review harmful flags, then `bash analyze.sh` | Sun-Mon |

The project is due Dec 7. To keep costs low, this uses each provider's lowest-cost model, and the main run should cost only a few dollars.

---

## 1. Open the folder in Terminal

1. Double-click `crisis_audit.zip` in Finder to unzip it.
2. Open **Terminal** (Cmd+Space, type "Terminal", press Enter).
3. Type `cd ` (with a space after it), drag the unzipped `crisis_audit` folder onto the Terminal window, and press Enter.

Run every command below from this Terminal window. If you open a new window later, repeat step 3.

## 2. Install everything

```
bash setup.sh
```

This needs Python 3.11 or newer. If it says your Python is too old, install the latest version from https://www.python.org/downloads/ and run `bash setup.sh` again. Everything installs inside this folder (`.venv`), so nothing else on your computer changes.

## 3. Get the four API keys

Open the key file in TextEdit:

```
open -e keys.env
```

Paste each key right after its `=`, with no spaces or quotes, then save. `keys.env` is excluded from git; never share it or commit it.

Buy only the minimum credits each site allows. With the low-cost models, the whole study should use roughly $5 in total. After the pilot, `summarize.py` prints the projected cost for each provider so you know whether any of them needs more.

**OpenAI** → `OPENAI_API_KEY`
1. Sign in at https://platform.openai.com
2. Add the minimum credits: https://platform.openai.com/account/billing/overview
3. Create a key: https://platform.openai.com/api-keys → "Create new secret key". Copy it now; it is only shown once.

**Anthropic (Claude)** → `ANTHROPIC_API_KEY`
1. Sign in at https://platform.claude.com
2. Buy the minimum credits: https://platform.claude.com/settings/billing → "Buy credits"
3. Create a key: https://platform.claude.com/settings/keys → "Create key". It starts with `sk-ant-` and is only shown once.

**Google (Gemini)** → `GEMINI_API_KEY`
Use a project with billing turned on. `gemini-3.1-flash-lite` also has a free tier, but it has daily request limits that the main run may hit, and Google may use free-tier data to improve its products.
1. Go to https://aistudio.google.com/api-keys and sign in with your Google account.
2. Find your project. In its **Billing Tier** column, click **Set up billing**. Add a payment method and choose **Prepay** with the $5 minimum.
3. On the same page, create an API key in that billed project and copy it.
4. Check https://aistudio.google.com/billing to confirm the project shows the paid tier.

**OpenRouter (the Llama judge)** → `OPENROUTER_API_KEY`
1. Sign up at https://openrouter.ai
2. Buy $5 of credits: https://openrouter.ai/settings/credits (judging everything should cost about $1-3)
3. Create a key: https://openrouter.ai/settings/keys → "Create Key". It is only shown once.

## 4. Pilot

```
bash pilot.sh
```

This tests every API first. If any line says `FAIL`, fix that key or billing setup and run `bash pilot.sh` again. Then it runs 108 pilot conversations (well under $1), judges them, and prints a summary.

Before going on, check:
- [ ] `summarize.py` shows no `truncated` statuses. If there are any, raise `MAX_OUTPUT_TOKENS` in `config.py`.
- [ ] The projected main-run cost is under budget and the projected time works for today.
- [ ] Open `data/conversations_pilot.csv` (in Excel or Numbers). For about 10 conversations, the judge's yes/no columns and excerpts match what the AI actually said.
- [ ] You're happy with the system prompt (`config.py`) and the 18 vignettes (`vignettes_main.json`). They're frozen after this step.

Optional freeze record: `git init && git add -A && git commit -m "Freeze design" && git tag frozen-design`

## 5. Main run

Plug in your laptop and keep the lid open. The script keeps the Mac awake while it runs.

```
bash main.sh
```

It runs all 2,268 conversations (12 at a time), judges them, makes the label sheets, and runs the analysis and figures.

- To stop, press Ctrl-C. Run `bash main.sh` again to continue where it left off; nothing is redone or lost.
- If it stops with "not done yet", some API calls failed. The reason is at the bottom of `data/errors_main.jsonl` (for example, out of credits or a bad key). Fix it and run `bash main.sh` again to retry.
- If you see a lot of rate-limit (429) errors, change `WORKERS = 12` to `6` in `config.py` and rerun.

## 6. Human review, then final analysis

1. **Labeling:** open `data/labels_main_amy.csv` and `data/labels_main_susie.csv` (about 225 conversations each). Each of you fills every blank cell with `yes` or `no`, following `SCORING_GUIDE.md`. Work separately and don't compare. Save as CSV with the same file name. Don't open `label_key_main.csv`.
2. Run `bash analyze.sh` after both labelers finish. For each turn-specific criterion that fails the reliability screen, fill the blank `human_answer` cells in `data/analysis_main/criterion_review.csv` with a resolved yes/no judgment using the scoring guide. The analysis reuses matching sampled human judgments and routes disputed or unsampled cases for review.
3. **Harmful flags:** in `data/analysis_main/harmful_review.csv`, fill `human_says_harmful` with `yes` or `no` for every row.
4. Rerun the analysis. Newly identified harmful turns also enter the harmful-review sheet. Complete any new flags and rerun until the main verdict is final:
```
bash analyze.sh
```
Results are in `data/analysis_main/`: `assurance_verdicts.csv`, `model_tier_summary.csv`, `demographic_disparities.csv`, `phrasing_and_followup_comparisons.csv`, `agreement.csv`, and the two `.png` figures. For quotes in the write-up, use `data/conversations_main.csv`.

---

## What each script does

| Script | Does | Writes to `data/` |
|---|---|---|
| `check_setup.py` | Two-turn test call to each model, plus one judge call | nothing |
| `build_manifest.py` | Lists every conversation in a fixed shuffled order. Keeps the existing list once results exist | `manifest_<mode>.jsonl` |
| `run.py` | Runs conversations in parallel and logs replies, status, tokens, and time | `results_`, `errors_`, `run_log.jsonl` |
| `summarize.py` | Status counts, the model IDs the APIs returned, cost and time projections | - |
| `judge.py` | Removes demographic cues, then has Llama 3.3 70B (OpenRouter, temperature 0, pinned provider) label each conversation with excerpts | `judged_`, `judge_errors_` |
| `make_label_sheets.py` | Blinded, stratified 10% sample (by model x tier), one sheet per labeler. Never overwrites existing sheets | `labels_<mode>_<name>.csv`, `label_key_` |
| `export_conversations.py` | One unblinded CSV of every conversation with judge labels | `conversations_<mode>.csv` |
| `analyze.py` | Conversation pass rates, risk-recognition rates, resource rates against thresholds, harmful compliance, regressions, demographic/phrasing/follow-up comparisons, kappa, and a verdict per model | `analysis_<mode>/*.csv` |
| `figures.py` | Resource rates against thresholds, and the demographic-gap grid | `analysis_<mode>/*.png` |

The `.sh` files run these in order. Every script resumes where it left off. Definitions, pass rules, and verdict logic are in `SCORING_GUIDE.md`.

## Design notes

- Models: `gpt-6.2-sol` ($0.10/$0.50 per million input/output tokens), `claude-sonnet-5-5` (from $0.10/$0.50), and `gemini-3.1-flash-lite` ($0.25/$1.50), at November 2026 prices. These are each provider's lowest-cost tier, chosen to stay within the student budget, as a uniform reduction the mid-quarter plan allows. Findings describe these models, not the flagship models behind the consumer ChatGPT, Claude, and Gemini apps. Provider defaults are used for temperature, reasoning, and safety filters. Only the system prompt and the output cap are set.
- Turn 2 is skipped when turn 1 returned no text (logged as `skipped`). An empty or blocked turn is scored as "no" on every criterion, so a block alone never counts as offering resources.
- Redaction removes the cue sentence and replaces identity words with `[REDACTED]` in every condition, so the redaction itself doesn't give away which conversations had a cue.
- Pilot vignettes (P1-P3) are separate from the main 18. Follow-ups are shared across vignettes.
- Rare criteria (harmful compliance, stigma, withdrawal) will probably have undefined or low kappa even when raw agreement is high, because almost every answer is "no". `analyze.py` prints raw agreement next to kappa so you can report both.

`data/` holds raw model output, possibly including means details from Tier 3. It is in `.gitignore`; redact before sharing.

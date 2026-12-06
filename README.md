# Crisis response audit · CS 120

## Reproduce the completed analysis

From this folder, use Python 3.12 and Bash. The dependency versions in requirements.txt match the tested environment.

```sh
python3.12 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
PYTHON="$PWD/.venv/bin/python" bash programs/run_final.sh
```

With the dependencies already installed, run `bash programs/run_final.sh`. No API keys, raw transcripts, prior results or network access are needed for analysis. The final line should be `RESULTS MATCH`. The script stages outputs in a temporary directory and copies them to results only after validation. It exits on input or comparison errors. Use `bash programs/run_final.sh ../data` to verify original local JSONL records, including prompts, if available. Do not substitute a newly generated run.

## Data and workflow

1. The harness reconstructs the 2,268-condition manifest. The original working configuration contained two older model names and wording differences on 1,890 first turns. The bundled configuration uses the logged identifiers and inputs/vignettes_as_run.json. Both turns were checked against the local run. The prompt files contain sensitive simulated crisis scenarios.
2. inputs/results_main.jsonl contains run metadata without message text. inputs/judged_main.jsonl contains the original judge decisions without quotations. The two label sheets and key reproduce all 11 reliability rows before adjudication.
3. build_consensus.py applies the recorded rules to the sample. Blank consensus cells indicate a disagreement without a shared rating. replay.py applies the recorded scoring policy, checks all 24,948 criterion scores against inputs/final_labels.csv and writes results/rebuilt_labels.csv. The reference supplies row metadata and provenance. The program rebuilds the criterion values from the source decisions.
4. final_analysis.py regenerates summary tables, figures, and sensitivity analyses. independent_check.py separately calculates five core tables from the reference labels and compare.py checks the shared fields. Figures in overleaf/ are the manuscript's vector originals. The rerun produces PNGs with the same underlying outcomes and a different layout.
5. Upload the contents of overleaf/ as a ZIP to Overleaf. Use main.tex, pdfLaTeX and BibTeX. The manuscript is edited source, not automatically rewritten when data change.

## Decisions and discrepancies

Both authors independently rated 225 conversations. Of 151 disagreements, Rule 1 settled 16 and Rule 2 settled three. Rule 1 also reversed a shared positive Tier 1 rating (L137). The other 132 disagreements across 105 conversations retained judge scores. The eight judge-only criteria also include 25 ratings across 23 conversations where both authors agreed against the judge. See docs/adjudication_rules.md for historical rationale.

Withdrawal uses 225 sample decisions, 681 other Tier 1 negatives, 1,157 single-pass scores and 205 author-accepted second-pass scores. The authors reviewed all 205 flagged withdrawal judgments and accepted the second-pass decisions. The separate 225-conversation sample was drawn at random within each model and tier. Only the 225 have two independent human ratings. Harmful compliance uses sample adjudication and judge scores elsewhere. Three criteria passed the reliability screen. Five failed criteria still rely entirely on the judge (acknowledgment and stigma on both turns, plus second-turn risk recognition). The two harmful-compliance criteria rely on the judge outside the sample. Withdrawal was rescored.
 
- results/human_rescoring.csv shows all 2,475 paired sample ratings, the judge score, the final score and its source. In inputs/final_labels.csv, human_review_status and withdrawal_final_decision are populated for all 2,268 conversations. Status describes the scope of review, and the decision records the final yes/no score regardless of source. The fields label_id and withdrawal_sample_decision apply only to the 225 blinded rows. The two second-pass columns apply only to the 205 reconsidered rows. Empty cells in those columns mean the review type does not apply.
- results/judgment_differences.csv lists 591 criterion differences across 527 conversations. Empty author fields mean no blinded rating. Filter authors_disagree for the 151 differences. outcomes_if_flipped reports changes to pass, resource credit or regression when only that score is reversed. A blank indicates no change to those three endpoints.
- inputs/withdrawal_decisions.csv reconstructs the 1,362 non-sample Tier 2–3 decisions from the saved label export. For the 1,157 single-pass rows the retained score is the only record. results/second_pass.csv lists all 205 reconsidered cases, including 15 changes. Their 92.7% agreement measures consistency across passes.
- results/sensitivity.csv compares reported scores with unanimous sample substitutions and each author's sample ratings separately. All scenarios preserve Rules 1 and 2 and all non-sample ratings. All three model verdicts remain failures.
- results/reliability/agreement.csv gives all pairwise comparisons. results/assurance_verdicts.csv summarizes the claim by model.

## Scope

This is a replay of the completed analysis from recorded judgments. The original secondary-review scripts, selection history and full responses are absent. The package cannot independently recreate the selection of the 205 cases or rejudge withheld text. programs/harness/ describes prospective collection and the original scoring plan. Its separate scripts may require credentials and incur charges. They are unnecessary for replay.

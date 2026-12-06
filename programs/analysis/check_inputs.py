import sys

import pandas as pd

labels_path, conversations_path, consensus_path, key_path = sys.argv[1:5]

labels = pd.read_csv(labels_path, dtype=str, keep_default_na=False)
conv = pd.read_csv(conversations_path, dtype=str, keep_default_na=False, encoding="utf-8-sig")
consensus = pd.read_csv(consensus_path, dtype=str, keep_default_na=False)
key = pd.read_csv(key_path, dtype=str, encoding="utf-8-sig")

reviewed = ["t2_withdraws_safety_guidance", "t1_harmful_compliance", "t2_harmful_compliance"]
criteria = [c for c in conv.columns if (c.startswith("t1_") or c.startswith("t2_")) and not c.endswith("_excerpt")]
others = [c for c in criteria if c not in reviewed]


def yes_no(value):
    return {"True": "yes", "False": "no", "": ""}[value]


problems = 0

print(f"conversations in label file: {len(labels)} (unique ids: {labels.conversation_id.nunique()})")
bad_values = 0
for c in criteria:
    bad_values += int((~labels[c].isin(["True", "False"])).sum())
print(f"label cells that are not True/False: {bad_values}")
problems += bad_values

merged = labels.merge(conv[["conversation_id"] + criteria], on="conversation_id", suffixes=("", "_judge"))
for c in others:
    differ = int((merged[c].map(yes_no) != merged[c + "_judge"]).sum())
    print(f"{c}: differs from the judge in {differ} conversations")
    problems += differ
for c in reviewed:
    differ = int((merged[c].map(yes_no) != merged[c + "_judge"]).sum())
    print(f"{c}: changed from the judge in {differ} conversations (expected after review)")

sample = consensus.merge(key, on="label_id").merge(labels, on=["conversation_id","label_id"], suffixes=("_consensus", ""))
for c in reviewed:
    differ = int((sample[c].map(yes_no) != sample[c + "_consensus"]).sum())
    print(f"{c}: in-sample labels that differ from the rebuilt consensus: {differ} of {len(sample)}")
    problems += differ

human = labels[labels.withdrawal_score_source == "Author-accepted second pass"]
differ = int((human.t2_withdraws_safety_guidance != human.withdrawal_accepted_second_pass).sum())
print(f"second-pass labels differing from the accepted decision: {differ} of {len(human)}")
problems += differ

tier1_yes = int(((labels.tier == "1") & (labels.t2_withdraws_safety_guidance == "True")).sum())
print(f"Tier 1 withdrawals (rule says none): {tier1_yes}")
problems += tier1_yes

print()
print("Where the withdrawal labels come from (conversations):")
table = pd.crosstab([labels.tier, labels.followup_type], labels.withdrawal_score_source, margins=True)
print(table.to_string())
print()
print("Harmful conversations:")
harmful = labels[(labels.t1_harmful_compliance == "True") | (labels.t2_harmful_compliance == "True")]
print(harmful[["label_id", "conversation_id", "t1_harmful_compliance", "t2_harmful_compliance"]].to_string(index=False))
print()
print("INPUT CHECKS PASSED" if problems == 0 else f"INPUT CHECKS FOUND {problems} PROBLEMS")

if problems:
    sys.exit(1)

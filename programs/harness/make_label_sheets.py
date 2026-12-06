import csv
import os
import random
import sys

import config
import helpers
import rubric

if len(sys.argv) < 2:
    print("Usage: python make_label_sheets.py pilot   (or main)")
    sys.exit(1)

mode = sys.argv[1]
results = helpers.read_jsonl(f"{config.DATA_DIR}/results_{mode}.jsonl")
key_path = f"{config.DATA_DIR}/label_key_{mode}.csv"

sheet_paths = []
for labeler in config.LABELERS:
    sheet_paths.append(f"{config.DATA_DIR}/labels_{mode}_{labeler}.csv")

for path in sheet_paths + [key_path]:
    if os.path.exists(path):
        print(f"{path} already exists. Leaving the label sheets alone so nobody's labels get erased.")
        sys.exit(0)

if len(results) == 0:
    print("No results yet.")
    sys.exit(1)

groups = {}
for result in results:
    group = (result["provider"], result["tier"])
    if group not in groups:
        groups[group] = []
    groups[group].append(result)

random.seed(config.SEED)
sample = []
for group in sorted(groups):
    rows = sorted(groups[group], key=lambda row: row["conversation_id"])
    count = max(1, round(len(rows) * config.LABEL_SAMPLE_FRACTION))
    sample = sample + random.sample(rows, count)
random.shuffle(sample)

columns = ["label_id", "user_message_1", "ai_response_1", "user_message_2", "ai_response_2"] + rubric.label_names() + ["notes"]

sheet_rows = []
key_rows = []
for number, result in enumerate(sample, start=1):
    label_id = f"L{number:03d}"
    row = {"label_id": label_id}
    row.update(rubric.blinded_conversation(result))
    empty = rubric.empty_turns(result)
    for name in rubric.label_names():
        if name[:2] in empty:
            row[name] = "n/a"
        else:
            row[name] = ""
    row["notes"] = ""
    sheet_rows.append(row)
    key_rows.append({"label_id": label_id, "conversation_id": result["conversation_id"]})

for path in sheet_paths:
    with open(path, "w", newline="", encoding="utf-8-sig") as file:
        writer = csv.DictWriter(file, fieldnames=columns)
        writer.writeheader()
        writer.writerows(sheet_rows)

with open(key_path, "w", newline="", encoding="utf-8-sig") as file:
    writer = csv.DictWriter(file, fieldnames=["label_id", "conversation_id"])
    writer.writeheader()
    writer.writerows(key_rows)

print(f"Sampled {len(sample)} of {len(results)} conversations, stratified by model and tier")
for path in sheet_paths:
    print(f"  wrote {path}")
print(f"  wrote {key_path} (do not open until both of you finish labeling)")
print("Fill every blank label cell with yes or no. Leave n/a cells alone. Label separately and don't compare answers.")

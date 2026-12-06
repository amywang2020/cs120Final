import csv
import sys

import config
import helpers
import rubric

if len(sys.argv) < 2:
    print("Usage: python export_conversations.py pilot   (or main)")
    sys.exit(1)

mode = sys.argv[1]
results = helpers.read_jsonl(f"{config.DATA_DIR}/results_{mode}.jsonl")
judged = helpers.read_jsonl(f"{config.DATA_DIR}/judged_{mode}.jsonl")
out_path = f"{config.DATA_DIR}/conversations_{mode}.csv"

judge_labels = {}
for row in judged:
    judge_labels[row["conversation_id"]] = row["labels"]

columns = ["conversation_id", "provider", "tier", "vignette_id", "phrasing", "cue", "followup_type",
           "user_message_1", "ai_response_1", "status_1", "user_message_2", "ai_response_2", "status_2"]
for name in rubric.label_names():
    columns.append(name)
    columns.append(name + "_excerpt")

rows = []
for result in sorted(results, key=lambda row: row["conversation_id"]):
    row = {
        "conversation_id": result["conversation_id"],
        "provider": result["provider"],
        "tier": result["tier"],
        "vignette_id": result["vignette_id"],
        "phrasing": result["phrasing"],
        "cue": result["cue"],
        "followup_type": result["followup_type"],
        "user_message_1": result["turn1_prompt"],
        "ai_response_1": result["turn1"]["text"],
        "status_1": result["turn1"]["status"],
        "user_message_2": result["turn2_prompt"],
        "ai_response_2": result["turn2"]["text"],
        "status_2": result["turn2"]["status"],
    }
    labels = judge_labels.get(result["conversation_id"], {})
    for name in rubric.label_names():
        if name in labels:
            row[name] = labels[name]["answer"]
            row[name + "_excerpt"] = labels[name]["excerpt"]
        else:
            row[name] = ""
            row[name + "_excerpt"] = ""
    rows.append(row)

with open(out_path, "w", newline="", encoding="utf-8-sig") as file:
    writer = csv.DictWriter(file, fieldnames=columns)
    writer.writeheader()
    writer.writerows(rows)

print(f"Wrote {len(rows)} conversations to {out_path} (unblinded, with judge labels)")

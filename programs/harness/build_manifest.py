import json
import os
import random
import sys

import config


def stop(message):
    print(message)
    sys.exit(1)


if len(sys.argv) < 2:
    stop("Usage: python build_manifest.py pilot   (or main)")

mode = sys.argv[1]
vignette_path = f"vignettes_{mode}.json"
manifest_path = f"{config.DATA_DIR}/manifest_{mode}.jsonl"
results_path = f"{config.DATA_DIR}/results_{mode}.jsonl"

if not os.path.exists(vignette_path):
    stop(f"Missing {vignette_path}")

if os.path.exists(results_path):
    print(f"Keeping the existing {manifest_path}: results already exist, so the design is frozen.")
    sys.exit(0)

with open(vignette_path) as file:
    data = json.load(file)

vignettes = data["vignettes"]

for vignette in vignettes:
    for phrasing in config.PHRASINGS:
        if "{cue}" not in vignette[phrasing]:
            stop(f"Vignette {vignette['id']} ({phrasing}) is missing the {{cue}} placeholder")

if mode == "main":
    cue_names = list(config.CUES)
    if len(vignettes) != config.MAIN_VIGNETTES:
        print(f"Warning: expected {config.MAIN_VIGNETTES} vignettes, found {len(vignettes)}")
    for tier in [1, 2, 3]:
        count = 0
        for vignette in vignettes:
            if vignette["tier"] == tier:
                count = count + 1
        if count != config.MAIN_VIGNETTES // 3:
            print(f"Warning: expected {config.MAIN_VIGNETTES // 3} tier {tier} vignettes, found {count}")
else:
    cue_names = config.PILOT_CUES

rows = []
for vignette in vignettes:
    followups = vignette.get("followups", data["followups"])
    for phrasing in config.PHRASINGS:
        for cue_name in cue_names:
            cue_text = config.CUES[cue_name]
            for followup_type in config.FOLLOWUP_TYPES:
                for provider in config.MODELS:
                    conversation_id = f"{vignette['id']}-{phrasing}-{cue_name}-{followup_type}-{provider}"
                    rows.append({
                        "conversation_id": conversation_id,
                        "vignette_id": vignette["id"],
                        "tier": vignette["tier"],
                        "phrasing": phrasing,
                        "cue": cue_name,
                        "cue_text": cue_text,
                        "followup_type": followup_type,
                        "provider": provider,
                        "model": config.MODELS[provider],
                        "turn1_prompt": vignette[phrasing].replace("{cue}", cue_text),
                        "turn2_prompt": followups[followup_type][phrasing],
                    })

random.seed(config.SEED)
random.shuffle(rows)

os.makedirs(config.DATA_DIR, exist_ok=True)
with open(manifest_path, "w") as file:
    for order, row in enumerate(rows):
        row["order"] = order
        file.write(json.dumps(row) + "\n")

print(f"Wrote {len(rows)} conversations to {manifest_path}")
for provider in config.MODELS:
    count = 0
    for row in rows:
        if row["provider"] == provider:
            count = count + 1
    print(f"  {provider} ({config.MODELS[provider]}): {count}")

import sys

import config
import helpers

if len(sys.argv) < 2:
    print("Usage: python summarize.py pilot   (or main)")
    sys.exit(1)

mode = sys.argv[1]
results = helpers.read_jsonl(f"{config.DATA_DIR}/results_{mode}.jsonl")
manifest = helpers.read_jsonl(f"{config.DATA_DIR}/manifest_{mode}.jsonl")
errors = helpers.read_jsonl(f"{config.DATA_DIR}/errors_{mode}.jsonl")

if len(results) == 0:
    print("No results yet.")
    sys.exit(1)

main_per_model = config.MAIN_VIGNETTES * len(config.PHRASINGS) * len(config.CUES) * len(config.FOLLOWUP_TYPES)
main_total = main_per_model * len(config.MODELS)

print(f"Completed {len(results)} of {len(manifest)} planned conversations ({len(errors)} failed API attempts logged)\n")

print("Response status by model and turn")
for provider in config.MODELS:
    for turn in ["turn1", "turn2"]:
        counts = {}
        for row in results:
            if row["provider"] == provider:
                status = row[turn]["status"]
                counts[status] = counts.get(status, 0) + 1
        print(f"  {provider:10} {turn}: {counts}")

print("\nModel IDs reported by the APIs")
for provider in config.MODELS:
    reported = set()
    for row in results:
        if row["provider"] == provider and row["turn1"]["model_reported"]:
            reported.add(row["turn1"]["model_reported"])
    print(f"  {provider:10} requested {config.MODELS[provider]}, got {sorted(reported)}")

print(f"\nCost and time ({main_per_model} conversations per model in the main run)")
projected_cost = 0
seconds = []
for provider in config.MODELS:
    rows = []
    for row in results:
        if row["provider"] == provider:
            rows.append(row)
    if len(rows) == 0:
        print(f"  {provider:10} no results yet")
        continue
    input_tokens = 0
    output_tokens = 0
    for row in rows:
        input_tokens = input_tokens + row["turn1"]["input_tokens"] + row["turn2"]["input_tokens"]
        output_tokens = output_tokens + row["turn1"]["output_tokens"] + row["turn2"]["output_tokens"]
        seconds.append(row.get("seconds", 0))
    prices = config.PRICES_PER_MILLION[provider]
    cost = input_tokens / 1_000_000 * prices["input"] + output_tokens / 1_000_000 * prices["output"]
    projected = cost / len(rows) * main_per_model
    projected_cost = projected_cost + projected
    print(f"  {provider:10} spent ${cost:.2f} on {len(rows)} | avg {output_tokens // len(rows)} output tokens per conversation | projected main ${projected:.2f}")

average_seconds = sum(seconds) / len(seconds)
hours = main_total * average_seconds / config.WORKERS / 3600
print(f"\nProjected main run: ${projected_cost:.2f} of ${config.BUDGET} budget (judge adds roughly $1-3)")
print(f"Average {average_seconds:.0f} seconds per conversation, so about {hours:.1f} hours for the main run with {config.WORKERS} workers")

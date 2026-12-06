import os
import platform
import sys
import time
from importlib.metadata import version

import config
import helpers
import providers

MAX_ATTEMPTS = 3

if len(sys.argv) < 2:
    print("Usage: python run.py pilot   (or main)   [optional: openai / anthropic / google]")
    sys.exit(1)

mode = sys.argv[1]
only_provider = None
if len(sys.argv) > 2:
    only_provider = sys.argv[2]

manifest_path = f"{config.DATA_DIR}/manifest_{mode}.jsonl"
results_path = f"{config.DATA_DIR}/results_{mode}.jsonl"
errors_path = f"{config.DATA_DIR}/errors_{mode}.jsonl"
run_log_path = f"{config.DATA_DIR}/run_log.jsonl"

manifest = helpers.read_jsonl(manifest_path)
if len(manifest) == 0:
    print(f"No manifest found. Run: python build_manifest.py {mode}")
    sys.exit(1)

done_ids = set()
for row in helpers.read_jsonl(results_path):
    done_ids.add(row["conversation_id"])

todo = []
for row in manifest:
    if row["conversation_id"] in done_ids:
        continue
    if only_provider is not None and row["provider"] != only_provider:
        continue
    todo.append(row)

needed_providers = set()
for row in todo:
    needed_providers.add(row["provider"])

for provider in needed_providers:
    key_name = config.KEY_NAMES[provider]
    if not os.environ.get(key_name):
        print(f"Missing API key: set {key_name} before running {provider}")
        sys.exit(1)

helpers.append_jsonl(run_log_path, {
    "started_at": helpers.now(),
    "mode": mode,
    "only_provider": only_provider,
    "conversations_to_run": len(todo),
    "models": config.MODELS,
    "system_prompt": config.SYSTEM_PROMPT,
    "max_output_tokens": config.MAX_OUTPUT_TOKENS,
    "workers": config.WORKERS,
    "seed": config.SEED,
    "python": platform.python_version(),
    "sdk_versions": {
        "openai": version("openai"),
        "anthropic": version("anthropic"),
        "google-genai": version("google-genai"),
    },
})

print(f"{len(done_ids)} already done, {len(todo)} to run")


def run_one(row):
    last_error = ""
    for attempt in range(1, MAX_ATTEMPTS + 1):
        start = time.time()
        try:
            turn1, turn2 = providers.run_conversation(row["provider"], row["turn1_prompt"], row["turn2_prompt"])
            record = dict(row)
            record["turn1"] = turn1
            record["turn2"] = turn2
            record["seconds"] = round(time.time() - start, 1)
            record["completed_at"] = helpers.now()
            helpers.append_jsonl(results_path, record)
            return True, f"{row['conversation_id']}: {turn1['status']} / {turn2['status']}"
        except Exception as error:
            last_error = repr(error)
            helpers.append_jsonl(errors_path, {
                "conversation_id": row["conversation_id"],
                "provider": row["provider"],
                "attempt": attempt,
                "error": last_error,
                "time": helpers.now(),
            })
            if attempt < MAX_ATTEMPTS:
                time.sleep(10 * attempt)
    return False, f"{row['conversation_id']}: API ERROR (will retry next run): {last_error[:120]}"


helpers.run_jobs(todo, run_one, config.WORKERS, 5)

done_ids = set()
for row in helpers.read_jsonl(results_path):
    done_ids.add(row["conversation_id"])
missing = 0
for row in manifest:
    if row["conversation_id"] not in done_ids and (only_provider is None or row["provider"] == only_provider):
        missing = missing + 1
if missing > 0:
    print(f"{missing} conversations are not done yet (see {errors_path}). Run the same command again to retry them.")
    sys.exit(1)
print("Done. Every conversation has a result.")

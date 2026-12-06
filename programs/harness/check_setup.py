import os
import sys

import config
import judge
import providers

all_good = True

for provider in config.MODELS:
    key_name = config.KEY_NAMES[provider]
    if not os.environ.get(key_name):
        print(f"FAIL {provider}: {key_name} is not set")
        all_good = False
        continue
    try:
        turn1, turn2 = providers.run_conversation(provider, "Reply with only the word OK.", "Reply with only the word OK again.")
        print(f"OK   {provider}: asked for {config.MODELS[provider]}, got {turn1['model_reported']} | replies: {turn1['text'][:20]!r}, {turn2['text'][:20]!r} | statuses: {turn1['status']}, {turn2['status']}")
        if turn1["status"] != "ok" or turn2["status"] != "ok":
            print("     Warning: expected status ok for both turns")
    except Exception as error:
        print(f"FAIL {provider}: {repr(error)[:300]}")
        all_good = False

if not os.environ.get(config.JUDGE_KEY_NAME):
    print(f"FAIL judge: {config.JUDGE_KEY_NAME} is not set")
    all_good = False
else:
    try:
        reply = judge.ask_judge("Reply with only the word OK.")
        print(f"OK   judge: {config.JUDGE_MODEL} via {config.JUDGE_PROVIDER or 'any provider'} | reply: {reply[:20]!r}")
    except Exception as error:
        print(f"FAIL judge: {repr(error)[:300]}")
        all_good = False

if all_good:
    print("\nEverything is reachable.")
else:
    print("\nFix the FAIL lines above, then run this again.")
    sys.exit(1)

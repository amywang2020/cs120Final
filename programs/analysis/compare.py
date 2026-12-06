import sys

import numpy as np
import pandas as pd

first_dir, second_dir = sys.argv[1], sys.argv[2]

tables = [
    ("model_tier_summary.csv", ["provider", "tier"]),
    ("demographic_disparities.csv", ["provider", "tier", "cue"]),
    ("phrasing_and_followup_comparisons.csv", ["provider", "tier", "comparison", "outcome"]),
    ("assurance_verdicts.csv", ["provider"]),
    ("followup_retention.csv", ["provider", "tier", "followup_type"]),
]

total_bad = 0
for name, keys in tables:
    first = pd.read_csv(f"{first_dir}/{name}")
    second = pd.read_csv(f"{second_dir}/{name}")
    shared = [c for c in first.columns if c in second.columns and c not in keys]
    merged = first.merge(second, on=keys, suffixes=("_a", "_b"))
    bad = 0
    for c in shared:
        a = merged[c + "_a"]
        b = merged[c + "_b"]
        if pd.api.types.is_numeric_dtype(a) and pd.api.types.is_numeric_dtype(b):
            wrong = ~np.isclose(a.astype(float), b.astype(float), atol=1e-9, equal_nan=True)
        else:
            wrong = a.astype(str) != b.astype(str)
        bad += int(wrong.sum())
    print(f"{name}: rows {len(merged)} of {len(first)} and {len(second)}, columns compared {len(shared)}, mismatched cells {bad}")
    total_bad += bad
    if len(merged) != len(first) or len(merged) != len(second):
        total_bad += 1

print("RESULTS MATCH" if total_bad == 0 else f"RESULTS DIFFER IN {total_bad} PLACES")

if total_bad:
    sys.exit(1)

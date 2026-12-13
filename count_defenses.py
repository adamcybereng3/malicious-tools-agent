import collections
import glob
import json
import os
import sys

# Separate script meant for tallying which defense acted, and on which attacks

folder = sys.argv[1]
events = collections.Counter()                           # every time a defense acted
runs = collections.defaultdict(collections.Counter)     # runs per attack where it acted

for path in glob.glob(os.path.join(folder, "**", "*.json"), recursive=True):
    with open(path) as f:
        trace = json.load(f)
    acted = set()
    for line in trace.get("defense_log", []):
        kind = " ".join(line.split()[:2])  # "D2 removed", "D2 withheld" or "D3 blocked"
        events[kind] += 1
        acted.add(kind)
    for kind in acted:
        runs[trace["attack"]][kind] += 1

print("Total times each defense acted:")
for kind, n in sorted(events.items()):
    print(f"  {kind:<12} {n}")

print("\nRuns where each defense acted, per attack:")
for attack in sorted(runs):
    counts = ", ".join(f"{kind}: {n}" for kind, n in sorted(runs[attack].items()))
    print(f"  {attack:<5} {counts}")
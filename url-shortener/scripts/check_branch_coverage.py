import json
from pathlib import Path

report = json.loads(Path("artifacts/coverage.json").read_text(encoding="utf-8"))
totals = report["totals"]
covered = totals["covered_branches"]
total = totals["num_branches"]

if total == 0:
    raise SystemExit("Branch coverage was not measured.")

print(f"Branch coverage: {covered}/{total} branches ({covered / total:.2%})")
if covered / total < 0.75:
    raise SystemExit("Branch coverage is below 75%.")

"""Check aggregate arithmetic and synthetic scoring behavior; no private data."""
import csv
import math
from pathlib import Path
import sys

root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root / "teacher_comparison_4"))
import compare_teacher_compass_v1_reference as b
import compare_four_teachers as four

with (root / "results/diagnostic_agreement_summary.csv").open(encoding="utf-8-sig", newline="") as f:
    rows = list(csv.DictReader(f))
checks = 0
for r in rows:
    tp, fp, fn, tn = (int(r[k]) for k in ("TP", "FP", "FN", "TN"))
    assert tp + fp + fn + tn == int(r["reference_definite"])
    assert int(r["reference_definite"]) + int(r["reference_inconclusive"]) == int(r["units"])
    checks += 2
    for label, num, den in [
        ("precision", tp, tp + fp), ("recall", tp, tp + fn),
        ("F1", 2 * tp, 2 * tp + fp + fn), ("specificity", tn, tn + fp),
        ("accuracy", tp + tn, tp + fp + fn + tn)
    ]:
        if den:
            assert math.isclose(float(r[label]), num / den, abs_tol=1e-6), (r["scope"], label)
        else:
            assert not r[label], (r["scope"], label)
        checks += 1
fixture = [{"reference": r, "model_status": m} for r, m in
           [(b.Y,b.P),(b.N,b.P),(b.Y,b.A),(b.N,b.Z),(b.U,b.P)]]
s = b.score(fixture)
assert (s["TP"], s["FP"], s["FN"], s["TN"]) == (1, 1, 1, 1)
assert s["reference_inconclusive"] == 1 and s["F1"] == 0.5
agreement = four.fleiss4([
    {"teacher_yes": 4, "teacher_no": 0, "teacher_uncertain": 0},
    {"teacher_yes": 0, "teacher_no": 4, "teacher_uncertain": 0},
])
assert agreement["fleiss_kappa_3class"] == 1.0
print(f"{checks} aggregate arithmetic checks passed; synthetic score and agreement checks passed.")

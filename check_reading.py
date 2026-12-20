"""Small dependency-free smoke check of the archived assessment bank."""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from modules.comprehension_analyzer import ASSESSMENTS, analyze_comprehension

assert len(ASSESSMENTS) == 3
for aid, assessment in ASSESSMENTS.items():
    questions = assessment["questions"]
    assert len(questions) == 16
    answers = [q["answer"] for q in questions]
    assert analyze_comprehension(aid, answers)["accuracy"] == 100
    try:
        analyze_comprehension(aid, answers[:-1])
    except ValueError:
        pass
    else:
        raise AssertionError(f"{aid}: incomplete responses not rejected")
print("Three 16-item assessments passed full-key scoring and incomplete-response checks.")

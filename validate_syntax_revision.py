"""Run from the extracted syntax_revision folder using gector_env.

This is a fixed targeted regression suite, NOT a test of educational validity.
All tests run against the candidate module sitting beside this file.
"""
from __future__ import annotations

import argparse
import importlib.util
from pathlib import Path

from syntax_analyzer import analyze_syntax


# Tests are grouped before examining the revised outputs. Valid cases must
# have no counted issue; review alone is allowed, and never counts as errors.
VALID = [
    ("Imperative", "Please join us."),
    ("Imperative", "Don't forget your homework."),
    ("Copular imperative", "Be careful."),
    ("Existential", "There is a problem."),
    ("Copular declarative", "She is happy."),
    ("Ordinary auxiliary order", "I have just finished."),
    ("Relative clause", "The student who lives nearby walks to school."),
    ("Appositive", "I, a student, study every day."),
    ("Optional comma after intro clause", "Although it was cold we played outside."),
    ("Degree adverb", "Because the weather was so cold, we stayed home."),
    ("Separate valid coordination", "Although it rained, we played but got wet."),
    ("Valid connector sequence", "We waited, and so we missed the bus."),
    ("Grammatical but marked adverbial", "She every day studies English."),
    ("Acceptable exclamation", "What a wonderful day!"),
]
# The target category must be retained; other unexpected counted categories
# are failures as they can indicate overlap or a second false positive.
POSITIVE = [
    ("Nominal fragment", "The beautiful garden.", "Sentence Fragments"),
    ("Nominal fragment", "A large red truck.", "Sentence Fragments"),
    ("Standalone subordinate", "Because I was tired.", "Clause Structure"),
    ("Standalone subordinate", "Although she was hungry.", "Clause Structure"),
    ("Contrast pair", "Although it rained, but we played.", "Clause Structure"),
    ("Cause-result pair", "Because he was sick, so he stayed home.", "Clause Structure"),
]
# These are parser-dependent candidate patterns. A review is acceptable for
# the narrowly scoped conservative analyzer; a complete miss is reported.
PROBES = [
    ("Preverbal object", "I apples eat every day.", "Word Order"),
    ("Determiner modification", "I like very this class.", "Word Order"),
    ("Subjectless finite clause", "Went to school yesterday.", "Sentence Fragments"),
]


def load_baseline(path):
    spec = importlib.util.spec_from_file_location("syntax_baseline", path)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"Cannot load baseline: {path}")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module.analyze_syntax


def review_areas(result):
    return {group["area"] for group in result.get("teacher_review", [])}


def retained_areas(result):
    return {area for area, count in result["issue_counts"].items() if count}


def assert_contract(result):
    assert result["total_issues"] == sum(result["issue_counts"].values())
    retained = result["main_weaknesses"] + result["isolated_issues"]
    assert {g["area"]: g["count"] for g in retained} == result["issue_counts"]
    assert all(g["count"] >= 2 for g in result["main_weaknesses"])
    assert all(g["count"] == 1 for g in result["isolated_issues"])
    assert result["priorities"] == [g["area"] for g in result["main_weaknesses"]]
    for g in retained + result["teacher_review"]:
        assert g["count"] == len(g["examples"])
        assert all(x.get("sentence") and x.get("reason") for x in g["examples"])
    # Review does not alter retained counts, even when both routes occur for
    # distinct sentences in the same category.
    assert sum(g["count"] for g in retained) == result["total_issues"]


def show(areas):
    return ", ".join(sorted(areas)) or "none"


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--baseline", type=Path, help="Optional path to your original syntax_analyzer.py")
    args = p.parse_args()
    baseline = load_baseline(args.baseline.resolve()) if args.baseline else None
    failures = []
    before_false = after_false = 0
    strict_total = len(VALID) + len(POSITIVE) + 4
    print("Teacher Compass syntax revision — targeted regression checks")
    print("\nVALID SENTENCES (expected no counted issue; review alone is allowed)")
    for label, sentence in VALID:
        result = analyze_syntax(sentence)
        assert_contract(result)
        passed = not retained_areas(result)
        if not passed:
            failures.append(f"Valid: {label}")
        after_false += not passed
        before = ""
        if baseline:
            old = retained_areas(baseline(sentence))
            before_false += bool(old)
            before = f" | baseline: {show(old)}"
        print(f"{'PASS' if passed else 'FAIL'} {label}: {show(retained_areas(result))}; "
              f"review: {show(review_areas(result))}{before}")
    print("\nCLEAR INCORRECT STRUCTURES (expected category retained)")
    for label, sentence, expected in POSITIVE:
        result = analyze_syntax(sentence)
        assert_contract(result)
        passed = retained_areas(result) == {expected}
        if not passed:
            failures.append(f"Positive: {label}")
        before = f" | baseline: {show(retained_areas(baseline(sentence)))}" if baseline else ""
        print(f"{'PASS' if passed else 'FAIL'} {label}: {show(retained_areas(result))}; "
              f"review: {show(review_areas(result))}{before}")
    print("\nCOVERAGE PROBES (retained or review; misses explicitly reported)")
    misses = []
    for label, sentence, expected in PROBES:
        result = analyze_syntax(sentence)
        assert_contract(result)
        state = ("RETAINED" if expected in retained_areas(result) else
                 "REVIEW" if expected in review_areas(result) else "MISS")
        if state == "MISS":
            misses.append(label)
        print(f"{state} {label}: {show(retained_areas(result))}; review: {show(review_areas(result))}")

    print("\nAGGREGATION AND BOUNDARIES")
    # Two distinct examples count twice; an isolated event is not a repeated weakness.
    checks = []
    result = analyze_syntax("The beautiful garden. A large red truck.")
    assert_contract(result)
    checks.append(("Repeated fragments", result["issue_counts"].get("Sentence Fragments")==2
                   and any(g["area"]=="Sentence Fragments" for g in result["main_weaknesses"])))
    result = analyze_syntax("The beautiful garden.")
    assert_contract(result)
    checks.append(("One fragment remains isolated", result["issue_counts"].get("Sentence Fragments")==1
                   and not result["main_weaknesses"]))
    result = analyze_syntax("Because I was tired.")
    assert_contract(result)
    checks.append(("Dependent-clause deduplication", result["issue_counts"]=={"Clause Structure":1}))
    result = analyze_syntax("")
    assert_contract(result)
    checks.append(("Empty sample", result["sentence_count"]==0 and result["total_issues"]==0))
    for label, passed in checks:
        if not passed:
            failures.append(label)
        print(f"{'PASS' if passed else 'FAIL'} {label}")

    print("\nSUMMARY")
    print(f"Strict regression checks: {strict_total-len(failures)}/{strict_total}")
    if baseline:
        print(f"Valid examples incorrectly counted by baseline: {before_false}/{len(VALID)}")
    print(f"Valid examples incorrectly counted by candidate: {after_false}/{len(VALID)}")
    print(f"Coverage probes retained or reviewed: {len(PROBES)-len(misses)}/{len(PROBES)}")
    if misses:
        print("Coverage misses to review:", "; ".join(misses))
    if failures:
        print("Do not replace the original module yet. Failed:", "; ".join(failures))
        raise SystemExit(1)
    print("All strict checks passed. Report coverage probes separately; this is not proof of diagnostic accuracy.")


if __name__ == "__main__":
    main()

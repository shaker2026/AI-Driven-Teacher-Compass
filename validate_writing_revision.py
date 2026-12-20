"""Controlled checks on writing screening and reporting, not educational validity."""
from __future__ import annotations
import importlib.util
from pathlib import Path
import writing_analyzer as w


def load_runner():
    p = Path(__file__).with_name("multi_student_diagnostic_research.py")
    spec = importlib.util.spec_from_file_location("research_runner_writing_test", p)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def rule_ids(result):
    return [e["rule"] for e in result["evidence"]]


def synthetic(expression, count):
    return [{"expression": expression, "category": w.EXPRESSION_CATEGORY[expression],
             "sentence": "Controlled count fixture."} for _ in range(count)]


def main():
    checks = []
    def check(label, value, detail=""):
        checks.append((label, bool(value)))
        print(f"{'PASS' if value else 'FAIL'} {label}" + (f": {detail}" if detail else ""))

    print("Teacher Compass Writing Skills — targeted implementation checks")
    print("\nPARAGRAPH AND SAMPLE STRUCTURE (live spaCy)")
    sentence = "We read books."
    paragraph = lambda n: " ".join([sentence]*n)
    check("Blank lines preserved; single newlines are wrapping",
          w.split_paragraphs("One line.\r\nWrapped line.\r\n \r\nNew paragraph.") ==
          ["One line. Wrapped line.", "New paragraph."])
    for name, text, expected, counts in [
        ("Empty sample", "", [], []),
        ("Punctuation-only sample", "...", [], [0]),
        ("Single paragraph: 7 sentences", paragraph(7), [], [7]),
        ("Single paragraph: 8 sentences", paragraph(8), ["single_paragraph_8"], [8]),
        ("Single paragraph: 10 sentences, no duplicate", paragraph(10), ["single_paragraph_8"], [10]),
        ("Multiple paragraphs: 9 and 1 sentences", paragraph(9)+"\n\n"+sentence, [], [9, 1]),
        ("Multiple paragraphs: 10 and 1 sentences", paragraph(10)+"\n\n"+sentence, ["multi_paragraph_10"], [10, 1]),
        ("Two long paragraphs", paragraph(10)+"\n\n"+paragraph(11), ["multi_paragraph_10"]*2, [10, 11]),
    ]:
        result = w.analyze_organization(text)
        actual_counts = [x["sentence_count"] for x in result["paragraph_details"]]
        check(name, rule_ids(result)==expected and actual_counts==counts,
              f"{actual_counts}; {rule_ids(result)}")

    print("\nCONTEXT SCREENING (live spaCy)")
    examples = [
        ("Degree adverb 'so'", "She is so tired.", "so", "EXCLUDE"),
        ("Ordinal 'first'", "The first student arrived.", "first", "EXCLUDE"),
        ("Nominal 'next'", "We took the next bus.", "next", "EXCLUDE"),
        ("Temporal preposition 'after'", "We left after lunch.", "after", "EXCLUDE"),
        ("Temporal preposition 'before'", "We met before class.", "before", "EXCLUDE"),
        ("Enumeration 'first'", "First, we read the story.", "first", "RETAIN"),
        ("Cause connector 'because'", "I stayed home because it rained.", "because", "RETAIN"),
        ("Contrast connector 'however'", "However, we continued.", "however", "RETAIN"),
        ("Ambiguous pro-form 'so'", "I think so.", "so", "REVIEW"),
    ]
    for label, text, expression, expected in examples:
        a, b, c = w.transition_evidence(text)
        actual = [item["status"] for item in a+b+c if item["expression"]==expression]
        check(label, actual==[expected], str(actual))
    a,b,c = w.transition_evidence("On the other hand, we disagree. In\naddition, we have evidence.")
    check("Multiword expressions and wrapping", sorted(x["expression"] for x in a)==["in addition","on the other hand"] and not b and not c)
    check("Whole-word boundaries", not any(w.transition_evidence("Some students arrived beforehand.")))
    a,b,c = w.transition_evidence("We read in\n\nAddition was the next lesson.")
    check("No expression across a paragraph boundary", not any(x["expression"]=="in addition" for x in a+b+c))

    print("\nTHRESHOLDS (controlled counts, independent of parser variation)")
    n7 = synthetic("because", 7)
    n3 = synthetic("however", 3)
    ambiguous = synthetic("so", 1)
    for label, n, retained, review, expected in [
        ("3 sentences: insufficient evidence, even with repeated connector", 3, n7, [], []),
        ("4 sentences: usable", 4, [], [], []),
        ("5 sentences, no transitions", 5, [], [], []),
        ("6 sentences, no transitions", 6, [], [], ["no_transitions_6"]),
        ("8 sentences, no transitions, no duplicate", 8, [], [], ["no_transitions_6"]),
        ("7 sentences, 1 transition", 7, n3[:1], [], []),
        ("8 sentences, 1 transition", 8, n3[:1], [], ["few_transitions_8"]),
        ("8 sentences, 2 transitions", 8, n3[:2], [], []),
        ("2 occurrences: no dominance", 6, n3[:2], [], []),
        ("3 occurrences: dominance", 6, n3, [], ["dominant_transition_70"]),
        ("70% boundary", 8, n7+n3, [], ["dominant_transition_70"]),
        ("Below 70% boundary", 8, n7[:6]+n3, [], []),
        ("Ambiguity blocks zero-transition flag", 6, [], ambiguous, []),
        ("One uncertain connector may defeat very-few threshold", 8, n3[:1], ambiguous, []),
        ("Ambiguity blocks borderline dominance", 8, n7+n3, ambiguous, []),
        ("Robust dominance retained with uncertainty", 8, n7, ambiguous, ["dominant_transition_70"]),
    ]:
        result = w.classify_cohesion(n, retained, [], review)
        check(label, rule_ids(result)==expected and result["evidence_level"]==("Limited" if n<4 else "Usable"),
              f'{result["evidence_level"]}; {rule_ids(result)}')

    print("\nRESEARCH REPORTING (controlled profile)")
    runner=load_runner()
    writing=w.analyze_writing(paragraph(10)+"\n\n"+paragraph(10))
    profile={"needs":[{"dimension":"Writing Skills","area":"Paragraph organization","level":"Confirmed Need","count":2},
                      {"dimension":"Vocabulary","area":"Contextual word choice","level":"Confirmed Need","count":2}],
             "writing":writing,"grammar":{},"syntax":{},"vocabulary":{},"essay":"Controlled fixture."}
    runner.apply_vocab_candidate_policy(profile)
    runner.apply_writing_candidate_policy(profile)
    check("Writing and vocabulary candidates remain preliminary", all(n["level"]=="Preliminary Need" for n in profile["needs"]))
    observations=runner.get_observations(object(),"TC000", profile)
    check("Paragraph and cohesion evidence exported", len(observations)==3
          and {r["source_field"] for r in observations}=={"organization.issues","cohesion.issues"})
    writing=w.analyze_writing("I think so. She is so tired.")
    profile={"needs":[],"writing":writing,"grammar":{},"syntax":{},"vocabulary":{},"essay":"I think so. She is so tired."}
    observations=runner.get_observations(object(),"TC000",profile)
    check("Review and excluded uses exported separately", {o["source_field"] for o in observations}==
          {"cohesion.transition_review","cohesion.excluded_transitions"})
    report=runner.render_student("TC000",profile,object())
    check("Report includes observable evidence", "Writing Skills — observable evidence" in report
          and "Uncertain connector uses" in report and "Excluded non-connector uses" in report)

    passed=sum(ok for _,ok in checks)
    print(f"\nSUMMARY: {passed}/{len(checks)} strict controlled checks")
    if passed!=len(checks):
        print("Do not install; inspect failed checks.")
        for label,ok in checks:
            if not ok:
                print("FAILED:",label)
        raise SystemExit(1)
    print("All strict checks passed. These are implementation checks, not diagnostic accuracy.")

if __name__=="__main__":
    main()

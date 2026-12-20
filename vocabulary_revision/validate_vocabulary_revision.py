"""Controlled validation for the revised Vocabulary module.

Run from the extracted vocabulary_revision folder in gector_env.
The actual spaCy and ERRANT token representations are used. For metric
and routing tests GEC generation is deliberately bypassed or fixed, so
the results verify implementation conditions, not model diagnostic accuracy.
"""
from __future__ import annotations
import importlib.util
from pathlib import Path

import vocabulary_analyzer as v


def find_span(doc, words):
    words = words.split()
    for start in range(len(doc) - len(words) + 1):
        if [t.text.lower() for t in doc[start:start+len(words)]] == [w.lower() for w in words]:
            return doc[start:start+len(words)]
    raise AssertionError(f"Could not align {words!r} in {doc.text!r}")


def route(src, dst, orig, corr, label):
    # ERRANT's annotation/parser is used in the actual analyzer.
    before = v.parse_for_errant(src)
    after = v.parse_for_errant(dst)
    return v.route_edit(orig, corr, label, find_span(before, orig), find_span(after, corr))


ROUTES = [
    ("Non-substantive capitalization", "Cats play.", "cats play.", "Cats", "cats", "R:NOUN", "IGNORE"),
    ("Grammatical inflection", "The student came.", "The students came.", "student", "students", "R:NOUN:NUM", "GRAMMAR_FORM"),
    ("Spelling label", "I stayed becouse it rained.", "I stayed because it rained.", "becouse", "because", "R:SPELL", "SPELLING"),
    ("Named entity substitution", "Luke visited the town.", "John visited the town.", "Luke", "John", "R:NOUN", "REVIEW"),
    ("Generic edit label", "It was strong rain.", "It was heavy rain.", "strong", "heavy", "R:OTHER", "REVIEW"),
    ("Determiner edit", "I saw a dog.", "I saw the dog.", "a", "the", "R:DET", "REVIEW"),
    ("Multiword rewrite", "We played table tennis.", "We played basketball.", "table tennis", "basketball", "R:NOUN", "REVIEW"),
    ("Adverbial alternative", "She also studied.", "She too studied.", "also", "too", "R:ADV", "REVIEW"),
    ("Changed lexical anchor", "I bought a guitar.", "I sold a piano.", "bought", "sold", "R:VERB", "REVIEW"),
    ("Supported adjective candidate", "It was strong rain.", "It was heavy rain.", "strong", "heavy", "R:ADJ", "WORD_CHOICE"),
    ("Supported verb candidate", "She made a photo.", "She took a photo.", "made", "took", "R:VERB", "WORD_CHOICE"),
]


def load_runner():
    path = Path(__file__).with_name("multi_student_diagnostic_research.py")
    spec = importlib.util.spec_from_file_location("research_runner_test", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def main():
    checks = []
    def check(label, passed, detail=""):
        checks.append((label, bool(passed)))
        print(f"{'PASS' if passed else 'FAIL'} {label}" + (f": {detail}" if detail else ""))

    print("Teacher Compass Vocabulary — targeted implementation checks")
    print("\nEDIT ROUTING (actual full-sentence parser spans)")
    tokens = [t.text for t in v.parse_for_errant("We played table tennis.")]
    check("Raw sentence punctuation tokenization", tokens == ["We", "played", "table", "tennis", "."], str(tokens))
    for label, src, dst, orig, corr, typ, expected in ROUTES:
        try:
            actual, reason = route(src, dst, orig, corr, typ)
            check(label, actual == expected, f"expected {expected}; got {actual}")
        except AssertionError as exc:
            check(label, False, str(exc))
    actual = v.classify_edit("strong", "heavy", "R:ADJ")
    check("Contextless lexical change", actual == "REVIEW", actual)
    print("\nLIMITATION PROBE — not a strict positive/negative check")
    try:
        actual, reason = route("The big dog barked.", "The large dog barked.",
                               "big", "large", "R:ADJ")
        print(f"Valid lexical alternative big -> large: {actual}.")
    except AssertionError as exc:
        print(f"Limitation probe unavailable: {exc}")
    print("A retained model candidate can still be stylistically valid; independent teacher adjudication is required.")

    print("\nLEXICAL METRICS AND FREQUENCY (GEC disabled to isolate calculations)")
    original_generation = v.analyze_sentence_edits
    try:
        v.analyze_sentence_edits = lambda sentence: (sentence, [])
        result = v.analyze_vocabulary("Cats chase mice. Cats eat fish.")
        check("Content TTR 5/6", result["meaningful_content_words"] == 6
              and result["unique_content_words"] == 5 and result["ttr"] == 0.833,
              f'{result["unique_content_words"]}/{result["meaningful_content_words"]} = {result["ttr"]}')
        result = v.analyze_vocabulary("...")
        check("Undefined denominator is unavailable", result["ttr"] is None
              and result["mattr"] is None and result["mtld"] is None)
        for n, expected in [(24,"Limited"), (25,"Limited"), (49,"Limited"),
                            (50,"Moderate"), (99,"Moderate"), (100,"Strong")]:
            result = v.analyze_vocabulary(" ".join(["dog"]*n))
            ok = (result["lexical_tokens"] == n and result["evidence_level"] == expected
                  and (result["mattr"] is None if n < 25 else abs(result["mattr"] - 1/25) < 0.0005)
                  and (result["mtld"] is None if n < 25 else result["mtld"] is not None))
            check(f"Length boundary {n}", ok, f'{result["evidence_level"]}; MATTR={result["mattr"]}')
        result = v.analyze_vocabulary(" ".join(["dog"]*50))
        check("MTLD known 50-token one-type sequence", result["mtld"] == 2.0, str(result["mtld"]))
        result = v.analyze_vocabulary("The good dog sleeps. The good cat sleeps.")
        rep = {r["word"]:r["count"] for r in result["basic_repetition_review"]}
        check("Frequency-only repetition not counted as a need", rep.get("good")==2
              and result["basic_overuse"]==[], str(rep))
        result = v.analyze_vocabulary("We use technology. We study technology. We discuss technology.")
        topic = {r["word"]:r["count"] for r in result["topic_repetition"]}
        check("Likely topic noun remains descriptive", topic.get("technology")==3
              and result["basic_overuse"]==[], str(topic))
    finally:
        v.analyze_sentence_edits = original_generation

    print("\nRESEARCH REPORTING AND CSV ROUTING")
    runner=load_runner()
    profile={"needs":[{"dimension":"Vocabulary","area":"Contextual word choice",
                       "level":"Confirmed Need","count":3}],
             "vocabulary":{"basic_repetition_review":[{"word":"good","count":2}],
             "review_issues":[{"sentence":"Example.","original":"big","suggestion":"large","reason":"Uncertain"}]},
             "grammar":{},"syntax":{"teacher_review":[{"area":"Word Order","count":1,
                    "examples":[{"sentence":"Example.","reason":"Uncertain"}]}]},"writing":{}}
    runner.apply_vocab_candidate_policy(profile)
    check("Repeated model candidates remain preliminary in research reporting",
          profile["needs"][0]["level"]=="Preliminary Need" and profile["needs"][0]["count"]==3)
    obs=runner.get_observations(object(),"TC000",profile)
    check("Review and repetition preserved separately",
          {x["source_field"] for x in obs} == {"teacher_review","basic_repetition_review","review_issues"})

    passed=sum(x[1] for x in checks)
    print(f"\nSUMMARY: {passed}/{len(checks)} strict implementation checks")
    if passed != len(checks):
        print("Do not install; inspect failed checks.")
        for label, ok in checks:
            if not ok:
                print("FAILED:", label)
        raise SystemExit(1)
    print("All strict checks passed. These are controlled implementation checks, not evidence of diagnostic accuracy.")


if __name__ == "__main__":
    main()

"""Teacher Compass: separate, writing-only research runner for the 50 ASAP2 cases.

Place next to the unchanged multi_student_diagnostic.py in the prototype.
Use the same activated Python environment. Run --help for options.
No reading answers are fabricated; no cross-student similarity is performed.
Outputs are researcher-side evidence, NOT the blinded teacher assessment forms.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import html
import importlib
import inspect
import json
import os
import sys
import time
from datetime import datetime, timezone
from importlib.metadata import PackageNotFoundError, version
from pathlib import Path

DOMAINS = ("Grammar", "Syntax", "Vocabulary", "Writing Skills")
CASE_IDS = tuple(f"TC{i:03d}" for i in range(1, 51))
BASE = Path(__file__).resolve().parent

NEED_FIELDS = ("case_id", "dimension", "area", "level", "count",
               "confidence", "meaning", "need", "action", "examples_json")
OBS_FIELDS = ("case_id", "dimension", "source_field", "area", "group_count",
              "example_index", "sentence", "original", "correction", "reason",
              "passes_substantive_check", "details_json")
CLASS_FIELDS = ("dimension", "affected", "total", "percentage", "priority",
                "top_area", "need_instances", "case_ids")
AREA_FIELDS = ("dimension", "area", "affected", "total", "percentage", "case_ids")


def sha256(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def json_default(value):
    if isinstance(value, (set, frozenset)):
        return sorted(value, key=str)
    if isinstance(value, Path):
        return str(value)
    if hasattr(value, "item"):
        return value.item()
    raise TypeError(f"Unsupported evidence value: {type(value).__name__}")


def dumps(value, indent=None):
    return json.dumps(value, ensure_ascii=False, indent=indent, default=json_default)


def save_json(path, value):
    temp = path.with_suffix(path.suffix + ".tmp")
    temp.write_text(dumps(value, 2) + "\n", encoding="utf-8")
    temp.replace(path)


def write_csv(path, fields, rows):
    with path.open("w", newline="", encoding="utf-8-sig") as f:
        writer = csv.DictWriter(f, fieldnames=fields, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(rows)


def esc(value):
    return html.escape(str(value if value is not None else ""))


def html_table(headers, rows):
    return ("<table><thead><tr>" + "".join(f"<th>{esc(h)}</th>" for h in headers)
            + "</tr></thead><tbody>" + "".join(
                "<tr>" + "".join(f"<td>{esc(v)}</td>" for v in row) + "</tr>"
                for row in rows) + "</tbody></table>")


def page(title, body):
    return f"""<!doctype html><html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{esc(title)}</title><style>
body{{font:16px/1.55 Arial,sans-serif;color:#213246;background:#f4f7fb;margin:0}}
main{{max-width:1050px;margin:auto;padding:30px}}
h1,h2{{color:#174c79}} section,details{{background:white;padding:20px;margin:16px 0;border-radius:8px;border:1px solid #d9e4ef}}
table{{border-collapse:collapse;width:100%;margin:12px 0}}th,td{{padding:9px;border-bottom:1px solid #d9e4ef;text-align:left;vertical-align:top}}
th{{background:#dfeaf5}}pre{{white-space:pre-wrap;overflow-wrap:anywhere;font:14px/1.5 monospace}}
.note{{background:#fff5dc;padding:14px;border-left:4px solid #cf982c}}
a{{color:#174c79}}li{{margin:7px 0}}
</style></head><body><main><h1>{esc(title)}</h1>{body}</main></body></html>"""


def get_observations(engine, case_id, profile):
    """Export known evidence fields without inventing new diagnostic rules.

    Raw analyzer observations and final report needs are deliberately separate.
    The complete analyzer outputs (including extra fields/review routes)
    are always preserved in the case JSON, even if not flattened here.
    """
    rows = []

    def add(domain, field, area, item, count="", idx="", substantive=""):
        d = item if isinstance(item, dict) else {"value": item}
        rows.append({
            "case_id": case_id, "dimension": domain, "source_field": field,
            "area": area, "group_count": count, "example_index": idx,
            "sentence": d.get("sentence", ""),
            "original": d.get("original", d.get("word", "")),
            "correction": d.get("correction", d.get("suggestion", "")),
            "reason": d.get("reason", d.get("value", "")),
            "passes_substantive_check": substantive,
            "details_json": dumps(d),
        })

    for d, key, fields in [
        ("Grammar", "grammar", ("main_weaknesses", "other_issues", "isolated_issues", "teacher_review")),
        ("Syntax", "syntax", ("main_weaknesses", "isolated_issues", "teacher_review")),
    ]:
        for field in fields:
            groups = profile[key].get(field, [])
            if not isinstance(groups, (list, tuple)):
                continue
            for group in groups:
                if not isinstance(group, dict):
                    add(d, field, "", group)
                    continue
                area = group.get("area", group.get("category", ""))
                examples = group.get("examples", [])
                if isinstance(examples, (list, tuple)) and examples:
                    for i, ex in enumerate(examples, 1):
                        substantive = ""
                        if d == "Grammar" and isinstance(ex, dict) and (
                            "original" in ex and ("correction" in ex or "suggestion" in ex)
                        ):
                            substantive = engine.substantive_change(
                                ex["original"], ex.get("correction", ex.get("suggestion", "")))
                        add(d, field, area, ex, group.get("count", ""), i, substantive)
                else:
                    add(d, field, area, group, group.get("count", ""))

    vocabulary = profile["vocabulary"]
    for field, area in [
        ("basic_overuse", "Vocabulary variety"),
        ("basic_repetition_review", "Repeated basic/general words (review)"),
        ("topic_repetition", "Likely topic repetition (descriptive)"),
        ("other_repetition", "Other repetition (descriptive)"),
        ("word_choice_issues", "Contextual word choice"),
        ("review_issues", "Contextual word choice (review)"),
        ("spelling_issues", "Spelling route (not vocabulary)"),
        ("grammar_form_issues", "Grammar form route (not vocabulary)"),
    ]:
        for i, item in enumerate(vocabulary.get(field, []), 1):
            substantive = ""
            if field == "word_choice_issues" and isinstance(item, dict):
                substantive = engine.substantive_change(item.get("original", ""), item.get("suggestion", ""))
            add("Vocabulary", field, area, item,
                item.get("count", "") if isinstance(item, dict) else "", i, substantive)
    for key, area in [("organization", "Paragraph organization"),
                      ("cohesion", "Cohesion / transitions")]:
        section = profile["writing"].get(key, {})
        for i, item in enumerate(section.get("evidence", section.get("issues", [])), 1):
            add("Writing Skills", key + ".issues", area, item, "", i)
    for field in ("transition_review", "excluded_transitions"):
        for i, item in enumerate(profile["writing"].get("cohesion", {}).get(field, []), 1):
            add("Writing Skills", "cohesion." + field, "Cohesion / transitions", item, "", i)
    return rows


def render_student(case_id, profile, engine):
    body = ('<p class="note"><strong>Research-only report.</strong> Reading comprehension '
            'was not assessed. Similarity screening was not run. Findings reflect the '
            'prototype rules and are not independently established weaknesses.</p>')
    for domain in DOMAINS:
        needs = [n for n in profile["needs"] if n["dimension"] == domain]
        body += f"<section><h2>{esc(domain)}</h2>"
        if not needs:
            body += "<p>No need was reported by the existing integration rules; this does not establish proficiency.</p>"
        else:
            for n in needs:
                body += (f"<h3>{esc(n['area'])} — {esc(n['level'])}</h3>"
                         f"<p>Count: {esc(n['count'])}. {esc(n.get('confidence',''))}</p>"
                         f"<p>{esc(n.get('action',''))}</p>"
                         + engine.render_evidence(n))
        body += "</section>"
    reviews = profile.get("syntax", {}).get("teacher_review", [])
    if reviews:
        body += ("<section><h2>Syntax — Teacher Review (not counted)</h2>"
                 "<p>These observations require professional judgment and do not contribute to "
                 "instructional-need counts or class priorities.</p>")
        for group in reviews:
            body += f"<h3>{esc(group['area'])}</h3><ul>"
            for example in group.get("examples", []):
                body += (f"<li><strong>{esc(example.get('sentence', ''))}</strong> — "
                         f"{esc(example.get('reason', ''))}</li>")
            body += "</ul>"
        body += "</section>"
    v = profile.get("vocabulary", {})
    body += "<section><h2>Vocabulary — descriptive measurements</h2>"
    body += "<p>These calculations describe the submitted sample, not overall proficiency.</p>"
    body += html_table(("Measure", "Value"), [
        ("Content-word TTR", v.get("ttr") if v.get("ttr") is not None else "Not available"),
        ("MATTR (25-token window)", v.get("mattr") if v.get("mattr") is not None else "Not available"),
        ("MTLD (0.72 computational threshold)", v.get("mtld") if v.get("mtld") is not None else "Not available"),
        ("Lexical-token count", v.get("lexical_tokens", "")),
        ("Sample-length evidence", v.get("evidence_level", "")),
    ])
    repetition = v.get("basic_repetition_review", [])
    if repetition:
        body += ("<h3>Repeated basic/general words — Teacher Review (not counted)</h3>"
                 "<p>Frequency alone does not establish inappropriate repetition.</p>")
        body += html_table(("Word lemma", "Occurrences"),
                           [(r.get("word", ""), r.get("count", "")) for r in repetition])
    review = v.get("review_issues", [])
    if review:
        body += ("<h3>Ambiguous contextual changes — Teacher Review (not counted)</h3>"
                 "<p>These edits do not contribute to vocabulary instructional-need counts.</p><ul>")
        for e in review:
            body += (f"<li><strong>{esc(e.get('sentence', ''))}</strong> — "
                     f"{esc(e.get('original', ''))} → {esc(e.get('suggestion', ''))}; "
                     f"{esc(e.get('reason', 'Ambiguous proposed edit'))}</li>")
        body += "</ul>"
    body += "</section>"
    writing = profile.get("writing", {})
    org = writing.get("organization", {})
    coh = writing.get("cohesion", {})
    body += ("<section><h2>Writing Skills — observable evidence</h2>"
             "<p>These thresholds are screening heuristics, not standards of writing quality. "
             "They do not assess the originality, argument development or relevance of ideas.</p>")
    body += html_table(("Measure", "Value"), [
        ("Detected paragraphs", org.get("paragraph_count")),
        ("Sentences containing alphabetic words", org.get("total_sentences")),
        ("Raw listed-expression matches", coh.get("raw_transition_count")),
        ("Retained connector matches", coh.get("transition_count")),
        ("Uncertain matches (not counted)", len(coh.get("transition_review", []))),
        ("Excluded non-connector uses", len(coh.get("excluded_transitions", []))),
        ("Cohesion sample-length evidence", coh.get("evidence_level")),
    ])
    body += html_table(("Paragraph", "Sentences"),
        [(i, d.get("sentence_count")) for i, d in enumerate(org.get("paragraph_details", []), 1)])
    if coh.get("found_transitions"):
        body += html_table(("Expression", "Category", "Count"), coh["found_transitions"])
    for section in (org, coh):
        for evidence in section.get("evidence", []):
            body += "<p><strong>" + esc(evidence.get("reason", "")) + "</strong></p>"
            body += "<ul>" + "".join("<li>" + esc(ex) + "</li>"
                                      for ex in evidence.get("examples", [])) + "</ul>"
    if coh.get("transition_review"):
        body += "<h3>Uncertain connector uses — Teacher Review (not counted)</h3><ul>"
        for item in coh["transition_review"]:
            body += "<li>" + esc(item.get("sentence", "")) + " — " + esc(item.get("expression", "")) + ": " + esc(item.get("reason", "")) + "</li>"
        body += "</ul>"
    body += "</section>"
    body += ("<details><summary>Original writing sample</summary><pre>"
             + esc(profile["essay"]) + "</pre></details>")
    body += ('<p>Full analyzer evidence is saved in the corresponding case JSON, '
             'including observations not promoted to instructional needs.</p>')
    return page(f"Individual research diagnostic report — {case_id}", body)


def apply_vocab_candidate_policy(profile):
    """Use cautious word-choice status only in the research reporting path."""
    for need in profile["needs"]:
        if need.get("dimension") == "Vocabulary" and need.get("area") == "Contextual word choice":
            need["level"] = "Preliminary Need"
            need["confidence"] = (
                "Context-supported model candidates; frequency is preserved, "
                "but contextual appropriateness requires expert judgment."
            )
    for finding in profile.get("no_clear_weakness", []):
        if finding.get("dimension") == "Vocabulary":
            finding["text"] = (
                "No retained contextual word-choice candidate was found under "
                "the current rules. See the descriptive measures and Teacher Review "
                "observations; this does not establish proficiency."
            )
    weight = {"Confirmed Need": 3, "Needs Attention": 2, "Preliminary Need": 1}
    profile["needs"].sort(key=lambda n: (weight.get(n["level"], 0), n.get("count", 0)),
                          reverse=True)


def apply_writing_candidate_policy(profile):
    """Threshold-based writing findings are sample-level screening candidates."""
    for need in profile["needs"]:
        if need.get("dimension") == "Writing Skills":
            need["level"] = "Preliminary Need"
            need["confidence"] = (
                "Prototype screening threshold triggered; pedagogical relevance "
                "requires independent professional judgment."
            )
            if need.get("area") == "Paragraph organization":
                need["action"] = "Review whether the ideas would benefit from clearer paragraph breaks."
            elif need.get("area") == "Cohesion / transitions":
                need["action"] = "Review whether explicit connectors would improve the logical flow of ideas."
    for finding in profile.get("no_clear_weakness", []):
        if finding.get("dimension") == "Writing Skills" and finding.get("area") == "Cohesion / transitions":
            if profile.get("cohesion", {}).get("evidence_level") == "Limited":
                finding["text"] = "Limited sample: no general conclusion about cohesion."
            elif profile.get("cohesion", {}).get("transition_review"):
                finding["text"] = "No conservative connector threshold was triggered; uncertain matches require review."
    weight = {"Confirmed Need": 3, "Needs Attention": 2, "Preliminary Need": 1}
    profile["needs"].sort(key=lambda n: (weight.get(n["level"], 0), n.get("count", 0)), reverse=True)


def build_outputs(engine, profiles, out_dir):
    needs = []
    observations = []
    metrics = []
    for profile in profiles:
        cid = profile["student_id"]
        for n in profile["needs"]:
            if n["dimension"] in DOMAINS:
                needs.append({"case_id": cid, **n, "examples_json": dumps(n.get("examples", []))})
        observations.extend(get_observations(engine, cid, profile))
        v = profile["vocabulary"]
        org = profile["organization"]
        coh = profile["cohesion"]
        metrics.append({"case_id": cid, "ttr": v.get("ttr"), "mattr": v.get("mattr"),
                        "mtld": v.get("mtld"), "lexical_tokens": v.get("lexical_tokens"),
                        "content_tokens": v.get("meaningful_content_words"),
                        "unique_content_lemmas": v.get("unique_content_words"),
                        "vocabulary_evidence_level": v.get("evidence_level"),
                        "paragraph_count": org.get("paragraph_count"),
                        "total_sentences": org.get("total_sentences"),
                        "cohesion_evidence_level": coh.get("evidence_level"),
                        "raw_transition_count": coh.get("raw_transition_count"),
                        "transition_count": coh.get("transition_count"),
                        "unique_transition_count": coh.get("unique_transition_count"),
                        "transition_category_variety": coh.get("category_variety"),
                        "transition_review_count": len(coh.get("transition_review", [])),
                        "excluded_transition_count": len(coh.get("excluded_transitions", []))})
    write_csv(out_dir / "student_needs.csv", NEED_FIELDS, needs)
    write_csv(out_dir / "diagnostic_observations.csv", OBS_FIELDS, observations)
    write_csv(out_dir / "diagnostic_metrics.csv",
              ("case_id", "ttr", "mattr", "mtld", "lexical_tokens", "content_tokens",
               "unique_content_lemmas", "vocabulary_evidence_level",
               "paragraph_count", "total_sentences", "cohesion_evidence_level",
               "raw_transition_count", "transition_count", "unique_transition_count",
               "transition_category_variety", "transition_review_count",
               "excluded_transition_count"), metrics)

    affected, areas = engine._class_dimension_student_sets(profiles)
    summary = [engine._class_dimension_summary(profiles, d, affected[d], areas[d]) for d in DOMAINS]
    summary.sort(key=lambda s: (s["percentage"], s["need_instances"], s["affected"]), reverse=True)
    dimensions = []
    subskills = []
    for s in summary:
        d = s["dimension"]
        dimensions.append({**s, "case_ids": ";".join(sorted(affected[d]))})
        for area, member_ids in s["areas"]:
            subskills.append({
                "dimension": d, "area": area, "affected": len(member_ids), "total": len(profiles),
                "percentage": engine.percentage(len(member_ids), len(profiles)),
                "case_ids": ";".join(sorted(member_ids)),
            })
    write_csv(out_dir / "class_summary.csv", CLASS_FIELDS, dimensions)
    write_csv(out_dir / "class_subskills.csv", AREA_FIELDS, subskills)
    body = (f'<p class="note"><strong>Research sample: {len(profiles)} essays.</strong> '
            'Four writing-based modules only. Reading comprehension: not assessed. '
            'Similarity screening: not run. These are algorithmic priorities in the sampled essays, '
            'not validated class-wide needs or a representative class census. Vocabulary '
            'word-choice flags are preliminary model candidates; frequency-only repetition is not '
            'used to determine class priorities. Writing Skills flags are also preliminary '
            'sample-level screening candidates, not established weaknesses.</p>')
    body += "<section><h2>Instructional priorities under existing rules</h2>" + html_table(
        ("Dimension", "Cases flagged", "Prevalence (%)", "Priority", "Most frequent area"),
        [(s["dimension"], f"{s['affected']}/{s['total']}", s["percentage"], s["priority"],
          s["top_area"]) for s in dimensions]) + "</section>"
    body += "<section><h2>Subskills and affected cases</h2>" + html_table(
        ("Dimension", "Area", "Cases", "Prevalence (%)", "Case IDs"),
        [(s["dimension"], s["area"], f"{s['affected']}/{s['total']}", s["percentage"],
          s["case_ids"]) for s in subskills]) + "</section>"
    body += "<section><h2>Individual case reports</h2><ul>" + "".join(
        f'<li><a href="individual_reports/{p["student_id"]}.html">{p["student_id"]}</a></li>'
        for p in profiles) + "</ul></section>"
    (out_dir / "class_research_report.html").write_text(page("Teacher Compass — research summary", body),
                                                        encoding="utf-8")


def package_versions():
    result = {}
    for package in ("python-docx", "spacy", "en-core-web-sm", "errant", "torch",
                    "transformers", "lexicalrichness", "gector"):
        try:
            result[package] = version(package)
        except PackageNotFoundError:
            result[package] = None
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--essay-dir", required=True, type=Path,
                        help="Folder containing TC001.docx through TC050.docx")
    parser.add_argument("--output-dir", type=Path, default=Path("reports_research_asap2"),
                        help="New/empty folder for this research run")
    parser.add_argument("--limit", type=int, choices=range(1, 51), metavar="1..50", default=50,
                        help="Use 1 for a smoke test; omit for the full 50-essay run")
    args = parser.parse_args()
    essay_dir = args.essay_dir.resolve()
    output_dir = args.output_dir.resolve()
    if not essay_dir.is_dir():
        parser.error(f"Essay folder not found: {essay_dir}")
    found = {p.stem: p for p in essay_dir.glob("*.docx") if not p.name.startswith("~$")}
    if set(found) != set(CASE_IDS):
        parser.error(f"Expected exactly TC001–TC050.docx. Missing: {sorted(set(CASE_IDS)-set(found))}; "
                     f"unexpected: {sorted(set(found)-set(CASE_IDS))}")
    if output_dir == essay_dir or output_dir == BASE or output_dir == (BASE / "reports_final_validation"):
        parser.error("Choose a separate research output folder.")
    if output_dir.exists() and (not output_dir.is_dir() or any(output_dir.iterdir())):
        parser.error("Output folder already exists and is not empty. Choose a new folder to preserve evidence.")
    if not (BASE / "multi_student_diagnostic.py").is_file():
        parser.error("Place this script beside the original multi_student_diagnostic.py.")

    # Existing engine may use relative paths to model/resources. Match its normal launch context.
    os.chdir(BASE)
    print("Loading existing Teacher Compass engine...", flush=True)
    engine = importlib.import_module("multi_student_diagnostic")
    analyzers = {"Grammar": engine.analyze_grammar, "Syntax": engine.analyze_syntax,
                 "Vocabulary": engine.analyze_vocabulary, "Writing Skills": engine.analyze_writing}
    output_dir.mkdir(parents=True, exist_ok=True)
    (output_dir / "case_evidence").mkdir()
    (output_dir / "individual_reports").mkdir()
    chosen = CASE_IDS[:args.limit]
    manifest = {
        "status": "in_progress", "started_utc": datetime.now(timezone.utc).isoformat(),
        "scope": list(DOMAINS), "reading_comprehension": "not assessed",
        "similarity_screening": "not run", "planned_cases": list(chosen), "completed_cases": [],
        "python": sys.version, "package_versions": package_versions(),
        "engine_sha256": sha256(BASE / "multi_student_diagnostic.py"),
        "runner_sha256": sha256(Path(__file__).resolve()),
        "input_docx_sha256": {cid: sha256(found[cid]) for cid in chosen},
        "analyzer_sha256": {},
    }
    for label, func in analyzers.items():
        path = Path(inspect.getfile(func)).resolve()
        if path.is_file():
            manifest["analyzer_sha256"][label] = sha256(path)
    manifest_path = output_dir / "run_manifest.json"
    save_json(manifest_path, manifest)
    profiles = []
    start = time.perf_counter()
    current = None
    try:
        for i, cid in enumerate(chosen, 1):
            current = cid
            print(f"[{i}/{len(chosen)}] {cid}", flush=True)
            essay = engine.read_docx_essay(str(found[cid]))
            if not essay.strip():
                raise ValueError(f"Empty writing sample: {cid}")
            outputs = {}
            for label, analyzer in analyzers.items():
                print(f"  {label}...", flush=True)
                outputs[label] = analyzer(essay)
            # Empty category profile means no reading classification; no score or fake answers.
            profile = engine.build_student_profile(
                cid, essay, outputs["Grammar"], outputs["Syntax"], outputs["Vocabulary"],
                outputs["Writing Skills"], {"category_profile": {}, "assessment_status": "Not assessed"})
            apply_vocab_candidate_policy(profile)
            apply_writing_candidate_policy(profile)
            if any(n.get("dimension") == "Reading Comprehension" for n in profile["needs"]):
                raise RuntimeError("Unexpected reading classification; stopping research run.")
            save_json(output_dir / "case_evidence" / f"{cid}.json", profile)
            (output_dir / "individual_reports" / f"{cid}.html").write_text(
                render_student(cid, profile, engine), encoding="utf-8")
            profiles.append(profile)
            manifest["completed_cases"].append(cid)
            save_json(manifest_path, manifest)
        current = "summary generation"
        build_outputs(engine, profiles, output_dir)
        manifest["status"] = "complete"
    except BaseException as exc:
        manifest["status"] = "failed"
        manifest["failed_at"] = current
        manifest["error"] = f"{type(exc).__name__}: {exc}"
        raise
    finally:
        manifest["elapsed_seconds"] = round(time.perf_counter() - start, 3)
        manifest["finished_utc"] = datetime.now(timezone.utc).isoformat()
        save_json(manifest_path, manifest)

    print(f"Completed: {len(profiles)}/{len(chosen)} essays")
    print(f"Output: {output_dir}")
    print("Main report: class_research_report.html")
    print("Research comparison files: student_needs.csv, diagnostic_observations.csv, case_evidence/")
    print("Keep these AI outputs separate from the blinded teacher evaluation.")


if __name__ == "__main__":
    main()

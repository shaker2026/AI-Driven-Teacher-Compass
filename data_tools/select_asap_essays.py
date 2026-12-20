"""Reproduce the proposed 50-essay stratified sample from ASAP 2.0 training CSV.
Python 3.10+; standard library only. Run: python select_asap_essays.py INPUT.csv OUTPUT_DIRECTORY
"""
import argparse
import csv
import hashlib
import random
import re
from pathlib import Path
from collections import Counter

GRADE = 6
PROMPT = '"A Cowboy Who Rode the Waves"'
SEED = 20261217
N_PER_SCORE = 10
SCORES = (1, 2, 3, 4, 5)

def sha256(b):
    return hashlib.sha256(b).hexdigest()

def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("input_csv", type=Path)
    ap.add_argument("output_dir", type=Path)
    args = ap.parse_args()
    source, out = args.input_csv, args.output_dir
    if out.exists() and any(out.iterdir()):
        raise FileExistsError(f"Output directory is not empty: {out}")
    out.mkdir(parents=True, exist_ok=True)
    records = []
    source_total = 0
    with source.open(encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f)
        required = {"essay_id", "score", "full_text", "set", "assignment", "prompt_name", "grade_level", "essay_word_count", "task"}
        if not required.issubset(reader.fieldnames or []):
            raise ValueError(f"Missing columns: {required - set(reader.fieldnames or [])}")
        for idx, r in enumerate(reader, 1):
            source_total += 1
            if r["set"] == "train" and r["grade_level"].strip() == str(GRADE) and r["prompt_name"] == PROMPT and r["task"] == "Text dependent":
                if not r["full_text"].strip() or not r["essay_id"] or not r["assignment"]:
                    raise ValueError(f"Missing required data in target cohort, record {idx}")
                records.append((idx, r))
    if len({r["essay_id"] for _, r in records}) != len(records):
        raise ValueError("Duplicate source essay IDs in target cohort; investigate before sampling.")
    if len({r["full_text"] for _, r in records}) != len(records):
        raise ValueError("Duplicate exact essay texts in target cohort; investigate before sampling.")
    assignments = {r["assignment"] for _,r in records}
    if len(assignments) != 1:
        raise ValueError("Cohort does not share one exact assignment.")
    counts = Counter(int(r["score"]) for _,r in records)
    if set(counts) != set(SCORES):
        raise ValueError(f"Unexpected score distribution: {counts}")
    rng = random.Random(SEED)
    chosen = []
    for s in SCORES:
        pool = sorted((pair for pair in records if int(pair[1]["score"]) == s), key=lambda x: x[1]["essay_id"])
        if len(pool) < N_PER_SCORE:
            raise ValueError(f"Score {s} has insufficient eligible essays")
        chosen.extend(rng.sample(pool,N_PER_SCORE))
    rng.shuffle(chosen) # blinded ID order independent of score level
    essays_dir = out / "blinded_essays"
    essays_dir.mkdir()
    manifest = []
    teacher_rows = []
    for j, (idx,r) in enumerate(chosen,1):
        case = f"TC{j:03d}"
        raw = r["full_text"]
        raw_bytes = raw.encode("utf-8")
        (essays_dir / f"{case}.txt").write_bytes(raw_bytes)
        teacher_rows.append({"case_id":case,"full_text":raw})
        manifest.append({
            "case_id":case, "source_essay_id":r["essay_id"], "source_record_number":idx,
            "grade_level":r["grade_level"], "prompt_name":r["prompt_name"],
            "source_holistic_score":r["score"], "dataset_word_count":r["essay_word_count"],
            "whitespace_word_count":len(raw.split()), "source_set":r["set"], "task":r["task"],
            "paragraph_blocks":len([p for p in re.split(r"(?:\r?\n[ \t]*){2,}",raw) if p.strip()]),
            "essay_sha256":sha256(raw_bytes)
        })
    with (out/"research_manifest_PRIVATE.csv").open("w",encoding="utf-8",newline="") as f:
        w=csv.DictWriter(f,fieldnames=list(manifest[0]));w.writeheader();w.writerows(manifest)
    with (out/"blinded_essays.csv").open("w",encoding="utf-8",newline="") as f:
        w=csv.DictWriter(f,fieldnames=["case_id","full_text"]);w.writeheader();w.writerows(teacher_rows)
    (out/"writing_assignment.txt").write_text(next(iter(assignments))+"\n",encoding="utf-8")
    with (out/"sampling_audit.csv").open("w",encoding="utf-8",newline="") as f:
        w=csv.writer(f);w.writerow(["holistic_score","eligible_population_n","selected_n"])
        for s in SCORES:
            w.writerow([s,counts[s],N_PER_SCORE])
    words=[r["whitespace_word_count"] for r in manifest];par=[r["paragraph_blocks"] for r in manifest]
    summary=f"""# ASAP 2.0 — Proposed Teacher Compass research sample

## Dataset and selection
- Dataset: Scott A. Crossley et al. (2025), *A large-scale corpus for assessing source-based writing quality: ASAP 2.0*, Assessing Writing 65, 100954, https://doi.org/10.1016/j.asw.2025.100954.
- Repository: https://github.com/scrosseye/ASAP_2.0 (CC BY 4.0; original essays and associated metadata, unchanged in the raw text exports). Attribution retained in this package. No claim that source writers participated in this new study.
- Source file: {source.name}; SHA-256 {sha256(source.read_bytes())}.
- Total source records: {source_total:,}.
- Eligible cohort: {len(records):,} unique essays; Grade {GRADE}; one exact prompt, {PROMPT}; task Text dependent; training partition.
- Sample: {len(manifest)} essays. Simple random sampling without replacement within each of the five observed holistic-score strata; {N_PER_SCORE} each. The top score stratum contains exactly {counts[5]} eligible essays, all selected. No score 6 is present in this grade/prompt cohort.
- Deterministic random seed: {SEED}. Sort by original essay ID before sampling; randomize final case ID order using the same RNG. See the included sampler. All eligible essays were included in the sampling frame without selecting based on prototype detections.
- Word counts: {min(words)}–{max(words)} (whitespace separated); mean {sum(words)/len(words):.1f}. {sum(x>1 for x in par)} essays have more than one newline-delimited paragraph block. Paragraph breaks and original linguistic errors are retained, with no model-generated rewriting.
- Score-balanced means deliberately oversampled high-score or low-score essays relative to the original pool; this is not representative of the natural grade-level distribution. Use class aggregation as a simulated class, not a claim about a real classroom or population prevalence.
- Source scores are holistic writing quality, NOT ground-truth labels for the Teacher Compass diagnostic categories. No inference that all source text is original to each writer; source material was supplied in the original assessment.

## File usage
1. `blinded_essays/`: 50 exact UTF-8 text files with anonymous case identifiers TC001–TC050, for machine input and independent annotation preparation; no source score or source ID in filenames.
2. `blinded_essays.csv`: equivalent machine-readable case ID and complete essay text; preserve embedded line breaks with CSV reader.
3. `research_manifest_PRIVATE.csv`: mapping to dataset IDs, original scores, source grade/prompt, lengths and hashes. Keep research-only; do not share with teachers before independent annotation. Original score is a sampling variable, not diagnostic reference.
4. `writing_assignment.txt`: exact source assignment. All essays share this prompt; the source article itself was not included in the uploaded CSV and can be retrieved from the official ASAP repository's source-text archive if needed for task context. 
5. `sampling_audit.csv`: counts by score for the eligible cohort and selected sample.
6. `select_asap_essays.py`: reproducible selection source. Run using the original downloaded training CSV.
7. `prepare_word_inputs.py`: optional conversion for the existing Word-batch prototype. Converts each raw text to a DOCX body (no title, score, or metadata in the visible text). Original blank-line blocks are mapped to Word paragraphs; the raw text files remain authoritative for exact whitespace. Run only on an appropriate local research environment.

## Research safeguards and scope
- This is a proposed sample for study preparation, not a completed empirical study or approval record. Confirm EMU's IRB determination for secondary data and teacher participation; do not recruit teachers or collect their assessments before required clearance.
- Only essential research metadata is included. No demographic fields, model findings or source scores are provided in blinded copies. Review the actual text for any unexpected identifying material before sharing outside the research team, according to the approved protocol. Existing corpus provenance and de-identification procedures should be documented from the source paper; no claim that every text was independently privacy-verified.
- Teacher annotation: independent reference judgments within the prototype's 19 essay-based diagnostic areas (and appropriate descriptive/quantitative metrics; not arbitrary internal thresholds). Include uncertainty and outside-scope option; do not reveal prototype outputs or holistic rubric ratings during independent annotation.
- Reading comprehension is excluded from this empirical essay study. The data are source-based writing, not responses to Teacher Compass's separate reading test. Do not fabricate reading answers. Adapt the machine entry path for writing-only evaluation and explicitly represent reading as unassessed rather than as weakness or mastery.
- Prototype results, teacher evaluations, agreement metrics, and any IRB approval have not been generated or established.
"""
    (out/"README.md").write_text(summary,encoding="utf-8")
    # exact round-trip verification with source, manifests, and text exports
    assert len(teacher_rows)==len(set(r["case_id"] for r in teacher_rows))==50
    assert len(set(r["source_essay_id"] for r in manifest))==50
    assert Counter(int(r["source_holistic_score"]) for r in manifest)==Counter({s:10 for s in SCORES})
    for m, t in zip(manifest,teacher_rows):
        assert sha256((essays_dir/f'{m["case_id"]}.txt').read_bytes())==m["essay_sha256"]==sha256(t["full_text"].encode("utf-8"))
    with (out/"blinded_essays.csv").open(encoding="utf-8",newline="") as f:
        assert list(csv.DictReader(f))==teacher_rows
    print(f"Selected {len(manifest)} essays from {len(records)} eligible records; score counts {dict(Counter(int(r['source_holistic_score']) for r in manifest))}.")
    print(f"Words: min {min(words)}, max {max(words)}, mean {sum(words)/len(words):.1f}; multi-paragraph {sum(x>1 for x in par)}.")
    print("Verified source ID uniqueness and exact text round-trip.")

if __name__ == "__main__":
    main()

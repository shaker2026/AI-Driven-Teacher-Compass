"""Protocol 1.1: four-rater category-decision agreement; never re-freeze."""
import argparse
from collections import Counter
from pathlib import Path
import compare_teacher_compass_v1_reference as b

TEACHERS=tuple(f"T{i:02d}" for i in range(1,5))
def fleiss4(rows):
    n=len(rows)
    if not n:return {"complete_units":0,"observed_pair_agreement":None,"fleiss_kappa_3class":None}
    votes=[[r["teacher_yes"],r["teacher_no"],r["teacher_uncertain"]] for r in rows]
    assert all(sum(x)==4 for x in votes)
    observed=sum(sum(v*(v-1) for v in x)/12 for x in votes)/n
    expected=sum((sum(x[j] for x in votes)/(4*n))**2 for j in range(3))
    return {"complete_units":n,"observed_pair_agreement":observed,"fleiss_kappa_3class":b.ratio(observed-expected,1-expected)}
def make_rows(pred,ratings,screen=False):
    rows=[]
    for p in pred:
        i,c=p["case_id"],p["code"]
        raw={t:ratings[t,i,c]["decision"] for t in TEACHERS}
        votes={t:b.U if screen and ratings[t,i,c]["audit_flags"] else raw[t] for t in TEACHERS}
        ct=Counter(votes.values())
        ref=b.Y if ct[b.Y]>=3 else b.N if ct[b.N]>=3 else b.U
        rows.append({**p,"score_stratum":int(p["score_stratum"]),
                     "teacher_yes":ct[b.Y],"teacher_no":ct[b.N],"teacher_uncertain":ct[b.U],"teacher_missing":0,
                     "reference":ref,**votes})
    return rows
def rounded(obj):return {k:b.roundnum(v) if isinstance(v,float) else v for k,v in obj.items()}
def scopes(rows):
    return [("Overall",rows)]+[(d,[r for r in rows if r["dimension"]==d]) for d in b.DOMAINS.values()]+[(c,[r for r in rows if r["code"]==c]) for c in b.CRITERIA]
def summary(rows,ci=False):
    result=[]
    for d,subset in scopes(rows):
        s={"scope":d,**b.score(subset),**fleiss4(subset)}
        if ci and d=="Overall":s.update(b.bootstrap(subset))
        result.append(rounded(s))
    return result
def run(args):
    frozen=args.frozen_dir; folder=Path(__file__).resolve().parent
    meta=b.load_json(frozen/"freeze_manifest.json")
    ingestion=b.load_json(folder/"teacher_ingestion_manifest.json")
    b.require(meta["protocol"]=="1.0","Unexpected freeze protocol")
    b.require(b.digest(frozen/"prototype_predictions.csv")==meta["prediction_sha256"],"Frozen predictions changed")
    b.require(b.digest(folder/"compare_teacher_compass_v1_reference.py")==meta["analysis_script_sha256"],
              "Original comparison script differs from frozen manifest; stop and verify version. Do not re-freeze.")
    b.require(meta["essay_paragraph_sha256"]==ingestion["essay_paragraph_sha256"],"Frozen essay hashes differ from selected sample")
    b.require(b.digest(folder/"teacher_ratings_PRIVATE.csv")==ingestion["ratings_sha256"],"Teacher ratings changed after normalization")
    b.require(b.digest(folder/"evidence_audit_PRIVATE.csv")==ingestion["evidence_audit_sha256"],"Evidence audit changed")
    pred=b.read_csv(frozen/"prototype_predictions.csv")
    b.require(len(pred)==850 and {(r["case_id"],r["code"]) for r in pred}==b.KEYS,"Invalid frozen grid")
    b.require(all(r["model_status"] in (b.P,b.A,b.Z) and r["dimension"]==b.DOMAINS[r["code"][0]] for r in pred),"Invalid model status/domain")
    ratings={}
    for r in b.read_csv(folder/"teacher_ratings_PRIVATE.csv"):
        k=(r["reviewer"],r["case_id"],r["code"])
        b.require(k not in ratings and r["decision"] in (b.Y,b.N,b.U),"Duplicate/invalid teacher label")
        ratings[k]=r
    b.require(set(ratings)=={(t,i,c) for t in TEACHERS for i,c in b.KEYS},"Incomplete/duplicate four-rater grid")
    b.new_dir(args.out)
    rows=make_rows(pred,ratings)
    b.write_csv(args.out/"case_category_comparison_PRIVATE.csv",rows)
    b.write_csv(args.out/"diagnostic_agreement_summary.csv",summary(rows,ci=True))
    secondary=[]
    for d,subset in scopes(rows):
        if d not in ("Overall",*b.DOMAINS.values()):continue
        s=rounded(b.score([r for r in subset if r["model_status"]!=b.A]))
        secondary.append({"scope":d,**s,"all_category_units":len(subset)})
    b.write_csv(args.out/"decided_only_sensitivity.csv",secondary)
    # Conservative bound: downgrade audit-flagged teacher labels to uncertain in
    # a separate analysis only. This does not change any original rating.
    sensitivity=make_rows(pred,ratings,screen=True)
    b.write_csv(args.out/"evidence_screened_sensitivity.csv",summary(sensitivity))
    individual=[]
    for t in TEACHERS:
        for d,subset in scopes(rows):
            if d not in ("Overall",*b.DOMAINS.values()):continue
            individual.append({"reviewer":t,"scope":d,**rounded(b.score([{**r,"reference":r[t]} for r in subset]))})
    b.write_csv(args.out/"individual_reviewer_agreement_PRIVATE.csv",individual)
    class_summary=[]
    for c in b.CRITERIA:
        subset=[r for r in rows if r["code"]==c]
        y=sum(r["reference"]==b.Y for r in subset);n=sum(r["reference"]==b.N for r in subset);u=len(subset)-y-n
        m=sum(r["model_status"]==b.P for r in subset);a=sum(r["model_status"]==b.A for r in subset)
        class_summary.append({"code":c,"criterion":b.CRITERIA[c],"essay_count":len(subset),"teacher_majority_issue":y,
                              "teacher_majority_no_issue":n,"teacher_inconclusive":u,"model_flagged":m,"model_review":a,
                              "teacher_minimum_prevalence_pct":100*y/50,"teacher_maximum_prevalence_pct":100*(y+u)/50,
                              "model_flag_prevalence_pct":100*m/50})
    b.write_csv(args.out/"category_class_prevalence.csv",class_summary)
    b.save_json(args.out/"comparison_manifest.json",{
       "protocol":"1.1-four-rater","frozen_manifest_sha256":b.digest(frozen/"freeze_manifest.json"),
       "teacher_ingestion_manifest_sha256":b.digest(folder/"teacher_ingestion_manifest.json"),
       "analysis_script_sha256":b.digest(Path(__file__)),"source_teacher_rating_sha256":ingestion["ratings_sha256"],
       "units":850,"reviewers":4,"total_ratings":3400,"majority":3,"inconclusive_units":sum(r["reference"]==b.U for r in rows),
       "uncertain_votes":sum(r["teacher_uncertain"] for r in rows),"bootstrap_replicates":2000,"bootstrap_seed":20261218,
       "analysis_scope":"Agreement with explicit category labels, not evidence correctness or overall educational validity.",
       "occurrence_comparison":"Not performed because evidence entry granularity varies."})
    print("Completed: 50 essays, 17 categories, 4 teachers, 3400 ratings.")
    print("Reference-definite units:",sum(r["reference"] in (b.Y,b.N) for r in rows),"/ 850")
    print("Output:",args.out.resolve())
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--frozen-dir",type=Path,required=True)
    p.add_argument("--out",type=Path,required=True)
    args=p.parse_args()
    try:run(args)
    except (ValueError,KeyError,OSError,TypeError) as e:p.exit(2,f"STOP: {e}\n")

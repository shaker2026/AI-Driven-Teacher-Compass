"""Frozen, blinded Teacher Compass research comparison (protocol v1.0).
No student identities, essay text, or teacher names are exported by this script.
See README for scope, assumptions, and run commands.
"""
from __future__ import annotations
import argparse, csv, hashlib, json, random, re, statistics
from collections import Counter, defaultdict
from pathlib import Path

IDS=tuple(f"TC{i:03d}" for i in range(1,51))
REVIEWERS=tuple(f"T{i:02d}" for i in range(1,6))
CRITERIA={
 "G01":"Subject-Verb Agreement","G02":"Verb Tense","G03":"Verb Form",
 "G04":"Articles / Determiners","G05":"Prepositions","G06":"Singular / Plural Nouns",
 "G07":"Pronouns","G08":"Adjectives","G09":"Adverbs","G10":"Connectors / Conjunctions",
 "G11":"Spelling / Orthography","S01":"Clause Structure","S02":"Sentence Fragments",
 "S03":"Word Order","V01":"Contextual word choice","W01":"Paragraph organization",
 "W02":"Cohesion / transitions"}
DOMAINS={"G":"Grammar","S":"Syntax","V":"Vocabulary","W":"Writing Skills"}
KEYS={(i,c) for i in IDS for c in CRITERIA}
Y,N,U,M="Issue Detected","No Issue Detected","Uncertain / Insufficient Evidence","Missing"
P,A,Z="Flagged","Review / insufficient evidence","No flag"
EXPECTED_HASHES={
 "Syntax":"2597a645bdb22b2757fdf10d3062cdd97d0bfbc7b473cf7169f98d5204c41d2c",
 "Vocabulary":"799abd01aed7a6e5c9268efc61c5dc7d8e2244b221ab6d61ee14e5ef380df24c",
 "Writing Skills":"3fd069297a3ab376fab2c8a39e9d980923f03f5a528a9f25dcf1cd6d62257233"}
RUNNER_HASH="ba78205daf0b8e6ef6b244492ea0efe220b0a44d97205aee38c902525d960827"

def require(condition,msg):
    if not condition: raise ValueError(msg)
def digest(p): return hashlib.sha256(p.read_bytes()).hexdigest()
def load_json(p): return json.loads(p.read_text(encoding="utf-8-sig"))
def save_json(p, obj): p.write_text(json.dumps(obj,ensure_ascii=False,indent=2,allow_nan=False)+"\n",encoding="utf-8")
def read_csv(p):
    with p.open(encoding="utf-8-sig",newline="") as f: return list(csv.DictReader(f))
def write_csv(p,rows,fields=None):
    rows=list(rows)
    if fields is None:
        require(rows,"No rows for "+p.name)
        fields=list(rows[0])
    with p.open("w",encoding="utf-8-sig",newline="") as f:
        w=csv.DictWriter(f,fields);w.writeheader();w.writerows(rows)
def new_dir(p):
    require(not p.exists() or (p.is_dir() and not any(p.iterdir())),f"Output must be new or empty: {p}")
    p.mkdir(parents=True,exist_ok=True)
def norm_label(s):
    return re.sub(r"\s+"," ",s.replace("–","-").replace("—","-").strip().lower())
def normalize_paragraphs(s):
    return [" ".join(p.split()) for p in re.split(r"(?:\r?\n[ \t]*){2,}",s) if p.strip()]
def paragraph_hash(paras):
    return hashlib.sha256(json.dumps(paras,ensure_ascii=False,separators=(",",":")).encode()).hexdigest()
def code_for(domain,area):
    return next((c for c,a in CRITERIA.items() if DOMAINS[c[0]]==domain and norm_label(a)==norm_label(area)),None)

def threshold_sensitivity(root, counts):
    """Prespecified descriptive sensitivity; never optimize against teachers."""
    profiles={i:load_json(root/"case_evidence"/f"{i}.json") for i in IDS}
    rows=[]
    def add(family,scenario,scope,n,group,whole):
        pct=100*n/len(IDS)
        label=("Immediate Attention" if pct>=whole else "High Priority" if pct>=group
               else "Targeted Support" if n else "Monitor")
        rows.append({"family":family,"scenario":scenario,"scope":scope,"affected":n,
                     "n":len(IDS),"percentage":pct,"group_cutoff":group,"whole_cutoff":whole,"priority":label})
    # Actual reporting behavior includes Preliminary Need as well as Confirmed Need.
    for mode in ("all_reported_needs","confirmed_only"):
        eligible={"Confirmed Need","Preliminary Need","Needs Attention"} if mode=="all_reported_needs" else {"Confirmed Need"}
        for group,whole in ((20,50),(30,60),(40,70)):
            for d in DOMAINS.values():
                n=sum(any(x.get("dimension")==d and x.get("level") in eligible for x in p.get("needs",[])) for p in profiles.values())
                add("class_reporting",mode,d,n,group,whole)
    # Count any category with >= k retained instances; not a teacher judgment or
    # an exact recreation of legacy report promotion (which omits some observations).
    for k in (1,2,3):
        for prefix in ("G","S"):
            cs=[c for c in CRITERIA if c.startswith(prefix)]
            n=sum(any(counts[i,c]>=k for c in cs) for i in IDS)
            add("recurrence",f"at_least_{k}_instances",DOMAINS[prefix],n,30,60)
            for c in cs:
                add("recurrence",f"at_least_{k}_instances",c,sum(counts[i,c]>=k for i in IDS),30,60)
    return rows

def freeze(args):
    root,sample,out=args.prototype_dir,args.sample_dir,args.out
    manifest=load_json(root/"run_manifest.json")
    require(manifest.get("status")=="complete" and set(manifest.get("completed_cases",[]))==set(IDS),"Use the completed revised 50-essay run, not the smoke test.")
    require(set(manifest.get("planned_cases",[]))==set(IDS),"Unexpected planned cases")
    require(manifest.get("reading_comprehension")=="not assessed" and manifest.get("similarity_screening")=="not run","Wrong study scope")
    require(manifest.get("runner_sha256")==RUNNER_HASH,"Runner differs from released Writing Revision. Verify installed version; do not silently bypass.")
    for d,h in EXPECTED_HASHES.items():
        require(manifest.get("analyzer_sha256",{}).get(d)==h,f"{d} analyzer differs from released revision. Verify version/hash before analysis.")
    require(bool(manifest.get("analyzer_sha256",{}).get("Grammar")),"Grammar hash absent")
    source=read_csv(sample/"research_manifest_PRIVATE.csv")
    essay_rows=read_csv(sample/"blinded_essays.csv")
    require(len(source)==len(essay_rows)==50 and {r["case_id"] for r in source}=={r["case_id"] for r in essay_rows}==set(IDS),"Missing or duplicate sampling IDs.")
    source={r["case_id"]:r for r in source}
    texts={r["case_id"]:r["full_text"] for r in essay_rows}
    strata={i:int(source[i]["source_holistic_score"]) for i in IDS}
    require(Counter(strata.values())=={1:10,2:10,3:10,4:10,5:10},"Expected 10 essays in each score stratum 1–5")
    par_hashes={}
    input_hashes={}
    for i in IDS:
        require(hashlib.sha256(texts[i].encode()).hexdigest()==source[i]["essay_sha256"],f"{i}: source essay text hash mismatch")
        f=root/"case_evidence"/f"{i}.json"
        p=load_json(f);input_hashes[i]=digest(f)
        require(p.get("student_id")==i,f"{i}: case ID mismatch")
        require(normalize_paragraphs(p["essay"])==normalize_paragraphs(texts[i]),f"{i}: case essay differs from blinded source")
        par_hashes[i]=paragraph_hash(normalize_paragraphs(texts[i]))
        require("teacher_review" in p["syntax"] and "basic_repetition_review" in p["vocabulary"] and "transition_review" in p["writing"]["cohesion"],f"{i}: revised fields missing")
        require(all(k in p and isinstance(p[k],dict) for k in ("grammar","syntax","vocabulary","writing")),f"{i}: analyzer profile missing")
        require("word_choice_issues" in p["vocabulary"] and "review_issues" in p["vocabulary"],f"{i}: vocabulary evidence missing")
    obs=read_csv(root/"diagnostic_observations.csv")
    counts=Counter();reviews=Counter(); ignored=Counter(); observations_seen=set()
    for r in obs:
        i,d,field,area=r["case_id"],r["dimension"],r["source_field"],r["area"]
        require(i in IDS and d in DOMAINS.values(),f"Unexpected observation ID/domain: {i}/{d}")
        c=code_for(d,area)
        retained=False; review=False
        if d=="Grammar":
            if field in ("main_weaknesses","other_issues","isolated_issues") and c:
                require(r.get("example_index","").strip() and r.get("passes_substantive_check") in ("True","False"),f"{i}/{c}: grammar edit lacks substantive-check result or index")
                retained=r["passes_substantive_check"]=="True"
            elif field=="teacher_review" and c: review=True
        elif d=="Syntax" and c:
            retained=field in ("main_weaknesses","isolated_issues")
            review=field=="teacher_review"
        elif d=="Vocabulary":
            c="V01"
            if field=="word_choice_issues":
                require(r.get("passes_substantive_check") in ("True","False"),f"{i}: vocabulary flag lacks substantive check")
                retained=r["passes_substantive_check"]=="True"
            review=field=="review_issues"
        elif d=="Writing Skills" and c:
            retained=field in ("organization.issues","cohesion.issues")
            review=field=="cohesion.transition_review"
        if (retained or review) and c:
            key=(i,c,field,r.get("example_index",""))
            require(key not in observations_seen,f"Repeated observation index {key}; verify source rows")
            observations_seen.add(key)
            if retained: counts[i,c]+=1
            else: reviews[i,c]+=1
        else: ignored[d,field,area]+=1
    metrics=read_csv(root/"diagnostic_metrics.csv")
    require(len(metrics)==50 and {r["case_id"] for r in metrics}==set(IDS),"Metrics incomplete or duplicate")
    for r in metrics:
        require("transition_review_count" in r and "cohesion_evidence_level" in r,"Revised writing metrics absent")
        i=r["case_id"]
        if r["cohesion_evidence_level"]=="Limited": reviews[i,"W02"]+=1
        if int(r["total_sentences"])==0: reviews[i,"W01"]+=1
        require(int(r["transition_review_count"])<=reviews[i,"W02"],f"{i}: incomplete transition-review export")
    # Cross-check flattened source counts against full revised JSON evidence.
    for i in IDS:
        p=load_json(root/"case_evidence"/f"{i}.json")
        expected=Counter()
        for k,d,fields in [("grammar","Grammar",("main_weaknesses","other_issues","isolated_issues")),("syntax","Syntax",("main_weaknesses","isolated_issues"))]:
            for field in fields:
                for g in p[k].get(field,[]):
                    c=code_for(d,g.get("area",g.get("category","")))
                    if not c: continue
                    for e in g.get("examples",[]):
                        if d=="Grammar":
                            def words(x): return re.findall(r"[a-z0-9]+",str(x).lower())
                            if words(e.get("original",""))==words(e.get("correction",e.get("suggestion",""))):continue
                        expected[c]+=1
        for e in p["vocabulary"]["word_choice_issues"]:
            if re.findall(r"[a-z0-9]+",str(e.get("original","")).lower())!=re.findall(r"[a-z0-9]+",str(e.get("suggestion","")).lower()):
                expected["V01"]+=1
        for k,c in (("organization","W01"),("cohesion","W02")):
            expected[c]=len(p["writing"][k]["evidence"])
        for c in CRITERIA:
            require(expected[c]==counts[i,c],f"{i}/{c}: JSON/CSV retained evidence mismatch; inspect exports.")
    pred=[]
    for i in IDS:
        for c in CRITERIA:
            n=counts[i,c];u=reviews[i,c]
            pred.append({"case_id":i,"code":c,"dimension":DOMAINS[c[0]],"category":CRITERIA[c],
                         "model_status":P if n else (A if u else Z),
                         "model_clear_occurrences":n if not c.startswith("W") else "",
                         "model_retained_evidence_rows":n,"model_review_markers":u,"score_stratum":strata[i]})
    new_dir(out)
    write_csv(out/"prototype_predictions.csv",pred)
    write_csv(out/"out_of_scope_and_excluded_observations.csv",
              [{"dimension":d,"source_field":f,"area":a,"rows":n} for (d,f,a),n in sorted(ignored.items())],
              ["dimension","source_field","area","rows"])
    write_csv(out/"threshold_sensitivity.csv",threshold_sensitivity(root,counts))
    save_json(out/"freeze_manifest.json",{"protocol":"1.0","prediction_sha256":digest(out/"prototype_predictions.csv"),
         "threshold_sensitivity_sha256":digest(out/"threshold_sensitivity.csv"),
         "analysis_script_sha256":digest(Path(__file__)),"run_manifest_sha256":digest(root/"run_manifest.json"),
         "diagnostic_observations_sha256":digest(root/"diagnostic_observations.csv"),
         "diagnostic_metrics_sha256":digest(root/"diagnostic_metrics.csv"),
         "case_json_sha256":input_hashes,"essay_paragraph_sha256":par_hashes,
         "analyzer_sha256":manifest["analyzer_sha256"],"runner_sha256":manifest["runner_sha256"],
         "sampling_manifest_sha256":digest(sample/"research_manifest_PRIVATE.csv"),
         "blinded_essays_sha256":digest(sample/"blinded_essays.csv")})
    print("Frozen 850 prototype decisions; no teacher files used.")
    print("Model states:",dict(Counter(r["model_status"] for r in pred)))
    print("Keep frozen outputs private until teacher annotation is complete.")

def cellstr(x):
    return "" if x is None else str(x).strip()
def read_teacher(path, expected_hashes):
    import openpyxl
    w=openpyxl.load_workbook(path,read_only=True,data_only=False)
    try:
        require({"Instructions","Ratings","Evidence","Essays","Criteria"}<=set(w.sheetnames),f"{path.name}: unexpected workbook sheets")
        reviewer=cellstr(w["Instructions"]["C5"].value)
        require(reviewer in REVIEWERS,f"{path.name}: assign reviewer T01–T05 in Instructions C5")
        paras=defaultdict(dict)
        for i,n,s in w["Essays"].iter_rows(min_row=8,min_col=2,max_col=4,values_only=True):
            if i is None and n is None and s is None:continue
            require(i in IDS and isinstance(n,int) and n>0 and isinstance(s,str) and n not in paras[i],f"{reviewer}: invalid essay text row")
            paras[i][n]=" ".join(s.split())
        require(set(paras)==set(IDS),f"{reviewer}: essay set differs")
        for i in IDS:
            require(sorted(paras[i])==list(range(1,len(paras[i])+1)),f"{reviewer}/{i}: paragraph index gap")
            require(paragraph_hash([paras[i][n] for n in sorted(paras[i])])==expected_hashes[i],f"{reviewer}/{i}: essay text changed")
        counts=Counter();uncertain=Counter(); seen=set(); syntax_locations=set()
        for rownum,row in enumerate(w["Evidence"].iter_rows(min_row=8,min_col=2,max_col=8,values_only=True),8):
            i,c,status,location,original,correction,reason=map(cellstr,row)
            if not any((i,c,status,location,original,correction,reason)): continue
            require((i,c) in KEYS and status in ("Clear","Uncertain") and location and reason,
                f"{reviewer}: incomplete/invalid Evidence row {rownum}")
            if status=="Clear":
                require(original and (correction or c.startswith("W")),f"{reviewer}: clear evidence row {rownum} needs original wording and correction (unless W)")
            key=(i,c,status,norm_label(location),norm_label(original))
            require(key not in seen,f"{reviewer}: duplicate Evidence row {rownum}; resolve before scoring")
            seen.add(key)
            if status=="Clear":
                if c.startswith("S"):
                    loc=(i,c,norm_label(location))
                    require(loc not in syntax_locations,f"{reviewer}: multiple same-location syntax entries row {rownum}")
                    syntax_locations.add(loc)
                counts[i,c]+=1
            else:uncertain[i,c]+=1
        ratings={}
        for rownum,row in enumerate(w["Ratings"].iter_rows(min_row=8,min_col=2,max_col=6,values_only=True),8):
            i,c,domain,criterion,decision=map(cellstr,row)
            if not any(row):continue
            require((i,c) in KEYS and (i,c) not in ratings,f"{reviewer}: invalid/duplicate Rating row {rownum}")
            require(norm_label(criterion)==norm_label(CRITERIA[c]),f"{reviewer}: criterion text altered at row {rownum}")
            d=decision or M
            require(d in (Y,N,U,M),f"{reviewer}: invalid decision row {rownum}")
            n,u=counts[i,c],uncertain[i,c]
            require((d==Y and n>0) or (d==N and n==u==0) or (d==U and n==0 and u>0) or (d==M and n==u==0),
                    f"{reviewer}/{i}/{c}: decision/evidence conflict; resolve before comparison")
            ratings[i,c]=(d,n if not c.startswith("W") and d in (Y,N) else None)
        require(set(ratings)==KEYS,f"{reviewer}: missing template rating rows")
        return reviewer,ratings
    finally:w.close()

def ratio(a,b): return a/b if b else None
def roundnum(x):return round(x,6) if x is not None else None
def score(rows):
    ref=[r for r in rows if r["reference"] in (Y,N)]
    tp=sum(r["reference"]==Y and r["model_status"]==P for r in ref)
    fp=sum(r["reference"]==N and r["model_status"]==P for r in ref)
    fn=sum(r["reference"]==Y and r["model_status"]!=P for r in ref)
    tn=sum(r["reference"]==N and r["model_status"]!=P for r in ref)
    abstain=sum(r["model_status"]==A for r in ref)
    # Review-only cases are not alerts in primary flag-based analysis.
    return {"units":len(rows),"reference_definite":len(ref),"reference_inconclusive":len(rows)-len(ref),
      "model_review_only_definite_ref":abstain,"model_definite_coverage":ratio(len(ref)-abstain,len(ref)),
      "TP":tp,"FP":fp,"FN":fn,"TN":tn,"precision":ratio(tp,tp+fp),"recall":ratio(tp,tp+fn),
      "F1":ratio(2*tp,2*tp+fp+fn),"specificity":ratio(tn,tn+fp),"accuracy":ratio(tp+tn,len(ref))}
def fleiss(rows):
    complete=[r for r in rows if r["teacher_missing"]==0]
    n=len(complete)
    if not n:return {"complete_units":0,"observed_pair_agreement":None,"fleiss_kappa_3class":None}
    counts=[[r["teacher_yes"],r["teacher_no"],r["teacher_uncertain"]] for r in complete]
    obs=sum(sum(v*(v-1) for v in a)/20 for a in counts)/n
    marg=[sum(a[j] for a in counts)/(5*n) for j in range(3)]
    chance=sum(p*p for p in marg)
    return {"complete_units":n,"observed_pair_agreement":obs,"fleiss_kappa_3class":ratio(obs-chance,1-chance)}
def aggregate_count(rows):
    pairs=[(r["model_count"],r["teacher_median_count"]) for r in rows if r["teacher_median_count"] is not None]
    return {"count_units":len(pairs),"mean_absolute_count_difference":statistics.mean(abs(a-b) for a,b in pairs) if pairs else None,
            "mean_signed_count_difference":statistics.mean(a-b for a,b in pairs) if pairs else None}
def percentile(a,p):
    if not a:return None
    a=sorted(a); k=(len(a)-1)*p; lo=int(k); hi=min(lo+1,len(a)-1)
    return a[lo]+(a[hi]-a[lo])*(k-lo)
def bootstrap(rows,n=2000,seed=20261218):
    st=defaultdict(list);by=defaultdict(list)
    for r in rows: by[r["case_id"]].append(r)
    for i,g in by.items(): st[g[0]["score_stratum"]].append(i)
    rng=random.Random(seed); values={k:[] for k in ("precision","recall","F1")}
    for _ in range(n):
        sample=[r for ids in st.values() for i in rng.choices(ids,k=len(ids)) for r in by[i]]
        s=score(sample)
        for k in values:
            if s[k] is not None:values[k].append(s[k])
    return {f"{k}_{field}":roundnum(v) for k,arr in values.items() for field,v in
            (("CI95_low",percentile(arr,.025)),("CI95_high",percentile(arr,.975)),("bootstrap_valid",len(arr)))}
def compare(args):
    frozen,out=args.frozen_dir,args.out
    meta=load_json(frozen/"freeze_manifest.json")
    require(meta["protocol"]=="1.0" and digest(frozen/"prototype_predictions.csv")==meta["prediction_sha256"],"Frozen predictions have changed")
    require(meta["analysis_script_sha256"]==digest(Path(__file__)),"Analysis script changed since freezing")
    pred=read_csv(frozen/"prototype_predictions.csv")
    require(len(pred)==850 and {(r["case_id"],r["code"]) for r in pred}==KEYS,"Frozen prediction grid invalid")
    paths=sorted(p for p in args.teacher_dir.glob("*.xlsx") if not p.name.startswith("~$"))
    require(len(paths)==5,"Provide exactly five returned teacher .xlsx workbooks")
    teachers={};files={}
    for p in paths:
        t,ratings=read_teacher(p,meta["essay_paragraph_sha256"])
        require(t not in teachers,"Duplicate reviewer code "+t)
        teachers[t]=ratings;files[t]=digest(p)
    require(set(teachers)==set(REVIEWERS),"Missing reviewer IDs")
    rows=[]
    for r in pred:
        i,c=r["case_id"],r["code"]
        require(r["model_status"] in (P,A,Z),"Invalid frozen model status")
        votes=[teachers[t][i,c][0] for t in REVIEWERS];ct=Counter(votes)
        ref=Y if ct[Y]>=3 else N if ct[N]>=3 else U
        definite_counts=[teachers[t][i,c][1] for t in REVIEWERS if teachers[t][i,c][1] is not None]
        count=int(r["model_clear_occurrences"]) if not c.startswith("W") else None
        med=statistics.median(definite_counts) if count is not None and ref in (Y,N) else None
        rows.append({**r,"score_stratum":int(r["score_stratum"]),"teacher_yes":ct[Y],"teacher_no":ct[N],
                     "teacher_uncertain":ct[U],"teacher_missing":ct[M],"reference":ref,"model_count":count,
                     "teacher_median_count":med,**{t:teachers[t][i,c][0] for t in REVIEWERS}})
    new_dir(out)
    write_csv(out/"case_category_comparison_PRIVATE.csv",rows)
    summaries=[]
    for label,subset in [("Overall",rows)]+[(d,[r for r in rows if r["dimension"]==d]) for d in DOMAINS.values()]+[(c,[r for r in rows if r["code"]==c]) for c in CRITERIA]:
        s={"scope":label,**score(subset),**fleiss(subset),**aggregate_count(subset)}
        if label=="Overall": s.update(bootstrap(subset))
        summaries.append({k:roundnum(v) if isinstance(v,float) else v for k,v in s.items()})
    fields=list(summaries[0])
    write_csv(out/"diagnostic_agreement_summary.csv",summaries,fields)
    # Additional decided-only results make review-only abstention explicit.
    secondary=[]
    for d in ("Overall",*DOMAINS.values()):
        subset=[r for r in rows if (d=="Overall" or r["dimension"]==d) and r["model_status"]!=A]
        secondary.append({"scope":d,**{k:roundnum(v) if isinstance(v,float) else v for k,v in score(subset).items()}})
    write_csv(out/"decided_only_sensitivity.csv",secondary)
    individual=[]
    for t in REVIEWERS:
        for d in ("Overall",*DOMAINS.values()):
            subset=[{**r,"reference":r[t]} for r in rows if d=="Overall" or r["dimension"]==d]
            individual.append({"reviewer":t,"scope":d,**{k:roundnum(v) if isinstance(v,float) else v for k,v in score(subset).items()}})
    write_csv(out/"individual_reviewer_agreement_PRIVATE.csv",individual)
    save_json(out/"comparison_manifest.json",{"protocol":"1.0","frozen_manifest_sha256":digest(frozen/"freeze_manifest.json"),
             "teacher_workbook_sha256":files,"analysis_script_sha256":digest(Path(__file__)),"bootstrap_replicates":2000,"bootstrap_seed":20261218,
             "units":850,"reviewers":5,"missing_votes":sum(r["teacher_missing"] for r in rows),
             "uncertain_votes":sum(r["teacher_uncertain"] for r in rows),"inconclusive_reference_units":sum(r["reference"]==U for r in rows)})
    print("Analysis complete. Reference-definite:",summaries[0]["reference_definite"],"/ 850")
    print("See diagnostic_agreement_summary.csv; undefined statistics are blank.")

def main():
    p=argparse.ArgumentParser(description=__doc__)
    sub=p.add_subparsers(dest="mode",required=True)
    f=sub.add_parser("freeze",help="Verify completed revised run and freeze 850 predictions before teacher results")
    f.add_argument("--prototype-dir",required=True,type=Path);f.add_argument("--sample-dir",required=True,type=Path);f.add_argument("--out",required=True,type=Path)
    c=sub.add_parser("compare",help="Compare frozen predictions to five completed independent workbooks")
    c.add_argument("--frozen-dir",required=True,type=Path);c.add_argument("--teacher-dir",required=True,type=Path);c.add_argument("--out",required=True,type=Path)
    a=p.parse_args()
    try: (freeze if a.mode=="freeze" else compare)(a)
    except (ValueError,KeyError,OSError,ImportError,TypeError) as e: p.exit(2,f"STOP: {type(e).__name__}: {e}\n")
if __name__=="__main__":main()

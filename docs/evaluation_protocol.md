# Expert comparison protocol

The independent expert study used 50 authentic, previously collected ASAP 2.0 essays and four English-language teacher evaluations. Each essay receives 17 category decisions: eleven grammar/mechanics categories (G01–G11), three syntax categories (S01–S03), contextual word choice (V01), and two writing categories (W01–W02). The exact category mapping is defined by CRITERIA in compare_teacher_compass.py.

Teachers independently label each category Issue Detected, No Issue Detected, or Uncertain / Insufficient Evidence. Three or four matching issue/no-issue decisions yield a definite reference; otherwise the reference is inconclusive. The four-rater script calculates agreement using definite references, treats prototype Review / insufficient evidence as non-alert in the primary analysis, and separately reports decided-only and evidence-screened sensitivity analyses. Confidence intervals are essay-cluster bootstrap intervals when reported. Teacher agreement is not perfect ground truth. Word choice and writing concerns are context-dependent, and lexical diversity indicators are not part of this categorical comparison.

Required restricted files:
- frozen_teacher_compass/prototype_predictions.csv and freeze_manifest.json (original pre-annotation freeze).
- teacher_comparison_4/teacher_ratings_PRIVATE.csv
- teacher_comparison_4/evidence_audit_PRIVATE.csv
- teacher_comparison_4/teacher_ingestion_manifest.json

These files are deliberately withheld. The original teacher response normalization/ingestion materials are not included. The comparison script validates their integrity and completeness. Outputs of that script include private per-case and teacher-level information and should not be committed. The aggregate CSVs in results/ can be inspected without such inputs.

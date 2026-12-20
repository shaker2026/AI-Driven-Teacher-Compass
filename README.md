# AI-Driven Teacher Compass

Research source code accompanying the manuscript **AI-Driven Teacher Compass: An Evidence-Aware Multidimensional English Diagnostic Framework to Support K–12 Literacy in Michigan, USA** (manuscript under review at the time of packaging).

Authors: Shaker Ibrahim Okla Nawasra and Tauheed Khan Mohd, Eastern Michigan University.

Teacher Compass is a teacher-facing diagnostic architecture. It combines five dimensions (grammar, syntax, vocabulary, writing skills and reading comprehension) and retains evidence and uncertainty to support individual and class-level instructional planning. It does not establish mastery from the absence of a flag, replace professional judgment, or establish improved student outcomes.

## What this archive contains

- `modules/`: five analytical modules.
- `multi_student_diagnostic_research.py`: exact essay-only research runner used in the revised evaluation. It imports the original integrated engine, `multi_student_diagnostic.py`, but skips reading assessment and similarity screening. The latter file retains legacy functions for compatibility; do not use its legacy entry point to reproduce the essay study.
- `compare_teacher_compass.py`: original freeze protocol; the older five-rater comparison mode is archived, not the published analysis.
- `teacher_comparison_4/`: final four-rater comparison and exact reference code.
- `syntax_revision/`, `vocabulary_revision/`, `writing_revision/`: original targeted regression scripts; use the wrapper in `tests/`.
- `data_tools/`: sampling and DOCX preparation scripts.
- `results/`: aggregate empirical results, without student-level or teacher-level rows.
- `environment_versions.txt`: supplied December 2026 environment snapshot. `code_provenance.json` records code hashes; eight files match the recorded study manifests, including the four writing analyzers, research runner and comparison scripts.

## 1. Environment

The study was run on Windows in an existing Python 3.11 virtual environment. The requirements list is derived from the supplied later environment snapshot; it is not an independently verified lockfile from the original run. Use the same environment if available. Example for Windows CMD:

```bat
py -3.11 -m venv .venv
.venv\Scripts\activate
python -m pip install -r requirements.txt
python -m spacy download en_core_web_sm
python -c "import en_core_web_sm; print(en_core_web_sm.__version__)"
```

The model used is `en_core_web_sm` 3.8.0. Grammar and vocabulary use the Hugging Face checkpoint `Unbabel/gec-t5_small`, retrieved on first use if not cached. Internet access and sufficient memory/storage are required for that setup. The exact checkpoint revision was not recorded, so future inference may vary. The archive does not redistribute third-party weights, spaCy models, or software dependencies. If an exact listed package is unavailable for your platform, record the substitute and treat outputs as a replication rather than a byte-identical reproduction.

## 2. Run a synthetic smoke test

```bat
python examples\create_demo_input.py
python multi_student_diagnostic_research.py --essay-dir demo_inputs --output-dir reports_demo --limit 1
```

The helper creates 50 synthetic DOCX files because the unchanged research runner checks the full set of case IDs even for a one-essay smoke test. Only the first essay is analyzed. This is not an empirical study. Use a fresh output directory for each run.

## 3. Recreate the essay-sample workflow

Use the official ASAP 2.0 training CSV from the dataset repository: https://github.com/scrosseye/ASAP_2.0. Obtain and use data according to the source terms and applicable institutional ethics restrictions. The dataset is not bundled. The sampling script uses Grade 6, a single prompt, seed 20261217, and ten essays per observed holistic-score stratum (1–5). It preserves source text and paragraph breaks, and produces blinded case IDs. Holistic scores are sampling variables, not category-level ground truth.

From the repository root in Windows CMD, after downloading and extracting the training CSV:

```bat
python data_tools\select_asap_essays.py "C:\path\to\ASAP_2_Final_github_train.csv" private_data\sample
copy data_tools\prepare_word_inputs.py private_data\sample\
python private_data\sample\prepare_word_inputs.py
python multi_student_diagnostic_research.py --essay-dir private_data\sample\student_essays --output-dir reports_research_reproduction
```

On macOS/Linux replace the backslashes with slashes and use `cp` instead of `copy`. Outputs include reports, category observations, and supporting case evidence. Keep these private. The fifty essays form a score-balanced research sample, not a representative or intact classroom. Reading comprehension was not evaluated by the teacher study; no invented reading responses enter this run.

## 4. Validation and evaluation

```bat
python tests\run_regression_checks.py
python tests\check_aggregate_results.py
```

The first command runs the original targeted development checks against temporary copies of the canonical modules. The second verifies the arithmetic of the supplied aggregate empirical results and uses a small synthetic fixture to check the scoring implementation. The original historical 65 component checks and 18 end-to-end checks, and later 24 syntax, 26 vocabulary, and 41 writing checks, are implementation evidence, not diagnostic-accuracy estimates. The original 65/18 test harnesses are not included in the supplied archive. The targeted suites require the model dependencies above.

The original evidence-freeze command (for a **new** study run, before opening teacher results) is:

```bat
python compare_teacher_compass.py freeze --prototype-dir reports_research_reproduction --sample-dir private_data\sample --out frozen_teacher_compass
```

Final empirical comparison uses:

```bat
python teacher_comparison_4\compare_four_teachers.py --frozen-dir frozen_teacher_compass --out comparison_four_teachers
```

The latter requires the original authorized frozen files and normalized teacher annotations and audit files (see `docs/evaluation_protocol.md`). They are not distributed. Do not re-freeze original predictions after inspecting the annotations, or substitute the older five-rater protocol. Independent reproduction of the original expert-comparison results requires access to the restricted inputs or a new separately documented study.

## 5. Interpretation and availability

See `results/README.md` for the aggregate metrics and their interpretation. The independent expert comparison covers 50 essays × 17 categories × 4 evaluators (3,400 ratings). The comparison is category-level flag agreement, not a complete evaluation of linguistic ability or educational effectiveness. Quantitative lexical diversity metrics are not assessed against subjective teacher judgments. The code preserves the original study versions rather than silently changing the evaluated implementation.

Do not publish private case-level reports, mappings, teacher annotations, contact information, or source-data fingerprints. Contact the corresponding author regarding access to restricted study materials, subject to the applicable dataset and ethics conditions. See `LICENSE_NOTE.md` for rights and release status.

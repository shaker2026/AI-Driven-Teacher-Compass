# ============================================================
# MULTI-STUDENT ENGLISH DIAGNOSTIC
# REPORT ENGINE V6
#
# V5 report redesign:
# 1. Run-on Sentences are completely excluded from reporting
#    and class prioritization because prototype testing produced
#    too many false positives.
# 2. Each individual student report now includes a dedicated
#    "Evidence From the Student's Work" section showing actual
#    mistakes/examples and suggested/expected forms.
#
# Additional V4.2 reading-comprehension updates:
# - 16-question assessments are answered one question at a time
# - Reading categories use percentage-based interpretation:
#     >= 75%  -> Potential Strength
#     < 50%   -> Needs Attention
#     50-74.9% -> Intermediate / no automatic classification
#
# Existing writing evidence logic remains unchanged:
# - punctuation/format-only false-positive filtering
# - Confirmed Need vs Preliminary Need
# - writing evidence remains separate from reading-category evidence
# - No Clear Weakness Detected
# - individual and class teacher compass
# - essay similarity / potential shared work review
#
# IMPORTANT:
# Similarity is only a review signal and does NOT prove cheating.
# ============================================================

import os
import re
import html
import math

from pathlib import Path
from docx import Document
from collections import Counter, defaultdict
from difflib import SequenceMatcher

from modules.grammar_analyzer import analyze_grammar
from modules.syntax_analyzer import analyze_syntax
from modules.vocabulary_analyzer import analyze_vocabulary
from modules.writing_analyzer import analyze_writing

from modules.comprehension_analyzer import (
    get_assessments,
    get_assessment,
    analyze_comprehension,
)


# ============================================================
# SETTINGS
# ============================================================

OUTPUT_FOLDER = "reports_final_validation"

# Folder containing one .docx essay per student.
# The filename (without .docx) is used as the Student ID.
# Examples:
#   1.docx   -> Student ID 1
#   25.docx  -> Student ID 25
#   A103.docx -> Student ID A103
STUDENT_ESSAY_FOLDER = "student_essays"

os.makedirs(
    OUTPUT_FOLDER,
    exist_ok=True
)

# Writing evidence:
# 2+ substantive examples = Confirmed Need
# 1 substantive example   = Preliminary Need
CONFIRMED_WRITING_COUNT = 2

# Class instructional thresholds
WHOLE_CLASS_THRESHOLD = 60.0
SMALL_GROUP_THRESHOLD = 30.0

# Similarity thresholds
SIMILARITY_REVIEW_THRESHOLD = 0.82
SIMILARITY_HIGH_THRESHOLD = 0.92
MIN_ESSAY_WORDS_FOR_SIMILARITY = 40

# Reading-comprehension category thresholds
# These match the methodology described in the paper.
READING_STRENGTH_THRESHOLD = 75.0
READING_NEED_THRESHOLD = 50.0


# ============================================================
# GUIDANCE LIBRARIES
# ============================================================

GRAMMAR_GUIDANCE = {

    "Subject-Verb Agreement": {
        "meaning":
            "The student shows difficulty matching the verb form "
            "with the subject.",
        "need":
            "The student needs focused practice matching subjects "
            "and verbs in number and person.",
        "action":
            "Review subject-verb relationships using short sentence-level "
            "examples. Follow this with controlled practice and then check "
            "whether the student applies the same rule independently in "
            "later writing."
    },

    "Prepositions": {
        "meaning":
            "The student shows difficulty selecting appropriate "
            "prepositions in context.",
        "need":
            "The student needs practice choosing prepositions according "
            "to common usage and sentence meaning.",
        "action":
            "Use short contextual exercises with common preposition "
            "combinations, then ask the student to revise similar patterns "
            "in their own writing."
    },

    "Articles / Determiners": {
        "meaning":
            "The student shows difficulty using articles or determiners "
            "accurately.",
        "need":
            "The student needs practice deciding when nouns require "
            "'a/an', 'the', another determiner, or no article.",
        "action":
            "Review article choice using specific/general and count/non-count "
            "noun examples, followed by guided editing of the student's own "
            "sentences."
    },

    "Verb Tense": {
        "meaning":
            "The student shows difficulty selecting or maintaining an "
            "appropriate verb tense.",
        "need":
            "The student needs practice selecting tense according to "
            "time and context.",
        "action":
            "Use timeline-based examples and short paragraph-revision tasks. "
            "Ask the student to explain why each tense is appropriate."
    },

    "Verb Form": {
        "meaning":
            "The student shows difficulty selecting the correct verb form "
            "or verb pattern.",
        "need":
            "The student needs practice with common verb forms and "
            "constructions.",
        "action":
            "Provide short form-selection exercises followed by sentence "
            "rewriting using the student's own examples."
    },

    "Singular / Plural Nouns": {
        "meaning":
            "The student shows difficulty choosing singular and plural "
            "noun forms.",
        "need":
            "The student needs practice recognizing when nouns should be "
            "singular or plural.",
        "action":
            "Review noun-number patterns in short phrases and sentences, "
            "then ask the student to edit similar forms in a revised paragraph."
    },

    "Pronouns": {
        "meaning":
            "The student shows difficulty with pronoun form, reference, "
            "or agreement.",
        "need":
            "The student needs practice selecting pronouns that clearly "
            "match their referents.",
        "action":
            "Use short pronoun-reference exercises and ask the student to "
            "trace each pronoun back to the noun it represents."
    },

    "Adjectives": {
        "meaning":
            "The student shows difficulty selecting or forming adjectives "
            "appropriately.",
        "need":
            "The student needs practice choosing adjective forms that fit "
            "the intended meaning and sentence structure.",
        "action":
            "Review the substantive adjective examples, contrast correct and "
            "incorrect forms, and use short contextual replacement practice."
    },

    "Adverbs": {
        "meaning":
            "The student shows difficulty selecting or placing adverb forms.",
        "need":
            "The student needs practice distinguishing adjective and adverb "
            "functions.",
        "action":
            "Use sentence pairs that contrast adjective and adverb roles, "
            "then apply the distinction to the student's own writing."
    },

    "Connectors / Conjunctions": {
        "meaning":
            "The student shows difficulty selecting appropriate conjunctions "
            "or connectors.",
        "need":
            "The student needs practice connecting clauses according to the "
            "intended logical relationship.",
        "action":
            "Practice choosing connectors by function such as addition, "
            "contrast, cause/result, and sequence."
    },

    "Spelling / Orthography": {
        "meaning":
            "The student shows repeated spelling or orthographic errors that "
            "change the written word form.",
        "need":
            "The student needs focused review of recurring spelling or "
            "orthographic forms.",
        "action":
            "Build a short personalized correction list from recurring "
            "substantive forms and check the same forms in later writing."
    },

    "Spelling": {
        "meaning":
            "The student shows repeated spelling errors that change the "
            "written word form.",
        "need":
            "The student needs focused review of recurring misspelled forms.",
        "action":
            "Build a short personalized spelling list from recurring forms "
            "and reassess the same forms in later writing."
    }
}


SYNTAX_GUIDANCE = {

    # Run-on Sentences intentionally removed from reporting.

    "Sentence Fragments": {
        "meaning":
            "The student shows difficulty producing complete sentence "
            "structures in some places.",
        "need":
            "The student needs practice identifying whether a sentence "
            "contains a complete subject-predicate structure.",
        "action":
            "Use fragment-versus-complete-sentence comparisons, then ask the "
            "student to complete or combine flagged fragments."
    },

    "Word Order": {
        "meaning":
            "The student shows difficulty placing sentence elements in a "
            "conventional English order.",
        "need":
            "The student needs practice with common subject-verb-object and "
            "adverb-placement patterns.",
        "action":
            "Use sentence-reordering activities and contrast the student's "
            "original wording with a more conventional English pattern."
    },

    "Clause Structure": {
        "meaning":
            "The student shows difficulty organizing dependent and independent "
            "clauses or selecting clause connectors.",
        "need":
            "The student needs practice distinguishing dependent clauses from "
            "complete main clauses.",
        "action":
            "Teach clause boundaries using short examples and practice "
            "combining dependent and independent clauses with appropriate "
            "connectors."
    }
}


VOCABULARY_GUIDANCE = {

    "Vocabulary variety": {
        "meaning":
            "The student relies repeatedly on a limited set of basic or "
            "general words.",
        "need":
            "The student needs a wider range of precise vocabulary for "
            "expressing ideas.",
        "action":
            "During revision, ask the student to identify repeated general "
            "words and replace appropriate instances with more specific "
            "alternatives while preserving meaning."
    },

    "Contextual word choice": {
        "meaning":
            "The student uses some words or collocations that do not fit the "
            "context naturally.",
        "need":
            "The student needs practice selecting words and common "
            "collocations that match the intended meaning.",
        "action":
            "Review each substantive word-choice example in context, compare "
            "it with the suggested alternative, and use short collocation "
            "practice based on the student's own sentences."
    }
}


WRITING_GUIDANCE = {

    "Paragraph organization": {
        "meaning":
            "The student's major ideas are not grouped into paragraphs as "
            "clearly as they could be.",
        "need":
            "The student needs practice organizing related ideas into "
            "purposeful paragraphs.",
        "action":
            "Ask the student to identify the major ideas in the essay, group "
            "related sentences, and revise the draft so each paragraph has a "
            "clear central purpose."
    },

    "Cohesion / transitions": {
        "meaning":
            "The student may use too few transitions or rely too heavily on "
            "a limited set of connectors.",
        "need":
            "The student needs practice connecting ideas according to "
            "relationships such as addition, contrast, cause/result, example, "
            "and sequence.",
        "action":
            "Practice selecting connectors by function rather than simply "
            "adding more transition words. Then revise the student's paragraph "
            "using only transitions that genuinely improve clarity."
    }
}


COMPREHENSION_GUIDANCE = {

    "Detail / Explicit Information": {
        "meaning":
            "Current evidence suggests the student may have difficulty locating "
            "information stated directly in a passage.",
        "need":
            "The student needs practice matching question wording with specific "
            "supporting information in the text.",
        "action":
            "Ask the student to underline or identify the exact sentence that "
            "supports an answer before selecting an option."
    },

    "Main Idea": {
        "meaning":
            "Current evidence suggests the student may have difficulty "
            "identifying the central idea of a passage.",
        "need":
            "The student needs practice distinguishing the main message from "
            "supporting details.",
        "action":
            "After each short passage, ask the student to summarize the text "
            "in one sentence and explain which details support that summary."
    },

    "Inference": {
        "meaning":
            "Current evidence suggests the student may have difficulty "
            "combining textual evidence to reach a conclusion that is not "
            "directly stated.",
        "need":
            "The student needs practice making evidence-based inferences.",
        "action":
            "Require the student to identify the sentence or clues that "
            "support an inferred answer before choosing the option."
    },

    "Vocabulary in Context": {
        "meaning":
            "Current evidence suggests the student may have difficulty "
            "determining word meaning from surrounding context.",
        "need":
            "The student needs practice using nearby words, sentence meaning, "
            "and passage context to infer vocabulary meaning.",
        "action":
            "Use short context-clue exercises and ask the student to explain "
            "which words in the passage helped determine the meaning."
    }
}


# ============================================================
# GENERAL HELPERS
# ============================================================

def esc(value):
    return html.escape(str(value))


def safe_filename(value):
    value = re.sub(
        r"[^A-Za-z0-9_-]+",
        "_",
        str(value).strip()
    )
    return value or "unknown_student"


def percentage(count, total):
    if total == 0:
        return 0.0

    return round(
        count / total * 100,
        1
    )


def writing_sample_stats(profile):
    """Return transparent writing-sample statistics for the report."""

    essay = str(profile.get("essay", "") or "")

    # Count ordinary word-like tokens for a clear teacher-facing sample size.
    # The report intentionally says "words" rather than "lexical tokens".
    word_count = len(
        re.findall(
            r"\b[A-Za-z]+(?:['’-][A-Za-z]+)?\b",
            essay
        )
    )

    sentence_count = (
        profile.get("organization", {}).get("total_sentences")
        or
        profile.get("writing", {}).get("organization", {}).get("total_sentences")
        or
        0
    )

    return word_count, sentence_count


def guidance_for(dimension, area):

    tables = {
        "Grammar": GRAMMAR_GUIDANCE,
        "Syntax": SYNTAX_GUIDANCE,
        "Vocabulary": VOCABULARY_GUIDANCE,
        "Writing Skills": WRITING_GUIDANCE,
        "Reading Comprehension": COMPREHENSION_GUIDANCE
    }

    table = tables.get(
        dimension,
        {}
    )

    if area in table:
        return table[area]

    return {
        "meaning":
            f"The student shows a pattern related to {area.lower()}.",
        "need":
            f"The student needs additional practice with {area.lower()}.",
        "action":
            f"Review the flagged evidence, provide targeted practice, and "
            f"reassess {area.lower()} in a later task."
    }


# ============================================================
# FALSE-POSITIVE FILTERING
# ============================================================

def normalize_words(text):
    """
    Ignore punctuation, spacing, case, dash style, etc.

    Examples:
        helpful  -> helpful,
        Nebo—where -> Nebo — where

    become identical.

    But:
        go -> goes
        more easy -> easier
        eather -> either

    remain substantive changes.
    """

    return re.findall(
        r"[a-z0-9]+",
        str(text).lower()
    )


def substantive_change(original, correction):

    return (
        normalize_words(original)
        !=
        normalize_words(correction)
    )


def filter_substantive_examples(examples):

    cleaned = []

    for example in examples:

        original = example.get(
            "original",
            ""
        )

        correction = example.get(
            "correction",
            example.get(
                "suggestion",
                ""
            )
        )

        if substantive_change(
            original,
            correction
        ):
            cleaned.append(
                example
            )

    return cleaned


def filter_grammar_weaknesses(grammar):

    filtered = []

    for weakness in grammar.get(
        "main_weaknesses",
        []
    ):

        substantive_examples = (
            filter_substantive_examples(
                weakness.get(
                    "examples",
                    []
                )
            )
        )

        if not substantive_examples:
            continue

        filtered.append(
            {
                **weakness,
                "count":
                    len(
                        substantive_examples
                    ),
                "examples":
                    substantive_examples
            }
        )

    return filtered


def filter_vocabulary_word_choice(vocabulary):

    cleaned = []

    for issue in vocabulary.get(
        "word_choice_issues",
        []
    ):

        original = issue.get(
            "original",
            ""
        )

        suggestion = issue.get(
            "suggestion",
            ""
        )

        if substantive_change(
            original,
            suggestion
        ):
            cleaned.append(
                issue
            )

    return cleaned


# ============================================================
# EVIDENCE CLASSIFICATION
# ============================================================

def writing_evidence_level(count):

    if count >= CONFIRMED_WRITING_COUNT:
        return "Confirmed Need"

    return "Preliminary Need"


def comprehension_category_status(correct, total):
    """
    Interpret one reading-comprehension category.

    Current prototype rule:
        >= 75%  -> Potential Strength
        < 50%   -> Needs Attention
        otherwise -> Intermediate

    With four questions per category:
        4/4 = 100% -> Potential Strength
        3/4 = 75%  -> Potential Strength
        2/4 = 50%  -> Intermediate
        1/4 = 25%  -> Needs Attention
        0/4 = 0%   -> Needs Attention
    """

    if total <= 0:
        return "Intermediate"

    accuracy = (
        correct
        /
        total
        *
        100
    )

    if accuracy >= READING_STRENGTH_THRESHOLD:
        return "Potential Strength"

    if accuracy < READING_NEED_THRESHOLD:
        return "Needs Attention"

    return "Intermediate"


# ============================================================
# ESSAY SIMILARITY
# ============================================================

def normalize_essay_for_similarity(text):

    return re.findall(
        r"[a-z0-9']+",
        str(text).lower()
    )


def create_ngrams(tokens, n=3):

    if len(tokens) < n:
        return set()

    return {
        tuple(
            tokens[
                index:
                index + n
            ]
        )
        for index in range(
            len(tokens) - n + 1
        )
    }


def jaccard_similarity(set_a, set_b):

    union = (
        set_a
        |
        set_b
    )

    if not union:
        return 0.0

    return (
        len(
            set_a
            &
            set_b
        )
        /
        len(
            union
        )
    )


def cosine_token_similarity(tokens_a, tokens_b):

    counter_a = Counter(
        tokens_a
    )

    counter_b = Counter(
        tokens_b
    )

    vocabulary = (
        set(counter_a)
        |
        set(counter_b)
    )

    dot_product = sum(
        counter_a[token]
        *
        counter_b[token]
        for token in vocabulary
    )

    magnitude_a = math.sqrt(
        sum(
            value * value
            for value in counter_a.values()
        )
    )

    magnitude_b = math.sqrt(
        sum(
            value * value
            for value in counter_b.values()
        )
    )

    if (
        magnitude_a == 0
        or
        magnitude_b == 0
    ):
        return 0.0

    return (
        dot_product
        /
        (
            magnitude_a
            *
            magnitude_b
        )
    )


def essay_similarity_score(text_a, text_b):

    tokens_a = (
        normalize_essay_for_similarity(
            text_a
        )
    )

    tokens_b = (
        normalize_essay_for_similarity(
            text_b
        )
    )

    if (
        len(tokens_a) < MIN_ESSAY_WORDS_FOR_SIMILARITY
        or
        len(tokens_b) < MIN_ESSAY_WORDS_FOR_SIMILARITY
    ):
        return None

    normalized_a = " ".join(
        tokens_a
    )

    normalized_b = " ".join(
        tokens_b
    )

    sequence_score = (
        SequenceMatcher(
            None,
            normalized_a,
            normalized_b
        ).ratio()
    )

    cosine_score = (
        cosine_token_similarity(
            tokens_a,
            tokens_b
        )
    )

    trigram_score = (
        jaccard_similarity(
            create_ngrams(
                tokens_a,
                3
            ),
            create_ngrams(
                tokens_b,
                3
            )
        )
    )

    final_score = (
        0.40 * sequence_score
        +
        0.30 * cosine_score
        +
        0.30 * trigram_score
    )

    return round(
        final_score,
        4
    )


def detect_similar_essays(profiles):

    class_alerts = []

    for profile in profiles:
        profile[
            "similarity_alerts"
        ] = []

    for first_index in range(
        len(profiles)
    ):

        for second_index in range(
            first_index + 1,
            len(profiles)
        ):

            first = profiles[
                first_index
            ]

            second = profiles[
                second_index
            ]

            score = essay_similarity_score(
                first["essay"],
                second["essay"]
            )

            if score is None:
                continue

            if score < SIMILARITY_REVIEW_THRESHOLD:
                continue

            if score >= SIMILARITY_HIGH_THRESHOLD:
                level = "High Similarity"
            else:
                level = "Similarity Review"

            alert = {
                "student_a":
                    str(
                        first["student_id"]
                    ),
                "student_b":
                    str(
                        second["student_id"]
                    ),
                "score":
                    score,
                "percentage":
                    round(
                        score * 100,
                        1
                    ),
                "level":
                    level,
                "message":
                    (
                        "These two writing samples are unusually similar. "
                        "This is a similarity signal only and does not prove "
                        "unauthorized collaboration or cheating. The teacher "
                        "should review the original submissions and assignment "
                        "conditions before drawing any conclusion."
                    )
            }

            class_alerts.append(
                alert
            )

            first[
                "similarity_alerts"
            ].append(
                {
                    **alert,
                    "other_student":
                        str(
                            second["student_id"]
                        )
                }
            )

            second[
                "similarity_alerts"
            ].append(
                {
                    **alert,
                    "other_student":
                        str(
                            first["student_id"]
                        )
                }
            )

    return class_alerts


# ============================================================
# STUDENT ESSAY FILE INPUT
# ============================================================

def natural_sort_key(path):
    """
    Sort filenames naturally so that:
        1.docx, 2.docx, 10.docx
    are processed in numeric order rather than:
        1.docx, 10.docx, 2.docx
    """

    return [
        int(part) if part.isdigit() else part.lower()
        for part in re.split(
            r"(\d+)",
            path.stem
        )
    ]


def read_docx_essay(file_path):
    """
    Read one Word essay while preserving Word paragraph boundaries.

    Each non-empty Word paragraph is joined with a blank line so that
    writing_analyzer.py receives true paragraph separators.
    """

    document = Document(
        file_path
    )

    paragraphs = [
        paragraph.text.strip()

        for paragraph
        in document.paragraphs

        if paragraph.text.strip()
    ]

    return "\n\n".join(
        paragraphs
    ).strip()


def load_student_essays(
    folder=STUDENT_ESSAY_FOLDER
):
    """
    Load every .docx file from the student_essays folder.

    The filename without the .docx extension is used as the Student ID.

    Example:
        student_essays/1.docx
            -> Student ID = 1

        student_essays/Student_25.docx
            -> Student ID = Student_25
    """

    folder_path = Path(
        folder
    )

    if not folder_path.exists():

        print()
        print(
            f"Student essay folder was not found: "
            f"{folder_path}"
        )
        print(
            "Create the folder and place the student "
            "Word documents inside it."
        )

        return []

    if not folder_path.is_dir():

        print()
        print(
            f"The student essay path is not a folder: "
            f"{folder_path}"
        )

        return []

    files = [

        file_path

        for file_path
        in folder_path.glob("*.docx")

        # Ignore temporary Microsoft Word lock files.
        if not file_path.name.startswith("~$")
    ]

    files = sorted(
        files,
        key=natural_sort_key
    )

    students = []

    for file_path in files:

        student_id = (
            file_path.stem.strip()
        )

        try:

            essay = read_docx_essay(
                file_path
            )

        except Exception as error:

            print()
            print(
                f"Could not read "
                f"{file_path.name}: {error}"
            )
            print(
                "This file will be skipped."
            )

            continue

        if not essay:

            print()
            print(
                f"{file_path.name} contains no readable "
                f"essay text and will be skipped."
            )

            continue

        students.append(
            {
                "student_id":
                    student_id,

                "essay":
                    essay,

                "source_file":
                    str(file_path)
            }
        )

    return students


# ============================================================
# INPUT
# ============================================================

def ask_positive_integer(prompt):

    while True:

        try:
            value = int(
                input(
                    prompt
                )
            )

            if value > 0:
                return value

        except ValueError:
            pass

        print(
            "Please enter a positive whole number."
        )


def collect_essay():
    """
    Collect the student's essay while preserving paragraph boundaries.

    IMPORTANT:
    - Leave one blank line between paragraphs.
    - Type END on a new line only after the entire essay.
    - Single line breaks inside a paragraph are preserved here and are
      interpreted by writing_analyzer.py as ordinary wrapped lines.
    """

    print()
    print("Paste the student's essay.")
    print("IMPORTANT: leave one blank line between paragraphs.")
    print("Type END on a new line when finished.")
    print()

    lines = []

    while True:

        text_line = input()

        if text_line.strip().upper() == "END":
            break

        lines.append(text_line)

    # Preserve the original line structure.
    essay = "\n".join(lines)

    # Normalize platform-specific line endings without destroying
    # paragraph boundaries.
    essay = essay.replace("\r\n", "\n").replace("\r", "\n")

    # Normalize blank lines containing only spaces/tabs.
    essay = re.sub(
        r"\n[ \t]+\n",
        "\n\n",
        essay
    )

    # More than one blank separator is unnecessary; keep one clear
    # blank line between paragraph blocks.
    essay = re.sub(
        r"\n(?:[ \t]*\n){2,}",
        "\n\n",
        essay
    )

    return essay.strip()


def collect_comprehension():

    print()
    print(
        "AVAILABLE READING ASSESSMENTS"
    )
    print()

    for item in get_assessments():

        print(
            f"{item['id']} - "
            f"{item['title']} "
            f"({item['question_count']} questions)"
        )

    while True:

        assessment_id = input(
            "\nSelect assessment (A1/A2/A3): "
        ).strip().upper()

        assessment = get_assessment(
            assessment_id
        )

        if assessment:
            break

        print(
            "Invalid assessment choice."
        )

    print()
    print(
        "=" * 72
    )

    print(
        assessment[
            "title"
        ].upper()
    )

    print(
        "=" * 72
    )

    print()
    print(
        assessment[
            "passage"
        ]
    )

    print()
    print(
        "-" * 72
    )

    print(
        "QUESTIONS"
    )

    print(
        "-" * 72
    )

    # Ask for each answer immediately after displaying
    # the corresponding question and options.
    student_answers = []

    questions = assessment[
        "questions"
    ]

    total_questions = len(
        questions
    )

    for index, question in enumerate(
        questions,
        start=1
    ):

        print()
        print(
            f"Question {index} of {total_questions}"
        )

        print(
            f"{question['question']}"
        )

        for (
            letter,
            option
        ) in question[
            "options"
        ].items():

            print(
                f"  {letter}. {option}"
            )

        while True:

            answer = input(
                "Your answer (A/B/C/D): "
            ).strip().upper()

            if answer in {
                "A",
                "B",
                "C",
                "D"
            }:
                student_answers.append(
                    answer
                )
                break

            print(
                "Invalid answer. Please enter A, B, C, or D."
            )

    print()
    print(
        "Reading responses recorded."
    )

    return analyze_comprehension(
        assessment_id,
        student_answers
    )


# ============================================================
# HTML STYLE
# ============================================================

CSS = """
<style>

body {
    font-family: Arial, Helvetica, sans-serif;
    background: #f3f6f9;
    color: #222;
    margin: 0;
    padding: 28px;
}

.container {
    max-width: 1160px;
    margin: auto;
}

.header {
    background: linear-gradient(135deg, #17365d, #315f8f);
    color: white;
    padding: 30px;
    border-radius: 14px;
    margin-bottom: 18px;
}

.card {
    background: white;
    border-radius: 12px;
    padding: 24px;
    margin: 16px 0;
    box-shadow: 0 2px 9px rgba(0,0,0,.08);
}

.green {
    border-left: 6px solid #2e7d32;
}

.orange {
    border-left: 6px solid #c77800;
}

.red {
    border-left: 6px solid #b3261e;
}

.blue {
    border-left: 6px solid #305496;
}

.gray {
    border-left: 6px solid #777;
}

.purple {
    border-left: 6px solid #6f42c1;
}

h1 {
    margin-top: 0;
}

h2 {
    color: #17365d;
    margin-top: 0;
}

h3 {
    color: #304f70;
    margin-bottom: 6px;
}

table {
    width: 100%;
    border-collapse: collapse;
    margin-top: 12px;
}

th,
td {
    padding: 11px;
    border-bottom: 1px solid #ddd;
    text-align: left;
    vertical-align: top;
}

th {
    background: #edf2f7;
}

.evidence {
    background: #f6f8fb;
    border-left: 4px solid #8aa6c1;
    padding: 12px 14px;
    margin: 10px 0;
}

.teacher-action {
    background: #fff7e8;
    border-left: 4px solid #c77800;
    padding: 12px 14px;
    margin: 10px 0;
}

.need-box {
    background: #fff4f1;
    border-left: 4px solid #b3261e;
    padding: 12px 14px;
    margin: 10px 0;
}

.strength-box {
    background: #f1f8f2;
    border-left: 4px solid #2e7d32;
    padding: 12px 14px;
    margin: 10px 0;
}

.neutral-box {
    background: #f4f5f6;
    border-left: 4px solid #777;
    padding: 12px 14px;
    margin: 10px 0;
}

.similarity-box {
    background: #f7f1ff;
    border-left: 4px solid #6f42c1;
    padding: 12px 14px;
    margin: 10px 0;
}

.badge {
    display: inline-block;
    padding: 4px 9px;
    border-radius: 12px;
    font-size: .84em;
    font-weight: bold;
}

.confirmed-need {
    background: #fde8e7;
    color: #a5231d;
}

.preliminary-need {
    background: #fff0d8;
    color: #8a5000;
}

.demonstrated-strength {
    background: #e5f5e8;
    color: #25692d;
}

.preliminary-positive {
    background: #e9f0ff;
    color: #315f8f;
}

.no-weakness {
    background: #ececec;
    color: #555;
}

.similarity {
    background: #eee6ff;
    color: #563294;
}

.muted {
    color: #666;
    font-size: .92em;
}

.big-number {
    font-size: 1.4em;
    font-weight: bold;
    color: #17365d;
}

.error-text {
    color: #b3261e;
    font-weight: bold;
}

.correct-text {
    color: #2e7d32;
    font-weight: bold;
}

details {
    margin-top: 10px;
}

summary {
    cursor: pointer;
    font-weight: bold;
    color: #315f8f;
}

</style>
"""


# ============================================================
# BADGES
# ============================================================

def badge(label):

    css = {

        "Confirmed Need":
            "confirmed-need",

        "Preliminary Need":
            "preliminary-need",

        "Demonstrated Strength":
            "demonstrated-strength",

        "Potential Strength":
            "demonstrated-strength",

        "Needs Attention":
            "confirmed-need",

        "Intermediate":
            "no-weakness",

        "Preliminary Positive Evidence":
            "preliminary-positive",

        "No Clear Weakness Detected":
            "no-weakness",

        "Similarity Review":
            "similarity",

        "High Similarity":
            "similarity"

    }.get(
        label,
        "no-weakness"
    )

    return (
        f"<span class='badge {css}'>"
        f"{esc(label)}"
        f"</span>"
    )


# ============================================================
# ADD WRITING NEED
# ============================================================

def add_writing_need(
    needs,
    dimension,
    area,
    count,
    examples,
    confirmed_note
):

    guidance = guidance_for(
        dimension,
        area
    )

    level = writing_evidence_level(
        count
    )

    if level == "Confirmed Need":

        confidence = confirmed_note

    else:

        confidence = (
            "Preliminary writing evidence — "
            "only one substantive occurrence was detected."
        )

    needs.append(
        {
            "dimension":
                dimension,

            "area":
                area,

            "level":
                level,

            "count":
                count,

            "meaning":
                guidance["meaning"],

            "need":
                guidance["need"],

            "action":
                guidance["action"],

            "examples":
                examples,

            "confidence":
                confidence
        }
    )


# ============================================================
# BUILD STUDENT PROFILE
# ============================================================

def build_student_profile(
    student_id,
    essay,
    grammar,
    syntax,
    vocabulary,
    writing,
    comprehension
):

    organization = writing[
        "organization"
    ]

    cohesion = writing[
        "cohesion"
    ]

    demonstrated_strengths = []
    preliminary_positive = []
    no_clear_weakness = []
    needs = []

    # ========================================================
    # GRAMMAR
    # ========================================================

    filtered_grammar = (
        filter_grammar_weaknesses(
            grammar
        )
    )

    if not filtered_grammar:

        no_clear_weakness.append(
            {
                "dimension":
                    "Grammar",

                "area":
                    "Grammar control",

                "text":
                    (
                        "No repeated substantive grammar weakness was detected "
                        "after punctuation-only, spacing-only, and formatting-only "
                        "corrections were removed."
                    ),

                "teacher_direction":
                    (
                        "Continue monitoring grammar in later writing. This means "
                        "no clear weakness was detected; it does not by itself "
                        "prove grammatical mastery."
                    )
            }
        )

    for weakness in filtered_grammar:

        add_writing_need(
            needs,
            "Grammar",
            weakness["area"],
            weakness["count"],
            weakness.get(
                "examples",
                []
            )[:3],
            "Confirmed repeated substantive grammar evidence"
        )

    # ========================================================
    # SYNTAX
    #
    # IMPORTANT:
    # Run-on Sentences are removed completely from the report.
    # ========================================================

    filtered_syntax_weaknesses = [

        weakness

        for weakness
        in syntax.get(
            "main_weaknesses",
            []
        )

        if weakness.get(
            "area"
        ) != "Run-on Sentences"
    ]

    filtered_syntax_isolated = [

        issue

        for issue
        in syntax.get(
            "isolated_issues",
            []
        )

        if issue.get(
            "area"
        ) != "Run-on Sentences"
    ]

    if (
        not filtered_syntax_weaknesses
        and
        not filtered_syntax_isolated
    ):

        no_clear_weakness.append(
            {
                "dimension":
                    "Syntax",

                "area":
                    "Sentence structure",

                "text":
                    (
                        "No clear recurring sentence-structure weakness was "
                        "detected in this sample using the retained syntax "
                        "categories."
                    ),

                "teacher_direction":
                    (
                        "Continue monitoring clause structure, sentence "
                        "completeness, and word order in later writing. "
                        "Absence of detected problems should not be treated "
                        "as proof of complete mastery."
                    )
            }
        )

    elif (
        not filtered_syntax_weaknesses
        and
        filtered_syntax_isolated
    ):

        no_clear_weakness.append(
            {
                "dimension":
                    "Syntax",

                "area":
                    "Sentence structure",

                "text":
                    (
                        "Only isolated retained syntax observations were "
                        "detected. No repeated syntax pattern currently "
                        "meets the threshold for a confirmed weakness."
                    ),

                "teacher_direction":
                    (
                        "Address isolated issues through routine feedback and "
                        "monitor whether the same pattern repeats in future writing."
                    )
            }
        )

    for weakness in filtered_syntax_weaknesses:

        add_writing_need(
            needs,
            "Syntax",
            weakness["area"],
            weakness["count"],
            weakness.get(
                "examples",
                []
            )[:3],
            "Confirmed repeated syntax evidence"
        )

    # ========================================================
    # VOCABULARY
    # ========================================================

    substantive_word_choice = (
        filter_vocabulary_word_choice(
            vocabulary
        )
    )

    if (
        not vocabulary["basic_overuse"]
        and
        not substantive_word_choice
    ):

        no_clear_weakness.append(
            {
                "dimension":
                    "Vocabulary",

                "area":
                    "Vocabulary use",

                "text":
                    (
                        "No clear basic-word overuse or substantive contextual "
                        "word-choice problem was detected in this sample."
                    ),

                "teacher_direction":
                    (
                        "Continue encouraging precise vocabulary and monitor "
                        "whether the same quality is maintained across future "
                        "writing samples."
                    )
            }
        )

    if vocabulary[
        "basic_overuse"
    ]:

        repetition_count = sum(
            item.get(
                "count",
                0
            )
            for item in vocabulary[
                "basic_overuse"
            ]
        )

        add_writing_need(
            needs,
            "Vocabulary",
            "Vocabulary variety",
            repetition_count,
            vocabulary[
                "basic_overuse"
            ][:5],
            "Confirmed repeated lexical evidence"
        )

    if substantive_word_choice:

        add_writing_need(
            needs,
            "Vocabulary",
            "Contextual word choice",
            len(
                substantive_word_choice
            ),
            substantive_word_choice[:3],
            (
                "Confirmed repeated substantive "
                "word-choice evidence"
            )
        )

    # ========================================================
    # WRITING SKILLS — ORGANIZATION
    # ========================================================

    if not organization[
        "issues"
    ]:

        no_clear_weakness.append(
            {
                "dimension":
                    "Writing Skills",

                "area":
                    "Paragraph organization",

                "text":
                    (
                        "No clear paragraph-organization weakness was detected "
                        "using the current prototype rules."
                    ),

                "teacher_direction":
                    (
                        "Maintain routine paragraph instruction and monitor "
                        "organization across additional writing tasks before "
                        "labeling it a stable strength."
                    )
            }
        )

    else:

        add_writing_need(
            needs,
            "Writing Skills",
            "Paragraph organization",
            len(
                organization["issues"]
            ),
            organization["issues"],
            "Confirmed repeated paragraph-organization evidence"
        )

    # ========================================================
    # WRITING SKILLS — COHESION
    # ========================================================

    if cohesion[
        "evidence_level"
    ] == "Limited":

        no_clear_weakness.append(
            {
                "dimension":
                    "Writing Skills",

                "area":
                    "Cohesion / transitions",

                "text":
                    (
                        "The writing sample provides limited evidence for a "
                        "strong conclusion about cohesion and transition use."
                    ),

                "teacher_direction":
                    (
                        "Collect a longer writing sample before making a "
                        "strong instructional decision about cohesion."
                    )
            }
        )

    elif not cohesion[
        "issues"
    ]:

        no_clear_weakness.append(
            {
                "dimension":
                    "Writing Skills",

                "area":
                    "Cohesion / transitions",

                "text":
                    (
                        "No clear transition-related weakness was detected "
                        "under the current prototype rules."
                    ),

                "teacher_direction":
                    (
                        "Continue reinforcing meaningful transition use and "
                        "monitor whether the pattern remains stable in future writing."
                    )
            }
        )

    else:

        add_writing_need(
            needs,
            "Writing Skills",
            "Cohesion / transitions",
            len(
                cohesion["issues"]
            ),
            cohesion["issues"],
            "Confirmed repeated cohesion evidence"
        )

    # ========================================================
    # COMPREHENSION
    #
    # Category interpretation follows the thresholds used in
    # the paper:
    #   >= 75%  -> Potential Strength
    #   < 50%   -> Needs Attention
    #   50-74.9% -> Intermediate / no automatic classification
    # ========================================================

    for (
        area,
        category
    ) in comprehension[
        "category_profile"
    ].items():

        correct = category[
            "correct"
        ]

        total = category[
            "total"
        ]

        accuracy = category[
            "accuracy"
        ]

        category_status = (
            comprehension_category_status(
                correct,
                total
            )
        )

        if category_status == "Potential Strength":

            demonstrated_strengths.append(
                {
                    "dimension":
                        "Reading Comprehension",

                    "area":
                        area,

                    "level":
                        "Potential Strength",

                    "text":
                        (
                            f"The student answered {correct} of {total} "
                            f"{area.lower()} question(s) correctly "
                            f"({accuracy:.1f}%)."
                        ),

                    "teacher_direction":
                        (
                            "This assessment provides positive evidence in this "
                            "reading skill. Continue monitoring the same skill "
                            "across additional passages before treating it as "
                            "stable mastery."
                        )
                }
            )

        elif category_status == "Needs Attention":

            guidance = guidance_for(
                "Reading Comprehension",
                area
            )

            missed_questions = [

                question

                for question
                in comprehension[
                    "question_results"
                ]

                if (
                    question["type"] == area
                    and
                    not question["is_correct"]
                )
            ]

            needs.append(
                {
                    "dimension":
                        "Reading Comprehension",

                    "area":
                        area,

                    "level":
                        "Needs Attention",

                    "count":
                        total - correct,

                    "meaning":
                        guidance["meaning"],

                    "need":
                        guidance["need"],

                    "action":
                        guidance["action"],

                    "examples":
                        missed_questions,

                    "confidence":
                        (
                            f"Reading category result: {correct}/{total} correct "
                            f"({accuracy:.1f}%). This is below the prototype's "
                            f"{READING_NEED_THRESHOLD:.0f}% needs-attention "
                            "threshold. The finding is assessment-specific and "
                            "should still be checked across additional reading tasks."
                        )
                }
            )

        else:

            no_clear_weakness.append(
                {
                    "dimension":
                        "Reading Comprehension",

                    "area":
                        area,

                    "text":
                        (
                            f"The student answered {correct} of {total} "
                            f"{area.lower()} question(s) correctly "
                            f"({accuracy:.1f}%). This intermediate result is "
                            "neither classified as a potential strength nor as "
                            "an area needing attention under the current rules."
                        ),

                    "teacher_direction":
                        (
                            "Continue normal instruction and collect additional "
                            "reading evidence before assigning a stronger "
                            "classification to this skill."
                        )
                }
            )

    # ========================================================
    # PRIORITY ORDER
    # ========================================================

    evidence_weight = {
        "Confirmed Need": 3,
        "Needs Attention": 2,
        "Preliminary Need": 1
    }

    needs.sort(
        key=lambda item: (
            evidence_weight.get(
                item["level"],
                0
            ),
            item.get(
                "count",
                0
            )
        ),
        reverse=True
    )

    return {
        "student_id":
            student_id,

        "essay":
            essay,

        "grammar":
            grammar,

        "syntax":
            syntax,

        "vocabulary":
            vocabulary,

        "writing":
            writing,

        "comprehension":
            comprehension,

        "organization":
            organization,

        "cohesion":
            cohesion,

        "demonstrated_strengths":
            demonstrated_strengths,

        "preliminary_positive":
            preliminary_positive,

        "no_clear_weakness":
            no_clear_weakness,

        "needs":
            needs,

        "similarity_alerts":
            []
    }


# ============================================================
# EVIDENCE RENDERING
# ============================================================

def render_evidence(need):

    result = ""

    # --------------------------------------------------------
    # Grammar
    # --------------------------------------------------------

    if need[
        "dimension"
    ] == "Grammar":

        for example in need[
            "examples"
        ]:

            result += f"""
            <div class="evidence">

            <strong>
            Student sentence:
            </strong>

            {esc(example.get('sentence', ''))}

            <br>

            <strong>
            Student wrote:
            </strong>

            {esc(example.get('original', ''))}

            <br>

            <strong>
            Suggested form:
            </strong>

            {esc(example.get('correction', ''))}

            </div>
            """

    # --------------------------------------------------------
    # Syntax
    # --------------------------------------------------------

    elif need[
        "dimension"
    ] == "Syntax":

        # Defensive exclusion
        if need[
            "area"
        ] == "Run-on Sentences":
            return ""

        for example in need[
            "examples"
        ]:

            result += f"""
            <div class="evidence">

            <strong>
            Student sentence:
            </strong>

            {esc(example.get('sentence', ''))}

            <br>

            <strong>
            Why flagged:
            </strong>

            {esc(example.get('reason', ''))}

            </div>
            """

    # --------------------------------------------------------
    # Vocabulary
    # --------------------------------------------------------

    elif need[
        "dimension"
    ] == "Vocabulary":

        if need[
            "area"
        ] == "Vocabulary variety":

            for example in need[
                "examples"
            ]:

                result += f"""
                <div class="evidence">

                <strong>
                Repeated general/basic word:
                </strong>

                {esc(example.get('word', ''))}

                —

                {esc(example.get('count', ''))}
                occurrences

                </div>
                """

        else:

            for example in need[
                "examples"
            ]:

                result += f"""
                <div class="evidence">

                <strong>
                Student sentence:
                </strong>

                {esc(example.get('sentence', ''))}

                <br>

                <strong>
                Student used:
                </strong>

                {esc(example.get('original', ''))}

                <br>

                <strong>
                Suggested alternative:
                </strong>

                {esc(example.get('suggestion', ''))}

                </div>
                """

    # --------------------------------------------------------
    # Writing Skills
    # --------------------------------------------------------

    elif need[
        "dimension"
    ] == "Writing Skills":

        for example in need[
            "examples"
        ]:

            result += f"""
            <div class="evidence">

            {esc(example)}

            </div>
            """

    # --------------------------------------------------------
    # Reading
    # --------------------------------------------------------

    elif need[
        "dimension"
    ] == "Reading Comprehension":

        for example in need[
            "examples"
        ]:

            result += f"""
            <div class="evidence">

            <strong>
            Question:
            </strong>

            {esc(example.get('question', ''))}

            <br>

            <strong>
            Student answer:
            </strong>

            {esc(example.get('student_answer', ''))}

            <br>

            <strong>
            Correct answer:
            </strong>

            {esc(example.get('correct_answer', ''))}

            </div>
            """

    return result


# ============================================================
# STUDENT MISTAKE / EVIDENCE TABLE
# ============================================================

def build_student_evidence_table(profile):

    rows = []

    for need in profile[
        "needs"
    ]:

        dimension = need[
            "dimension"
        ]

        area = need[
            "area"
        ]

        status = need[
            "level"
        ]

        # Defensive exclusion
        if (
            dimension == "Syntax"
            and
            area == "Run-on Sentences"
        ):
            continue

        # ====================================================
        # GRAMMAR
        # ====================================================

        if dimension == "Grammar":

            for example in need.get(
                "examples",
                []
            ):

                original = example.get(
                    "original",
                    ""
                )

                correction = example.get(
                    "correction",
                    ""
                )

                sentence = example.get(
                    "sentence",
                    ""
                )

                rows.append(
                    f"""
                    <tr>

                    <td>
                    {esc(dimension)}
                    </td>

                    <td>
                    {esc(area)}
                    </td>

                    <td>

                    <span class="error-text">
                    {esc(original)}
                    </span>

                    <br>

                    <span class="muted">
                    {esc(sentence)}
                    </span>

                    </td>

                    <td>

                    <span class="correct-text">
                    {esc(correction)}
                    </span>

                    </td>

                    <td>
                    {badge(status)}
                    </td>

                    </tr>
                    """
                )

        # ====================================================
        # VOCABULARY
        # ====================================================

        elif dimension == "Vocabulary":

            if area == "Vocabulary variety":

                for example in need.get(
                    "examples",
                    []
                ):

                    word = example.get(
                        "word",
                        ""
                    )

                    count = example.get(
                        "count",
                        ""
                    )

                    rows.append(
                        f"""
                        <tr>

                        <td>
                        Vocabulary
                        </td>

                        <td>
                        Vocabulary variety
                        </td>

                        <td>

                        Repeated word:

                        <span class="error-text">
                        {esc(word)}
                        </span>

                        ({esc(count)} times)

                        </td>

                        <td>

                        Use more precise alternatives
                        where appropriate.

                        </td>

                        <td>
                        {badge(status)}
                        </td>

                        </tr>
                        """
                    )

            else:

                for example in need.get(
                    "examples",
                    []
                ):

                    original = example.get(
                        "original",
                        ""
                    )

                    suggestion = example.get(
                        "suggestion",
                        ""
                    )

                    sentence = example.get(
                        "sentence",
                        ""
                    )

                    rows.append(
                        f"""
                        <tr>

                        <td>
                        Vocabulary
                        </td>

                        <td>
                        {esc(area)}
                        </td>

                        <td>

                        <span class="error-text">
                        {esc(original)}
                        </span>

                        <br>

                        <span class="muted">
                        {esc(sentence)}
                        </span>

                        </td>

                        <td>

                        <span class="correct-text">
                        {esc(suggestion)}
                        </span>

                        </td>

                        <td>
                        {badge(status)}
                        </td>

                        </tr>
                        """
                    )

        # ====================================================
        # SYNTAX
        # ====================================================

        elif dimension == "Syntax":

            for example in need.get(
                "examples",
                []
            ):

                sentence = example.get(
                    "sentence",
                    ""
                )

                reason = example.get(
                    "reason",
                    ""
                )

                rows.append(
                    f"""
                    <tr>

                    <td>
                    Syntax
                    </td>

                    <td>
                    {esc(area)}
                    </td>

                    <td>

                    <span class="error-text">
                    {esc(sentence)}
                    </span>

                    </td>

                    <td>

                    {esc(reason)}

                    </td>

                    <td>
                    {badge(status)}
                    </td>

                    </tr>
                    """
                )

        # ====================================================
        # WRITING SKILLS
        # ====================================================

        elif dimension == "Writing Skills":

            for example in need.get(
                "examples",
                []
            ):

                rows.append(
                    f"""
                    <tr>

                    <td>
                    Writing Skills
                    </td>

                    <td>
                    {esc(area)}
                    </td>

                    <td>
                    {esc(example)}
                    </td>

                    <td>
                    Follow the teacher direction shown in the
                    detailed diagnostic section.
                    </td>

                    <td>
                    {badge(status)}
                    </td>

                    </tr>
                    """
                )

        # ====================================================
        # READING COMPREHENSION
        # ====================================================

        elif dimension == "Reading Comprehension":

            for example in need.get(
                "examples",
                []
            ):

                question = example.get(
                    "question",
                    ""
                )

                student_answer = example.get(
                    "student_answer",
                    ""
                )

                correct_answer = example.get(
                    "correct_answer",
                    ""
                )

                rows.append(
                    f"""
                    <tr>

                    <td>
                    Reading Comprehension
                    </td>

                    <td>
                    {esc(area)}
                    </td>

                    <td>

                    <strong>
                    Question:
                    </strong>

                    {esc(question)}

                    <br><br>

                    Student answer:

                    <span class="error-text">
                    {esc(student_answer)}
                    </span>

                    </td>

                    <td>

                    Correct answer:

                    <span class="correct-text">
                    {esc(correct_answer)}
                    </span>

                    </td>

                    <td>
                    {badge(status)}
                    </td>

                    </tr>
                    """
                )

    if not rows:

        return """
        <p>
        No substantive error evidence is available to display
        from the current sample.
        </p>
        """

    return f"""
    <table>

    <tr>

    <th>
    Dimension
    </th>

    <th>
    Area
    </th>

    <th>
    Evidence From Student Work
    </th>

    <th>
    Suggested / Expected Form
    </th>

    <th>
    Status
    </th>

    </tr>

    {''.join(rows)}

    </table>
    """


# ============================================================
# RENDER NEED
# ============================================================

def render_need(need):

    # Defensive exclusion
    if (
        need["dimension"] == "Syntax"
        and
        need["area"] == "Run-on Sentences"
    ):
        return ""

    return f"""
    <div class="need-box">

    {badge(need['level'])}

    <h3>

    {esc(need['dimension'])}:
    {esc(need['area'])}

    </h3>

    <p>

    <strong>
    What the evidence shows:
    </strong>

    {esc(need['meaning'])}

    </p>

    <p>

    <strong>
    What the student needs:
    </strong>

    {esc(need['need'])}

    </p>

    {render_evidence(need)}

    <div class="teacher-action">

    <strong>
    Teacher direction:
    </strong>

    {esc(need['action'])}

    </div>

    <p class="muted">

    <strong>
    Evidence status:
    </strong>

    {esc(need['confidence'])}

    </p>

    </div>
    """


# ============================================================
# RENDER STRENGTH
# ============================================================

def render_strength(strength):

    return f"""
    <div class="strength-box">

    {badge(strength['level'])}

    <h3>

    {esc(strength['dimension'])}:
    {esc(strength['area'])}

    </h3>

    <p>
    {esc(strength['text'])}
    </p>

    <p>

    <strong>
    Teacher direction:
    </strong>

    {esc(strength['teacher_direction'])}

    </p>

    </div>
    """


# ============================================================
# NO CLEAR WEAKNESS
# ============================================================

def render_no_clear_weakness(item):

    return f"""
    <div class="neutral-box">

    {badge('No Clear Weakness Detected')}

    <h3>

    {esc(item['dimension'])}:
    {esc(item['area'])}

    </h3>

    <p>
    {esc(item['text'])}
    </p>

    <p>

    <strong>
    Teacher direction:
    </strong>

    {esc(item['teacher_direction'])}

    </p>

    </div>
    """


# ============================================================
# STUDENT SIMILARITY
# ============================================================

def render_student_similarity(profile):

    alerts = profile[
        "similarity_alerts"
    ]

    if not alerts:

        return """
        <div class="card purple">

        <h2>
        8. Writing Similarity Review
        </h2>

        <p>
        No unusually high similarity with another submitted
        essay was detected using the current prototype threshold.
        </p>

        </div>
        """

    blocks = ""

    for alert in alerts:

        blocks += f"""
        <div class="similarity-box">

        {badge(alert['level'])}

        <p>

        <strong>
        Compared with Student:
        </strong>

        {esc(alert['other_student'])}

        </p>

        <p>

        <strong>
        Similarity score:
        </strong>

        {alert['percentage']:.1f}%

        </p>

        <p>
        {esc(alert['message'])}
        </p>

        <p>

        <strong>
        Teacher direction:
        </strong>

        Review both original essays, the assignment prompt,
        permitted collaboration, drafts, common source material,
        and any template provided to students before making an
        academic-integrity determination.

        </p>

        </div>
        """

    return f"""
    <div class="card purple">

    <h2>
    8. Potential Shared Work / Writing Similarity Review
    </h2>

    {blocks}

    </div>
    """


# ============================================================
# INDIVIDUAL REPORT
# ============================================================

def _student_dimension_needs(profile, dimension):
    return [
        item for item in profile.get("needs", [])
        if item.get("dimension") == dimension
        and not (
            dimension == "Syntax"
            and item.get("area") == "Run-on Sentences"
        )
    ]


def _student_dimension_neutral(profile, dimension):
    return [
        item for item in profile.get("no_clear_weakness", [])
        if item.get("dimension") == dimension
    ]


def _writing_dimension_status(profile, dimension):
    needs = _student_dimension_needs(profile, dimension)

    if any(item.get("level") == "Confirmed Need" for item in needs):
        return "Needs Attention"

    if needs:
        return "Developing"

    return "No Clear Weakness Detected"


def _reading_overall_status(comprehension):
    statuses = []

    for values in comprehension.get("category_profile", {}).values():
        statuses.append(
            comprehension_category_status(
                values.get("correct", 0),
                values.get("total", 0)
            )
        )

    if any(status == "Needs Attention" for status in statuses):
        return "Needs Attention"

    if statuses and all(status == "Potential Strength" for status in statuses):
        return "Potential Strength"

    return "Developing"


def _simple_status_badge(label):
    css_map = {
        "Needs Attention": "confirmed-need",
        "Developing": "preliminary-positive",
        "Potential Strength": "demonstrated-strength",
        "No Clear Weakness Detected": "no-weakness",
        "Intermediate": "no-weakness",
    }
    css = css_map.get(label, "no-weakness")
    return f"<span class='badge {css}'>{esc(label)}</span>"


def _render_need_examples(need, limit=2):
    examples = need.get("examples", [])[:limit]
    if not examples:
        return ""

    parts = []
    dimension = need.get("dimension")

    for example in examples:
        if dimension == "Grammar":
            sentence = example.get("sentence", "")
            original = example.get("original", "")
            correction = example.get("correction", "")
            parts.append(
                f"<div class='evidence'><strong>Example:</strong> {esc(sentence)}"
                f"<br><strong>Student form:</strong> {esc(original)}"
                f" &nbsp;→&nbsp; <strong>Expected:</strong> {esc(correction)}</div>"
            )

        elif dimension == "Syntax":
            parts.append(
                f"<div class='evidence'><strong>Example:</strong> "
                f"{esc(example.get('sentence', ''))}"
                f"<br><strong>Reason:</strong> {esc(example.get('reason', ''))}</div>"
            )

        elif dimension == "Vocabulary":
            if need.get("area") == "Vocabulary variety":
                parts.append(
                    f"<div class='evidence'><strong>Repeated word:</strong> "
                    f"{esc(example.get('word', ''))} "
                    f"({esc(example.get('count', ''))} times)</div>"
                )
            else:
                parts.append(
                    f"<div class='evidence'><strong>Example:</strong> "
                    f"{esc(example.get('sentence', ''))}"
                    f"<br><strong>Student used:</strong> {esc(example.get('original', ''))}"
                    f" &nbsp;→&nbsp; <strong>Suggested:</strong> "
                    f"{esc(example.get('suggestion', ''))}</div>"
                )

        elif dimension == "Writing Skills":
            parts.append(f"<div class='evidence'>{esc(example)}</div>")

        elif dimension == "Reading Comprehension":
            parts.append(
                f"<div class='evidence'><strong>Question:</strong> "
                f"{esc(example.get('question', ''))}"
                f"<br><strong>Student answer:</strong> {esc(example.get('student_answer', ''))}"
                f" &nbsp;|&nbsp; <strong>Correct answer:</strong> "
                f"{esc(example.get('correct_answer', ''))}</div>"
            )

    return "".join(parts)


def _render_student_dimension(profile, dimension, title, intro=""):
    needs = _student_dimension_needs(profile, dimension)
    neutral = _student_dimension_neutral(profile, dimension)
    status = _writing_dimension_status(profile, dimension)

    weakness_rows = []
    for need in needs:
        weakness_rows.append(
            f"""
            <tr>
                <td>{esc(need.get('area', ''))}</td>
                <td>{_simple_status_badge('Needs Attention' if need.get('level') == 'Confirmed Need' else 'Developing')}</td>
                <td>{esc(need.get('meaning', ''))}</td>
            </tr>
            """
        )

    if weakness_rows:
        weakness_html = f"""
        <h3>Areas Needing Attention</h3>
        <table>
            <tr><th>Area</th><th>Status</th><th>What the Evidence Shows</th></tr>
            {''.join(weakness_rows)}
        </table>
        """
    else:
        weakness_html = (
            "<div class='strength-box'><strong>No clear recurring weakness was detected "
            "in this category in the current sample.</strong></div>"
        )

    positive_text = ""
    if neutral:
        positive_text = " ".join(item.get("text", "") for item in neutral)
    elif needs:
        positive_text = (
            "The areas listed below are the recurring concerns detected in this sample. "
            "Other unflagged areas are not automatically treated as strengths or mastered skills."
        )
    else:
        positive_text = "No clear recurring weakness was detected in the current sample. This is a monitoring result, not proof of mastery."

    evidence_html = "".join(_render_need_examples(need, 2) for need in needs[:3])

    actions = []
    seen = set()
    for need in needs:
        action = need.get("action", "")
        if action and action not in seen:
            seen.add(action)
            actions.append(action)

    if actions:
        action_html = "<ul>" + "".join(f"<li>{esc(action)}</li>" for action in actions[:3]) + "</ul>"
    else:
        action_html = "<p>Continue normal instruction and monitor this area in later work.</p>"

    return f"""
    <div class='card blue'>
        <h2>{esc(title)}</h2>
        <p><strong>Overall status:</strong> {_simple_status_badge(status)}</p>
        {f'<p>{esc(intro)}</p>' if intro else ''}

        <h3>Other Observations</h3>
        <div class='neutral-box'>{esc(positive_text)}</div>

        {weakness_html}

        {("<h3>Evidence From the Student's Work</h3>" + evidence_html) if evidence_html else ''}

        <h3>Recommended Next Practice</h3>
        <div class='teacher-action'>{action_html}</div>
    </div>
    """


def _render_vocabulary_dimension(profile):
    vocabulary = profile.get("vocabulary", {})
    needs = _student_dimension_needs(profile, "Vocabulary")
    status = _writing_dimension_status(profile, "Vocabulary")

    metric_parts = []
    for key, label in [
        ("ttr", "TTR"),
        ("mattr", "MATTR"),
        ("mtld", "MTLD"),
    ]:
        value = vocabulary.get(key)
        if value is not None:
            metric_parts.append(f"{label}: {esc(value)}")

    metrics = " | ".join(metric_parts)

    repetition = vocabulary.get("basic_overuse", [])
    word_choice = filter_vocabulary_word_choice(vocabulary)

    rows = []
    rows.append(
        "<tr><td>Lexical Diversity</td><td>" +
        (esc(metrics) if metrics else "Metrics recorded by the vocabulary analyzer") +
        "</td><td>Descriptive evidence</td></tr>"
    )

    rows.append(
        f"<tr><td>Repetition</td><td>{len(repetition)} basic/general overuse pattern(s)</td>"
        f"<td>{_simple_status_badge('Needs Attention' if repetition else 'No Clear Weakness Detected')}</td></tr>"
    )

    rows.append(
        f"<tr><td>Contextual Word Choice</td><td>{len(word_choice)} retained issue(s)</td>"
        f"<td>{_simple_status_badge('Needs Attention' if word_choice else 'No Clear Weakness Detected')}</td></tr>"
    )

    evidence_html = "".join(_render_need_examples(need, 2) for need in needs[:3])

    actions = []
    for need in needs:
        if need.get("action") and need.get("action") not in actions:
            actions.append(need.get("action"))

    return f"""
    <div class='card blue'>
        <h2>5. Vocabulary</h2>
        <p><strong>Overall status:</strong> {_simple_status_badge(status)}</p>
        <table>
            <tr><th>Vocabulary Area</th><th>Current Evidence</th><th>Status</th></tr>
            {''.join(rows)}
        </table>
        <h3>Current Vocabulary Interpretation</h3>
        <div class='neutral-box'>
            {'No clear contextual word-choice weakness was detected in this sample; this does not by itself establish mastery.' if not word_choice else 'Vocabulary evidence is mixed; review the needs listed below.'}
        </div>
        <h3>Areas Needing Attention</h3>
        {evidence_html if evidence_html else '<div class="neutral-box">No clear vocabulary weakness was detected in the current sample.</div>'}
        <h3>Recommended Next Practice</h3>
        <div class='teacher-action'>
            {('<ul>' + ''.join(f'<li>{esc(a)}</li>' for a in actions[:3]) + '</ul>') if actions else '<p>Continue encouraging precise and varied vocabulary.</p>'}
        </div>
    </div>
    """


def _render_writing_skills_dimension(profile):
    organization = profile.get("organization", {})
    cohesion = profile.get("cohesion", {})

    org_issue = bool(organization.get("issues"))
    cohesion_limited = cohesion.get("evidence_level") == "Limited"
    cohesion_issue = bool(cohesion.get("issues")) and not cohesion_limited

    if org_issue or cohesion_issue:
        overall = "Needs Attention"
    elif cohesion_limited:
        overall = "Developing"
    else:
        overall = "No Clear Weakness Detected"

    org_status = "Needs Attention" if org_issue else "No Clear Weakness Detected"
    if cohesion_limited:
        coh_status = "Developing"
    else:
        coh_status = "Needs Attention" if cohesion_issue else "No Clear Weakness Detected"

    org_evidence = "; ".join(organization.get("issues", [])) or "No organization issue detected by the current rules."
    coh_evidence = "; ".join(cohesion.get("issues", [])) or (
        "Writing sample too short for a strong cohesion conclusion."
        if cohesion_limited else
        "No transition-related issue detected by the current rules."
    )

    recommendations = profile.get("writing", {}).get("recommendations", [])

    return f"""
    <div class='card blue'>
        <h2>6. Writing Skills</h2>
        <p><strong>Overall status:</strong> {_simple_status_badge(overall)}</p>
        <table>
            <tr><th>Writing Area</th><th>Status</th><th>Evidence</th></tr>
            <tr><td>Paragraph Organization</td><td>{_simple_status_badge(org_status)}</td><td>{esc(org_evidence)}</td></tr>
            <tr><td>Transition-Based Cohesion</td><td>{_simple_status_badge(coh_status)}</td><td>{esc(coh_evidence)}</td></tr>
        </table>
        <h3>Current Writing Interpretation</h3>
        <div class='neutral-box'>
            {'Paragraph organization is not currently flagged as a recurring concern; this is not proof of mastery.' if not org_issue else 'Paragraph organization requires attention under the current prototype rules.'}
            {' Transition use is not currently flagged as a recurring concern.' if not cohesion_issue and not cohesion_limited else ''}
        </div>
        <h3>Recommended Next Practice</h3>
        <div class='teacher-action'>
            {('<ul>' + ''.join(f'<li>{esc(r)}</li>' for r in recommendations) + '</ul>') if recommendations else '<p>Continue normal writing practice and monitor organization and transitions.</p>'}
        </div>
    </div>
    """


def _render_reading_dimension(profile):
    comprehension = profile.get("comprehension", {})
    overall = _reading_overall_status(comprehension)
    rows = []
    strengths = []
    weaknesses = []

    for area, values in comprehension.get("category_profile", {}).items():
        correct = values.get("correct", 0)
        total = values.get("total", 0)
        accuracy = values.get("accuracy", 0)
        status = comprehension_category_status(correct, total)

        rows.append(
            f"<tr><td>{esc(area)}</td><td>{correct}/{total}</td>"
            f"<td>{esc(accuracy)}%</td><td>{_simple_status_badge(status)}</td></tr>"
        )

        if status == "Potential Strength":
            strengths.append(area)
        elif status == "Needs Attention":
            weaknesses.append(area)

    strength_text = (
        ", ".join(strengths)
        if strengths else
        "No reading subskill reached the Potential Strength threshold in this assessment."
    )

    weakness_text = (
        ", ".join(weaknesses)
        if weaknesses else
        "No reading subskill fell below the Needs Attention threshold."
    )

    rec_map = {
        "Detail / Explicit Information": "Practice locating directly stated evidence before selecting an answer.",
        "Main Idea": "Practice identifying the central message and separating it from supporting details.",
        "Inference": "Practice making conclusions from specific clues in the passage.",
        "Vocabulary in Context": "Practice using nearby words and sentence meaning to infer vocabulary meaning.",
    }

    recs = [rec_map[a] for a in weaknesses if a in rec_map]

    return f"""
    <div class='card blue'>
        <h2>7. Reading Comprehension</h2>
        <p><strong>Overall assessment:</strong> {comprehension.get('correct', 0)}/{comprehension.get('question_count', 0)} correct ({esc(comprehension.get('accuracy', 0))}%)</p>
        <p><strong>Overall score interpretation:</strong> {esc(comprehension.get('overall_interpretation', ''))}</p>
        <p><strong>Skill-level diagnostic status:</strong> {_simple_status_badge(overall)}</p>
        <table>
            <tr><th>Reading Skill</th><th>Correct</th><th>Accuracy</th><th>Status</th></tr>
            {''.join(rows)}
        </table>
        <h3>Strongest Reading Areas</h3>
        <div class='strength-box'>{esc(strength_text)}</div>
        <h3>Reading Areas Needing Attention</h3>
        <div class='need-box'>{esc(weakness_text)}</div>
        <h3>Recommended Next Practice</h3>
        <div class='teacher-action'>
            {('<ul>' + ''.join(f'<li>{esc(r)}</li>' for r in recs) + '</ul>') if recs else '<p>Continue balanced reading practice across the four comprehension skills.</p>'}
        </div>
        <p class='muted'><strong>Interpretation rule:</strong> 75–100% = Potential Strength; 50–74.9% = Intermediate; below 50% = Needs Attention. Results are assessment-specific and should be confirmed across additional tasks.</p>
    </div>
    """


def _student_priority_items(profile):
    items = []

    # Writing-derived categories
    for dimension in ["Grammar", "Syntax", "Vocabulary", "Writing Skills"]:
        for need in _student_dimension_needs(profile, dimension):
            level_score = 3 if need.get("level") == "Confirmed Need" else 2
            items.append({
                "dimension": dimension,
                "area": need.get("area", ""),
                "score": level_score,
                "count": need.get("count", 0),
                "action": need.get("action", ""),
            })

    # Reading priorities are category-level only
    comprehension = profile.get("comprehension", {})
    for area, values in comprehension.get("category_profile", {}).items():
        status = comprehension_category_status(values.get("correct", 0), values.get("total", 0))
        if status == "Needs Attention":
            items.append({
                "dimension": "Reading Comprehension",
                "area": area,
                "score": 4,
                "count": values.get("total", 0) - values.get("correct", 0),
                "action": guidance_for("Reading Comprehension", area).get("action", ""),
            })

    items.sort(key=lambda x: (x["score"], x["count"]), reverse=True)
    return items


def generate_student_report(profile):
    student_id = profile.get("student_id", "")
    comprehension = profile.get("comprehension", {})
    writing_words, writing_sentences = writing_sample_stats(profile)

    category_rows = []
    category_statuses = {
        "Grammar": _writing_dimension_status(profile, "Grammar"),
        "Syntax": _writing_dimension_status(profile, "Syntax"),
        "Vocabulary": _writing_dimension_status(profile, "Vocabulary"),
        "Writing Skills": _writing_dimension_status(profile, "Writing Skills"),
        "Reading Comprehension": _reading_overall_status(comprehension),
    }

    for dimension in ["Grammar", "Syntax", "Vocabulary", "Writing Skills", "Reading Comprehension"]:
        if dimension == "Reading Comprehension":
            finding = f"{comprehension.get('correct', 0)}/{comprehension.get('question_count', 0)} correct ({comprehension.get('accuracy', 0)}%)."
        else:
            needs = _student_dimension_needs(profile, dimension)
            if needs:
                finding = ", ".join(item.get("area", "") for item in needs[:3])
            else:
                finding = "No clear recurring weakness detected in the current sample."

        category_rows.append(
            f"<tr><td><strong>{esc(dimension)}</strong></td>"
            f"<td>{_simple_status_badge(category_statuses[dimension])}</td>"
            f"<td>{esc(finding)}</td></tr>"
        )

    priorities = _student_priority_items(profile)
    priority_html = ""
    if priorities:
        priority_html = "<ol>" + "".join(
            f"<li><strong>{esc(item['dimension'])} — {esc(item['area'])}</strong>"
            + (f"<br><span class='muted'>{esc(item['action'])}</span>" if item.get("action") else "")
            + "</li>"
            for item in priorities[:5]
        ) + "</ol>"
    else:
        priority_html = "<p>No immediate instructional priority was identified from the current sample.</p>"

    html_report = f"""
<!DOCTYPE html>
<html>
<head>
<meta charset="UTF-8">
<title>Student English Diagnostic Report</title>
{CSS}
</head>
<body>
<div class="container">

<div class="header">
    <h1>Student English Diagnostic Report</h1>
    <p><strong>Student ID:</strong> {esc(student_id)}</p>
    <p><strong>Writing sample:</strong> {writing_words} words, {writing_sentences} sentences</p>
    <p><strong>Reading assessment:</strong> {esc(comprehension.get('assessment_title', ''))}</p>
</div>

<div class="card blue">
    <h2>1. Student Diagnostic Overview</h2>
    <p>This report summarizes the student's current performance across the five diagnostic categories. Each category shows the current diagnostic status, observed evidence, areas needing attention, and recommended next practice.</p>
    <table>
        <tr><th>Diagnostic Category</th><th>Current Status</th><th>Main Finding</th></tr>
        {''.join(category_rows)}
    </table>
</div>

<div class="card orange">
    <h2>2. Individual Instructional Compass</h2>
    <p>The following areas are ordered by current instructional importance.</p>
    {priority_html}
</div>

{_render_student_dimension(profile, 'Grammar', '3. Grammar')}
{_render_student_dimension(profile, 'Syntax', '4. Syntax')}
{_render_vocabulary_dimension(profile)}
{_render_writing_skills_dimension(profile)}
{_render_reading_dimension(profile)}

{render_student_similarity(profile)}

<div class="card gray">
    <h2>9. Evidence and Interpretation Note</h2>
    <p>Findings describe evidence observed in the current writing sample and reading assessment. A detected need indicates an area that should receive instructional attention, while the absence of a detected problem does not automatically prove mastery. Reading classifications are based on the current four-question-per-skill assessment and should be confirmed across additional tasks.</p>
</div>

</div>
</body>
</html>
"""

    filename = f"student_{safe_filename(student_id)}_report.html"
    output_path = os.path.join(OUTPUT_FOLDER, filename)

    with open(output_path, "w", encoding="utf-8") as file:
        file.write(html_report)

    return output_path


# ============================================================
# CLASS AGGREGATION
# ============================================================

def aggregate_class(
    profiles,
    similarity_alerts
):

    total_students = len(
        profiles
    )

    confirmed_issue_students = defaultdict(
        set
    )

    preliminary_issue_students = defaultdict(
        set
    )

    demonstrated_strength_students = defaultdict(
        set
    )

    preliminary_positive_students = defaultdict(
        set
    )

    no_weakness_students = defaultdict(
        set
    )

    comprehension_scores = []

    for profile in profiles:

        student_id = str(
            profile["student_id"]
        )

        comprehension_scores.append(
            profile[
                "comprehension"
            ][
                "accuracy"
            ]
        )

        # ----------------------------------------------------
        # Demonstrated strengths
        # ----------------------------------------------------

        for strength in profile[
            "demonstrated_strengths"
        ]:

            key = (
                strength["dimension"],
                strength["area"]
            )

            demonstrated_strength_students[
                key
            ].add(
                student_id
            )

        # ----------------------------------------------------
        # Preliminary positive
        # ----------------------------------------------------

        for strength in profile[
            "preliminary_positive"
        ]:

            key = (
                strength["dimension"],
                strength["area"]
            )

            preliminary_positive_students[
                key
            ].add(
                student_id
            )

        # ----------------------------------------------------
        # No clear weakness
        # ----------------------------------------------------

        for item in profile[
            "no_clear_weakness"
        ]:

            key = (
                item["dimension"],
                item["area"]
            )

            no_weakness_students[
                key
            ].add(
                student_id
            )

        # ----------------------------------------------------
        # Needs
        # ----------------------------------------------------

        for need in profile[
            "needs"
        ]:

            # Extra safety:
            # completely remove Run-on Sentences
            # from class aggregation.
            if (
                need.get(
                    "dimension"
                ) == "Syntax"
                and
                need.get(
                    "area"
                ) == "Run-on Sentences"
            ):
                continue

            key = (
                need["dimension"],
                need["area"]
            )

            if (
                need["level"]
                ==
                "Confirmed Need"
            ):

                confirmed_issue_students[
                    key
                ].add(
                    student_id
                )

            else:

                preliminary_issue_students[
                    key
                ].add(
                    student_id
                )

    # ========================================================
    # HELPER
    # ========================================================

    def make_rows(source):

        rows = []

        for (
            dimension,
            area
        ), students in source.items():

            count = len(
                students
            )

            rows.append(
                {
                    "dimension":
                        dimension,

                    "area":
                        area,

                    "students":
                        sorted(
                            students
                        ),

                    "count":
                        count,

                    "percentage":
                        percentage(
                            count,
                            total_students
                        )
                }
            )

        rows.sort(
            key=lambda item:
                -item[
                    "percentage"
                ]
        )

        return rows

    # ========================================================
    # CONFIRMED ISSUES
    # ========================================================

    confirmed_issues = []

    for (
        dimension,
        area
    ), students in confirmed_issue_students.items():

        count = len(
            students
        )

        prevalence = percentage(
            count,
            total_students
        )

        if prevalence >= WHOLE_CLASS_THRESHOLD:

            delivery = (
                "Whole-class instruction"
            )

        elif prevalence >= SMALL_GROUP_THRESHOLD:

            delivery = (
                "Small-group / targeted instruction"
            )

        else:

            delivery = (
                "Individual / differentiated support"
            )

        confirmed_issues.append(
            {
                "dimension":
                    dimension,

                "area":
                    area,

                "students":
                    sorted(
                        students
                    ),

                "count":
                    count,

                "percentage":
                    prevalence,

                "delivery":
                    delivery
            }
        )

    confirmed_issues.sort(
        key=lambda item:
            -item[
                "percentage"
            ]
    )

    # ========================================================
    # PRELIMINARY ISSUES
    # ========================================================

    preliminary_issues = []

    for (
        dimension,
        area
    ), students in preliminary_issue_students.items():

        count = len(
            students
        )

        preliminary_issues.append(
            {
                "dimension":
                    dimension,

                "area":
                    area,

                "students":
                    sorted(
                        students
                    ),

                "count":
                    count,

                "percentage":
                    percentage(
                        count,
                        total_students
                    ),

                "delivery":
                    (
                        "Practice / monitor / reassess"
                    )
            }
        )

    preliminary_issues.sort(
        key=lambda item:
            -item[
                "percentage"
            ]
    )

    # ========================================================
    # COMPREHENSION
    # ========================================================

    if comprehension_scores:

        average_comprehension = round(
            sum(
                comprehension_scores
            )
            /
            len(
                comprehension_scores
            ),
            1
        )

        minimum_comprehension = min(
            comprehension_scores
        )

        maximum_comprehension = max(
            comprehension_scores
        )

    else:

        average_comprehension = 0.0
        minimum_comprehension = 0.0
        maximum_comprehension = 0.0

    return {
        "total_students":
            total_students,

        "confirmed_issues":
            confirmed_issues,

        "preliminary_issues":
            preliminary_issues,

        "demonstrated_strengths":
            make_rows(
                demonstrated_strength_students
            ),

        "preliminary_positive":
            make_rows(
                preliminary_positive_students
            ),

        "no_clear_weakness":
            make_rows(
                no_weakness_students
            ),

        "similarity_alerts":
            similarity_alerts,

        "average_comprehension":
            average_comprehension,

        "minimum_comprehension":
            minimum_comprehension,

        "maximum_comprehension":
            maximum_comprehension
    }


# ============================================================
# CLASS TABLE
# ============================================================

def class_status_table(
    items,
    total_students
):

    if not items:

        return (
            "<p>No items to report.</p>"
        )

    rows = ""

    for item in items:

        rows += f"""
        <tr>

        <td>
        {esc(item['dimension'])}
        </td>

        <td>
        {esc(item['area'])}
        </td>

        <td>

        {item['count']}
        of
        {total_students}

        </td>

        <td>

        {item['percentage']:.1f}%

        </td>

        <td>

        {esc(', '.join(item['students']))}

        </td>

        </tr>
        """

    return f"""
    <table>

    <tr>

    <th>
    Dimension
    </th>

    <th>
    Area
    </th>

    <th>
    Students
    </th>

    <th>
    Class %
    </th>

    <th>
    Student IDs
    </th>

    </tr>

    {rows}

    </table>
    """


# ============================================================
# CLASS NEED
# ============================================================

def render_class_need(
    issue,
    confirmed
):

    # Defensive exclusion
    if (
        issue["dimension"] == "Syntax"
        and
        issue["area"] == "Run-on Sentences"
    ):
        return ""

    guidance = guidance_for(
        issue["dimension"],
        issue["area"]
    )

    if confirmed:

        status = "Confirmed Need"

        interpretation = (
            f"{issue['count']} student(s) "
            f"({issue['percentage']:.1f}% of the class) "
            f"show this confirmed recurring pattern."
        )

    else:

        if issue["dimension"] == "Reading Comprehension":

            status = "Needs Attention"

            interpretation = (
                f"{issue['count']} student(s) "
                f"({issue['percentage']:.1f}% of the class) "
                f"meet the current assessment's category-level "
                f"Needs Attention criterion in this area. "
                f"These results remain assessment-specific and "
                f"should be checked across additional reading tasks."
            )

        else:

            status = "Preliminary Need"

            interpretation = (
                f"{issue['count']} student(s) "
                f"({issue['percentage']:.1f}% of the class) "
                f"show a preliminary signal in this area. "
                f"Additional evidence is required before treating "
                f"it as a stable class-wide weakness."
            )

    return f"""
    <div class="need-box">

    {badge(status)}

    <h3>

    {esc(issue['dimension'])}:
    {esc(issue['area'])}

    </h3>

    <p>

    <strong>
    Students affected:
    </strong>

    {esc(', '.join(issue['students']))}

    </p>

    <p>

    <strong>
    What the class evidence shows:
    </strong>

    {esc(interpretation)}

    </p>

    <p>

    <strong>
    What these students need:
    </strong>

    {esc(guidance['need'])}

    </p>

    <div class="teacher-action">

    <strong>
    Teacher direction:
    </strong>

    {esc(guidance['action'])}

    {
        ''
        if confirmed
        else
        ' Reassess this area before making a strong instructional conclusion.'
    }

    </div>

    </div>
    """


# ============================================================
# CLASS SIMILARITY
# ============================================================

def render_class_similarity(alerts):

    if not alerts:

        return """
        <div class="card purple">

        <h2>
        9. Writing Similarity Review
        </h2>

        <p>
        No essay pair exceeded the current
        similarity-review threshold.
        </p>

        </div>
        """

    rows = ""

    sorted_alerts = sorted(
        alerts,
        key=lambda item:
            item["score"],
        reverse=True
    )

    for alert in sorted_alerts:

        rows += f"""
        <tr>

        <td>
        {esc(alert['student_a'])}
        </td>

        <td>
        {esc(alert['student_b'])}
        </td>

        <td>

        {alert['percentage']:.1f}%

        </td>

        <td>

        {esc(alert['level'])}

        </td>

        <td>

        Manual review required.
        Similarity alone does not prove cheating.

        </td>

        </tr>
        """

    return f"""
    <div class="card purple">

    <h2>
    9. Potential Shared Work / Writing Similarity Review
    </h2>

    <p>

    The following essay pairs exceeded the prototype
    similarity threshold.

    These are <strong>review flags only</strong>.

    They do not establish plagiarism, unauthorized
    collaboration, or cheating.

    </p>

    <table>

    <tr>

    <th>
    Student A
    </th>

    <th>
    Student B
    </th>

    <th>
    Similarity
    </th>

    <th>
    Flag
    </th>

    <th>
    Teacher Direction
    </th>

    </tr>

    {rows}

    </table>

    <p class="muted">

    Before making an academic-integrity decision,
    review assignment prompts, permitted collaboration,
    drafts, common templates, source material, and the
    original submissions.

    </p>

    </div>
    """


# ============================================================
# CLASS REPORT
# ============================================================

def _class_dimension_student_sets(profiles):
    dimensions = [
        "Grammar",
        "Syntax",
        "Vocabulary",
        "Writing Skills",
        "Reading Comprehension",
    ]

    result = {dimension: set() for dimension in dimensions}
    area_students = {dimension: defaultdict(set) for dimension in dimensions}

    for profile in profiles:
        student_id = str(profile.get("student_id", ""))

        # Writing-based diagnostic needs
        for need in profile.get("needs", []):
            dimension = need.get("dimension")
            area = need.get("area")

            if dimension not in result:
                continue

            if dimension == "Syntax" and area == "Run-on Sentences":
                continue

            if dimension == "Reading Comprehension":
                # Reading is handled below using mutually exclusive category status.
                continue

            if need.get("level") in {"Confirmed Need", "Preliminary Need", "Needs Attention"}:
                result[dimension].add(student_id)
                area_students[dimension][area].add(student_id)

        # Reading needs are based strictly on category percentage.
        comprehension = profile.get("comprehension", {})
        for area, values in comprehension.get("category_profile", {}).items():
            status = comprehension_category_status(
                values.get("correct", 0),
                values.get("total", 0)
            )
            if status == "Needs Attention":
                result["Reading Comprehension"].add(student_id)
                area_students["Reading Comprehension"][area].add(student_id)

    return result, area_students


def _class_priority_label(percent):
    if percent >= WHOLE_CLASS_THRESHOLD:
        return "Immediate Attention"
    if percent >= SMALL_GROUP_THRESHOLD:
        return "High Priority"
    if percent > 0:
        return "Targeted Support"
    return "Monitor"


def _class_priority_badge(label):
    css_map = {
        "Immediate Attention": "confirmed-need",
        "High Priority": "preliminary-need",
        "Targeted Support": "preliminary-positive",
        "Monitor": "no-weakness",
    }
    css = css_map.get(label, "no-weakness")
    return f"<span class='badge {css}'>{esc(label)}</span>"


def _class_dimension_summary(profiles, dimension, affected_students, area_students):
    total = len(profiles)
    affected = len(affected_students)
    pct = percentage(affected, total)
    label = _class_priority_label(pct)

    sorted_areas = sorted(
        area_students.items(),
        key=lambda item: len(item[1]),
        reverse=True
    )

    top_area = sorted_areas[0][0] if sorted_areas else "No class-wide weakness detected"

    need_instances = sum(
        len(students)
        for students in area_students.values()
    )

    return {
        "dimension": dimension,
        "affected": affected,
        "total": total,
        "percentage": pct,
        "priority": label,
        "top_area": top_area,
        "areas": sorted_areas,
        "need_instances": need_instances,
    }


def _render_class_dimension_detail(summary):
    dimension = summary["dimension"]
    rows = []

    for area, students in summary["areas"]:
        student_list = sorted(students)
        count = len(student_list)
        pct = percentage(count, summary["total"])
        guidance = guidance_for(dimension, area)
        rows.append(
            f"""
            <tr>
                <td>{esc(area)}</td>
                <td>{count} of {summary['total']} ({pct}%)</td>
                <td>{esc(', '.join(student_list))}</td>
                <td>{esc(guidance.get('action', ''))}</td>
            </tr>
            """
        )

    if not rows:
        rows.append(
            "<tr><td colspan='4'>No student currently meets the Needs Attention criterion in this category.</td></tr>"
        )

    interpretation = (
        f"{summary['affected']} of {summary['total']} students ({summary['percentage']}%) "
        f"currently require support in {dimension}."
        if summary["affected"]
        else
        f"No class-wide need is currently identified in {dimension}. Continue monitoring this category."
    )

    return f"""
    <div class='card blue'>
        <h2>{esc(dimension)}</h2>
        <p><strong>Category priority:</strong> {_class_priority_badge(summary['priority'])}</p>
        <p><strong>Class interpretation:</strong> {esc(interpretation)}</p>
        <table>
            <tr>
                <th>Specific Area</th>
                <th>Students Needing Support</th>
                <th>Student IDs</th>
                <th>Recommended Teacher Action</th>
            </tr>
            {''.join(rows)}
        </table>
    </div>
    """


def _render_reading_class_matrix(profiles):
    reading_areas = [
        "Detail / Explicit Information",
        "Main Idea",
        "Inference",
        "Vocabulary in Context",
    ]

    rows = []

    for profile in profiles:
        cells = [
            f"<td><strong>{esc(profile.get('student_id', ''))}</strong></td>"
        ]

        category_profile = (
            profile.get("comprehension", {})
            .get("category_profile", {})
        )

        for area in reading_areas:
            values = category_profile.get(area, {})
            correct = values.get("correct", 0)
            total = values.get("total", 0)
            accuracy = values.get("accuracy", 0)

            status = comprehension_category_status(
                correct,
                total
            )

            cells.append(
                f"<td>{correct}/{total} ({accuracy}%)"
                f"<br>{_simple_status_badge(status)}</td>"
            )

        rows.append(
            "<tr>" + "".join(cells) + "</tr>"
        )

    summary_records = []

    for area in reading_areas:
        student_accuracies = []
        needs_students = []

        for profile in profiles:
            values = (
                profile.get("comprehension", {})
                .get("category_profile", {})
                .get(area, {})
            )

            correct = values.get("correct", 0)
            total = values.get("total", 0)

            if total <= 0:
                continue

            student_accuracy = (
                correct / total * 100
            )

            student_accuracies.append(
                student_accuracy
            )

            if comprehension_category_status(
                correct,
                total
            ) == "Needs Attention":
                needs_students.append(
                    str(
                        profile.get(
                            "student_id",
                            ""
                        )
                    )
                )

        average_accuracy = (
            round(
                sum(student_accuracies)
                /
                len(student_accuracies),
                1
            )
            if student_accuracies
            else 0.0
        )

        need_pct = percentage(
            len(needs_students),
            len(profiles)
        )

        summary_records.append(
            {
                "area": area,
                "average_accuracy": average_accuracy,
                "needs_students": needs_students,
                "need_pct": need_pct,
            }
        )

    summary_records.sort(
        key=lambda item: (
            item["need_pct"],
            -item["average_accuracy"]
        ),
        reverse=True
    )

    class_rows = []

    for record in summary_records:
        students = record[
            "needs_students"
        ]

        class_rows.append(
            f"<tr>"
            f"<td>{esc(record['area'])}</td>"
            f"<td>{record['average_accuracy']}%</td>"
            f"<td>{len(students)} of {len(profiles)}</td>"
            f"<td>{record['need_pct']}%</td>"
            f"<td>{esc(', '.join(students) if students else 'None')}</td>"
            f"</tr>"
        )

    return f"""
    <div class='card purple'>
        <h2>Reading Comprehension Class Profile</h2>

        <p>
        The matrix below shows each student's performance in the
        four reading skills using the same classification rule
        applied in the individual report.
        </p>

        <table>
            <tr>
                <th>Student</th>
                <th>Detail / Explicit Information</th>
                <th>Main Idea</th>
                <th>Inference</th>
                <th>Vocabulary in Context</th>
            </tr>

            {''.join(rows)}
        </table>

        <h3>Class Reading Summary</h3>

        <p class='muted'>
        Average Student Accuracy summarizes performance in each skill.
        Need % shows the percentage of students whose individual score
        in that skill is below 50%. Need % is the more important value
        for instructional planning.
        </p>

        <table>
            <tr>
                <th>Reading Skill</th>
                <th>Average Student Accuracy</th>
                <th>Students Needing Attention</th>
                <th>Need %</th>
                <th>Student IDs</th>
            </tr>

            {''.join(class_rows)}
        </table>
    </div>
    """

def _render_student_support_groups(profiles):
    rows = []

    for profile in profiles:
        priority_items = _student_priority_items(profile)
        if priority_items:
            areas = [f"{item['dimension']} — {item['area']}" for item in priority_items[:3]]
            focus = priority_items[0].get("action", "")
        else:
            areas = ["No immediate priority identified"]
            focus = "Continue normal instruction and monitor performance across future tasks."

        rows.append(
            f"<tr><td>{esc(profile.get('student_id', ''))}</td>"
            f"<td>{esc('; '.join(areas))}</td><td>{esc(focus)}</td></tr>"
        )

    return f"""
    <div class='card orange'>
        <h2>Student Support Map</h2>
        <p>This table helps the teacher identify which students need targeted follow-up and the most useful first step.</p>
        <table>
            <tr><th>Student</th><th>Main Areas Needing Attention</th><th>Suggested First Focus</th></tr>
            {''.join(rows)}
        </table>
    </div>
    """


def _render_class_strengths(profiles):
    total = len(profiles)

    # ========================================================
    # TRUE POSITIVE EVIDENCE
    # ========================================================

    strength_rows = []

    for area in [
        "Detail / Explicit Information",
        "Main Idea",
        "Inference",
        "Vocabulary in Context",
    ]:
        students = []

        for profile in profiles:
            values = (
                profile.get("comprehension", {})
                .get("category_profile", {})
                .get(area, {})
            )

            if comprehension_category_status(
                values.get("correct", 0),
                values.get("total", 0)
            ) == "Potential Strength":
                students.append(
                    str(
                        profile.get(
                            "student_id",
                            ""
                        )
                    )
                )

        if students:
            strength_rows.append(
                f"<tr>"
                f"<td>Reading Comprehension</td>"
                f"<td>{esc(area)}</td>"
                f"<td>{len(students)} of {total}</td>"
                f"<td>{percentage(len(students), total)}%</td>"
                f"<td>{esc(', '.join(students))}</td>"
                f"</tr>"
            )

    if strength_rows:
        strengths_card = f"""
        <div class='card green'>
            <h2>Class Strengths Supported by Positive Evidence</h2>

            <p>
            These findings are based on affirmative performance
            evidence, not simply on the absence of detected errors.
            </p>

            <table>
                <tr>
                    <th>Category</th>
                    <th>Area</th>
                    <th>Students</th>
                    <th>Class %</th>
                    <th>Student IDs</th>
                </tr>

                {''.join(strength_rows)}
            </table>
        </div>
        """
    else:
        strengths_card = """
        <div class='card green'>
            <h2>Class Strengths Supported by Positive Evidence</h2>

            <p>
            No class strength currently meets the prototype's
            affirmative-evidence threshold.
            </p>
        </div>
        """

    # ========================================================
    # NO RECURRING CONCERN / MONITORING EVIDENCE
    # ========================================================

    no_issue_counts = defaultdict(set)

    for profile in profiles:
        sid = str(
            profile.get(
                "student_id",
                ""
            )
        )

        for item in profile.get(
            "no_clear_weakness",
            []
        ):
            dimension = item.get(
                "dimension"
            )

            area = item.get(
                "area"
            )

            if dimension in {
                "Grammar",
                "Syntax",
                "Vocabulary",
                "Writing Skills",
            }:
                no_issue_counts[
                    (
                        dimension,
                        area
                    )
                ].add(
                    sid
                )

    monitor_rows = []

    for (
        dimension,
        area
    ), students in sorted(
        no_issue_counts.items()
    ):
        monitor_rows.append(
            f"<tr>"
            f"<td>{esc(dimension)}</td>"
            f"<td>{esc(area)}</td>"
            f"<td>{len(students)} of {total}</td>"
            f"<td>{percentage(len(students), total)}%</td>"
            f"<td>{esc(', '.join(sorted(students)))}</td>"
            f"</tr>"
        )

    if monitor_rows:
        monitor_card = f"""
        <div class='card gray'>
            <h2>Areas With No Recurring Concern Detected</h2>

            <p>
            These areas were not flagged as recurring weaknesses
            in the current samples. They are monitoring results
            and should not be interpreted as demonstrated mastery.
            </p>

            <table>
                <tr>
                    <th>Category</th>
                    <th>Area</th>
                    <th>Students</th>
                    <th>Class %</th>
                    <th>Student IDs</th>
                </tr>

                {''.join(monitor_rows)}
            </table>
        </div>
        """
    else:
        monitor_card = ""

    return (
        strengths_card
        +
        monitor_card
    )

def generate_class_report(profiles, similarity_alerts):
    total_students = len(profiles)
    dimension_students, area_students = _class_dimension_student_sets(profiles)

    summaries = []
    for dimension in [
        "Grammar",
        "Syntax",
        "Vocabulary",
        "Writing Skills",
        "Reading Comprehension",
    ]:
        summaries.append(
            _class_dimension_summary(
                profiles,
                dimension,
                dimension_students[dimension],
                area_students[dimension]
            )
        )

    summaries.sort(
        key=lambda item: (
            item["percentage"],
            item["need_instances"],
            item["affected"]
        ),
        reverse=True
    )

    compass_rows = []
    teaching_order = []

    for rank, summary in enumerate(summaries, start=1):
        compass_rows.append(
            f"<tr><td><strong>{rank}</strong></td><td><strong>{esc(summary['dimension'])}</strong></td>"
            f"<td>{summary['affected']} of {summary['total']}</td>"
            f"<td>{summary['percentage']}%</td>"
            f"<td>{_class_priority_badge(summary['priority'])}</td>"
            f"<td>{esc(summary['top_area'])}</td></tr>"
        )

        if summary["affected"]:
            action = guidance_for(summary["dimension"], summary["top_area"]).get("action", "")
            teaching_order.append(
                f"<li><strong>{esc(summary['dimension'])} — {esc(summary['top_area'])}</strong>"
                f"<br><span class='muted'>{esc(action)}</span></li>"
            )

    detail_sections = "".join(_render_class_dimension_detail(summary) for summary in summaries)

    reading_accuracies = [
        profile.get("comprehension", {}).get("accuracy", 0)
        for profile in profiles
    ]
    reading_average = round(sum(reading_accuracies) / len(reading_accuracies), 1) if reading_accuracies else 0

    html_report = f"""
<!DOCTYPE html>
<html>
<head>
<meta charset="UTF-8">
<title>Class Teacher Compass</title>
{CSS}
</head>
<body>
<div class="container">

<div class="header">
    <h1>Class Teacher Compass</h1>
    <p><strong>Students analyzed:</strong> {total_students}</p>
    <p><strong>Average overall reading-assessment score:</strong> {reading_average}%</p>
</div>

<div class="card blue">
    <h2>1. Five-Category Class Compass</h2>
    <p>The five diagnostic categories are ranked by the percentage of students who currently require support. The percentage is the share of students affected, not a test score.</p>
    <table>
        <tr><th>Priority</th><th>Diagnostic Category</th><th>Students Requiring Attention</th><th>Class %</th><th>Priority Level</th><th>Most Common Need</th></tr>
        {''.join(compass_rows)}
    </table>
    <p class='muted'><strong>Priority rule:</strong> {WHOLE_CLASS_THRESHOLD}% or more = Immediate Attention; {SMALL_GROUP_THRESHOLD}% to below {WHOLE_CLASS_THRESHOLD}% = High Priority; below {SMALL_GROUP_THRESHOLD}% with at least one affected student = Targeted Support; 0% = Monitor. If two categories affect the same percentage of students, the category with more student-by-subskill need instances is ranked first.</p>
</div>

<div class="card red">
    <h2>2. Recommended Teaching Order</h2>
    <p>Start with the highest-ranked category and its most common subskill, then move down the list as class needs decrease.</p>
    {('<ol>' + ''.join(teaching_order) + '</ol>') if teaching_order else '<p>No immediate class-wide instructional priority was identified.</p>'}
</div>

{detail_sections}

{_render_reading_class_matrix(profiles)}

{_render_student_support_groups(profiles)}

{_render_class_strengths(profiles)}

{render_class_similarity(similarity_alerts)}

<div class="card gray">
    <h2>Evidence and Interpretation Note</h2>
    <p>The Class Teacher Compass ranks categories according to how many students currently show an instructional need. Writing-based findings come from repeated or retained diagnostic evidence in the submitted essays. Reading findings use the four-question-per-skill classification rule: 75–100% = Potential Strength, 50–74.9% = Intermediate, and below 50% = Needs Attention. These results are intended to guide instructional planning and should be confirmed across additional student work.</p>
</div>

</div>
</body>
</html>
"""

    output_path = os.path.join(OUTPUT_FOLDER, "class_diagnostic_report.html")
    with open(output_path, "w", encoding="utf-8") as file:
        file.write(html_report)

    return output_path


# ============================================================
# MAIN
# ============================================================

def main():

    print()

    print(
        "=" * 72
    )

    print(
        "MULTI-STUDENT ENGLISH DIAGNOSTIC"
    )

    print(
        "REPORT ENGINE V6"
    )

    print(
        "=" * 72
    )

    # ========================================================
    # LOAD STUDENT ESSAYS FROM WORD FILES
    # ========================================================

    print()
    print(
        f"Loading student essays from: "
        f"{STUDENT_ESSAY_FOLDER}"
    )

    students = (
        load_student_essays()
    )

    if not students:

        print()
        print(
            "No student .docx essays were found."
        )
        print(
            f"Place the student Word files in the "
            f"'{STUDENT_ESSAY_FOLDER}' folder and run "
            f"the program again."
        )

        return

    number_of_students = len(
        students
    )

    print()
    print(
        f"Student files found: "
        f"{number_of_students}"
    )

    print()

    for student in students:

        print(
            f"  {student['student_id']} "
            f"<- "
            f"{Path(student['source_file']).name}"
        )

    profiles = []

    # ========================================================
    # ANALYZE ALL STUDENTS
    # ========================================================

    for index, student in enumerate(
        students,
        start=1
    ):

        student_id = student[
            "student_id"
        ]

        essay = student[
            "essay"
        ]

        print()

        print(
            "=" * 72
        )

        print(
            f"STUDENT {index} "
            f"OF {number_of_students}"
        )

        print(
            "=" * 72
        )

        print()
        print(
            f"Student ID: "
            f"{student_id}"
        )

        print(
            f"Essay file: "
            f"{Path(student['source_file']).name}"
        )

        # ====================================================
        # WRITING ANALYSIS
        # ====================================================

        print()

        print(
            "Analyzing writing sample..."
        )

        print(
            "[1/4] Grammar..."
        )

        grammar = analyze_grammar(
            essay
        )

        print(
            "[2/4] Syntax..."
        )

        syntax = analyze_syntax(
            essay
        )

        print(
            "[3/4] Vocabulary..."
        )

        vocabulary = analyze_vocabulary(
            essay
        )

        print(
            "[4/4] Writing Skills..."
        )

        writing = analyze_writing(
            essay
        )

        # ----------------------------------------------------
        # PARAGRAPH-PRESERVATION CHECK
        # ----------------------------------------------------
        # The Word document paragraphs are preserved and passed
        # to writing_analyzer.py as blank-line-separated blocks.

        organization_check = writing.get(
            "organization",
            {}
        )

        print()
        print(
            "Writing structure detected:"
        )
        print(
            f"  Paragraphs: "
            f"{organization_check.get('paragraph_count', 0)}"
        )
        print(
            f"  Sentences: "
            f"{organization_check.get('total_sentences', 0)}"
        )

        if (
            organization_check.get(
                "paragraph_count",
                0
            ) == 1

            and

            organization_check.get(
                "total_sentences",
                0
            ) >= 8
        ):

            print(
                "  NOTE: This Word file contains one detected "
                "paragraph with eight or more sentences. "
                "The paragraph-organization rule may therefore "
                "flag this writing sample."
            )

        print()

        print(
            "Writing analysis complete."
        )

        # ====================================================
        # COMPREHENSION
        # ====================================================
        #
        # Essay entry is now automatic from Word files.
        # Reading-comprehension answers continue to be entered
        # for each student using the existing assessment flow.

        print()
        print(
            f"Reading comprehension for Student "
            f"{student_id}"
        )

        comprehension = (
            collect_comprehension()
        )

        # ====================================================
        # PROFILE
        # ====================================================

        profile = build_student_profile(
            student_id,
            essay,
            grammar,
            syntax,
            vocabulary,
            writing,
            comprehension
        )

        profiles.append(
            profile
        )

    # ========================================================
    # STOP IF NOTHING WAS ANALYZED
    # ========================================================

    if not profiles:

        print()

        print(
            "No students were analyzed."
        )

        return

    # ========================================================
    # ESSAY SIMILARITY
    # ========================================================

    print()

    print(
        "Comparing student essays for unusual similarity..."
    )

    similarity_alerts = (
        detect_similar_essays(
            profiles
        )
    )

    # ========================================================
    # INDIVIDUAL REPORTS
    # ========================================================

    for profile in profiles:

        report = (
            generate_student_report(
                profile
            )
        )

        print()

        print(
            f"Student "
            f"{profile['student_id']} "
            f"report:"
        )

        print(
            report
        )

    # ========================================================
    # CLASS REPORT
    # ========================================================

    class_report = (
        generate_class_report(
            profiles,
            similarity_alerts
        )
    )

    # ========================================================
    # COMPLETE
    # ========================================================

    print()

    print(
        "=" * 72
    )

    print(
        "MULTI-STUDENT DIAGNOSTIC COMPLETE"
    )

    print(
        "=" * 72
    )

    print()

    print(
        f"Students analyzed: "
        f"{len(profiles)}"
    )

    print()

    print(
        f"Similarity review flags: "
        f"{len(similarity_alerts)}"
    )

    print()

    print(
        "All reports are saved in:"
    )

    print(
        OUTPUT_FOLDER
    )

    print()

    print(
        "Class report:"
    )

    print(
        class_report
    )

    print()

    print(
        "Open the class report with:"
    )

    print(
        f"start "
        f"{class_report}"
    )


# ============================================================
# START PROGRAM
# ============================================================

if __name__ == "__main__":

    main()

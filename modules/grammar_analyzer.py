import re
import spacy
import errant

from collections import Counter, defaultdict

from transformers import (
    T5ForConditionalGeneration,
    T5Tokenizer
)


# ======================================================
# MODEL SETTINGS
# ======================================================

MODEL_NAME = "Unbabel/gec-t5_small"


# ======================================================
# LOAD MODELS
# ======================================================

print("Loading Grammar Analyzer...")

nlp = spacy.load(
    "en_core_web_sm"
)

model = T5ForConditionalGeneration.from_pretrained(
    MODEL_NAME
)

tokenizer = T5Tokenizer.from_pretrained(
    MODEL_NAME
)

annotator = errant.load(
    "en"
)

print("Grammar Analyzer ready.")


# ======================================================
# NORMALIZE TEXT
# ======================================================

def normalize_text(text):

    return (
        text
        .replace("´", "'")
        .replace("’", "'")
        .replace("‘", "'")
        .replace("`", "'")
    )


# ======================================================
# GEC-T5 CORRECTION
# ======================================================

def correct_sentence(sentence):

    sentence = normalize_text(
        sentence
    )

    inputs = tokenizer(
        "gec: " + sentence,
        return_tensors="pt",
        truncation=True,
        max_length=256
    )

    outputs = model.generate(
        input_ids=
            inputs.input_ids,

        attention_mask=
            inputs.attention_mask,

        max_length=256,

        num_beams=5,

        early_stopping=True
    )

    corrected = tokenizer.decode(
        outputs[0],
        skip_special_tokens=True
    )

    return corrected


# ======================================================
# CLEAN EDIT TEXT
# ======================================================

def clean_edit_text(text):

    text = text.strip()

    if not text:

        return "[missing word]"

    return text


# ======================================================
# CONTEXTUAL CATEGORY FALLBACK
#
# ERRANT sometimes labels clear adjective/adverb/pronoun
# corrections with broad tags such as R:MORPH, R:OTHER,
# R:NOUN, or R:VERB:FORM.  This helper uses the corrected
# sentence only as secondary evidence for those ambiguous
# replacement types.  If the evidence is not clear, the
# normal ERRANT mapping remains in control.
# ======================================================

def infer_contextual_category(
    errant_type,
    original,
    correction,
    corrected_sentence
):

    if not corrected_sentence:
        return None

    # Only use the fallback for replacement edits whose
    # ERRANT label can be linguistically ambiguous.
    ambiguous_types = {
        "R:MORPH",
        "R:OTHER",
        "R:NOUN",
        "R:VERB:FORM"
    }

    if errant_type not in ambiguous_types:
        return None

    original_clean = re.sub(
        r"^[^A-Za-z']+|[^A-Za-z']+$",
        "",
        normalize_text(original).strip()
    ).lower()

    correction_clean = re.sub(
        r"^[^A-Za-z']+|[^A-Za-z']+$",
        "",
        normalize_text(correction).strip()
    ).lower()

    # Keep the fallback conservative: it is intended for
    # single-word replacement edits, not phrase rewrites.
    if (
        not original_clean
        or not correction_clean
        or " " in original_clean
        or " " in correction_clean
    ):
        return None

    # Pronoun-form replacements can occasionally arrive as
    # R:OTHER rather than R:PRON.
    pronoun_forms = {
        "i", "me", "my", "mine", "myself",
        "we", "us", "our", "ours", "ourselves",
        "you", "your", "yours", "yourself", "yourselves",
        "he", "him", "his", "himself",
        "she", "her", "hers", "herself",
        "it", "its", "itself",
        "they", "them", "their", "theirs", "themselves"
    }

    if (
        original_clean in pronoun_forms
        and correction_clean in pronoun_forms
    ):
        return (
            "Pronouns",
            "Pronoun Form or Usage Error"
        )

    corrected_doc = nlp(
        normalize_text(corrected_sentence)
    )

    matched_tokens = [
        token
        for token in corrected_doc
        if token.text.lower() == correction_clean
    ]

    # If the corrected word occurs more than once, avoid
    # guessing which occurrence corresponds to the edit.
    if len(matched_tokens) != 1:
        return None

    token = matched_tokens[0]

    if token.pos_ == "ADJ":
        return (
            "Adjectives",
            "Adjective Form or Usage Error"
        )

    # Participial-adjective fallback. spaCy can tag words such as
    # "surprised" and "bored" as VERB/VBN even when they function
    # adjectivally. Keep this conservative and require clear context.
    if token.tag_ in {"VBN", "VBG"}:
        be_forms = {
            "am", "is", "are", "was", "were",
            "be", "been", "being"
        }

        previous_tokens = {
            t.text.lower()
            for t in corrected_doc[max(0, token.i - 2):token.i]
        }

        # Subject complement after BE: "Sarah was surprised."
        if previous_tokens.intersection(be_forms):
            return (
                "Adjectives",
                "Adjective Form or Usage Error"
            )

        object_complement_verbs = {
            "make", "makes", "made",
            "keep", "keeps", "kept",
            "find", "finds", "found"
        }

        earlier_tokens = {
            t.text.lower()
            for t in corrected_doc[max(0, token.i - 5):token.i]
        }

        # Object complement: "The lecture made the students bored."
        if earlier_tokens.intersection(object_complement_verbs):
            return (
                "Adjectives",
                "Adjective Form or Usage Error"
            )

    if token.pos_ == "ADV":
        return (
            "Adverbs",
            "Adverb Form or Usage Error"
        )

    return None


# ======================================================
# FRIENDLY GRAMMAR CATEGORY
# ======================================================

def map_errant_category(
    errant_type,
    original,
    correction,
    corrected_sentence=None
):

    original_lower = normalize_text(
        original
    ).lower()

    correction_lower = normalize_text(
        correction
    ).lower()


    # ==================================================
    # SPELLING
    # ==================================================

    if errant_type == "R:SPELL":

        return (
            "Spelling / Orthography",
            "Spelling Error"
        )


    # ==================================================
    # ARTICLES / DETERMINERS
    # ==================================================

    if (
        "DET" in errant_type
        or errant_type in {
            "M:DET",
            "U:DET",
            "R:DET"
        }
    ):

        return (
            "Articles / Determiners",
            "Article or Determiner Error"
        )


    # ==================================================
    # PREPOSITIONS
    # ==================================================

    if (
        "PREP" in errant_type
        or errant_type in {
            "M:PREP",
            "U:PREP",
            "R:PREP"
        }
    ):

        if errant_type.startswith(
            "M:"
        ):

            issue = (
                "Missing Preposition"
            )

        elif errant_type.startswith(
            "U:"
        ):

            issue = (
                "Unnecessary Preposition"
            )

        else:

            issue = (
                "Incorrect Preposition or Connector Use"
            )

        return (
            "Prepositions",
            issue
        )


    # ==================================================
    # SUBJECT-VERB AGREEMENT
    # ==================================================

    if (
        "SVA" in errant_type
        or "VERB:SVA" in errant_type
    ):

        return (
            "Subject-Verb Agreement",
            "Subject-Verb Agreement Error"
        )


    # ==================================================
    # VERB TENSE
    # ==================================================

    if (
        "VERB:TENSE"
        in errant_type
    ):

        return (
            "Verb Tense",
            "Verb Tense Error"
        )


    # ==================================================
    # CONTEXTUAL FALLBACK FOR AMBIGUOUS REPLACEMENTS
    # ==================================================

    contextual = infer_contextual_category(
        errant_type,
        original,
        correction,
        corrected_sentence
    )

    if contextual is not None:
        return contextual


    # ==================================================
    # VERB FORM
    # ==================================================

    if (
        "VERB:FORM"
        in errant_type
        or "VERB" in errant_type
    ):

        return (
            "Verb Form",
            "Verb Form or Verb Usage Error"
        )


    # ==================================================
    # NOUN NUMBER
    # ==================================================

    if (
        "NOUN:NUM"
        in errant_type
    ):

        return (
            "Singular / Plural Nouns",
            "Singular or Plural Noun Error"
        )


    # ==================================================
    # NOUN
    # ==================================================

    if errant_type == "R:NOUN":

        return (
            "Teacher Review",
            "Possible Noun or Word-Choice Issue"
        )


    # ==================================================
    # PRONOUNS
    # ==================================================

    if "PRON" in errant_type:

        return (
            "Pronouns",
            "Pronoun Error"
        )


    # ==================================================
    # ADJECTIVES
    # ==================================================

    if "ADJ" in errant_type:

        return (
            "Adjectives",
            "Adjective Form or Usage Error"
        )


    # ==================================================
    # ADVERBS
    # ==================================================

    if "ADV" in errant_type:

        return (
            "Adverbs",
            "Adverb Form or Usage Error"
        )


    # ==================================================
    # CONJUNCTION / CONNECTOR
    # ==================================================

    if (
        "CONJ" in errant_type
        or "CONTR" in errant_type
    ):

        return (
            "Connectors / Conjunctions",
            "Connector or Conjunction Error"
        )


    # ==================================================
    # PUNCTUATION
    # ==================================================

    if "PUNCT" in errant_type:

        return (
            "Filtered / Non-Substantive",
            "Punctuation-Only Correction"
        )


    # ==================================================
    # ORTHOGRAPHIC / CASE
    # ==================================================

    if (
        "ORTH" in errant_type
        or "CASE" in errant_type
    ):

        return (
            "Spelling / Orthography",
            "Orthographic or Capitalization Error"
        )


    # ==================================================
    # INSERTION / DELETION OF FUNCTION WORDS
    #
    # These often correspond to grammar.
    # ==================================================

    if errant_type.startswith(
        "M:"
    ):

        return (
            "Other Grammar",
            "Possible Missing Grammar Element"
        )


    if errant_type.startswith(
        "U:"
    ):

        return (
            "Other Grammar",
            "Possible Unnecessary Grammar Element"
        )


    # ==================================================
    # SPECIAL PREPOSITION / CONNECTOR HEURISTICS
    #
    # Helps preserve behavior from your final
    # Grammar validation.
    # ==================================================

    connector_words = {
        "although",
        "despite",
        "because",
        "however",
        "though",
        "while",
        "since"
    }

    if (
        original_lower in connector_words
        or correction_lower in connector_words
    ):

        return (
            "Prepositions",
            "Incorrect Preposition or Connector Use"
        )


    # ==================================================
    # EVERYTHING ELSE
    # ==================================================

    return (
        "Teacher Review",
        "Other Language Correction"
    )


# ======================================================
# ANALYZE ONE SENTENCE
# ======================================================

def analyze_sentence(
    sentence
):

    normalized_sentence = normalize_text(
        sentence
    )

    corrected = correct_sentence(
        normalized_sentence
    )

    original_doc = annotator.parse(
        normalized_sentence
    )

    corrected_doc = annotator.parse(
        corrected
    )

    edits = annotator.annotate(
        original_doc,
        corrected_doc
    )

    results = []

    for edit in edits:

        original = edit.o_str

        correction = edit.c_str

        category, issue_name = (
            map_errant_category(
                edit.type,
                original,
                correction,
                corrected
            )
        )

        results.append(
            {
                "sentence":
                    normalized_sentence,

                "corrected_sentence":
                    corrected,

                "original":
                    clean_edit_text(
                        original
                    ),

                "correction":
                    (
                        clean_edit_text(
                            correction
                        )
                        if correction.strip()
                        else "[remove]"
                    ),

                "errant_type":
                    edit.type,

                "category":
                    category,

                "issue":
                    issue_name
            }
        )

    return (
        corrected,
        results
    )


# ======================================================
# PUBLIC FUNCTION
#
# Integration V2 will call:
#
# analyze_grammar(student_essay)
# ======================================================

def analyze_grammar(text):

    text = normalize_text(
        text
    )

    doc = nlp(
        text
    )

    sentences = [
        sent.text.strip()
        for sent in doc.sents
        if sent.text.strip()
    ]


    # ==================================================
    # STORAGE
    # ==================================================

    all_issues = []

    category_examples = defaultdict(
        list
    )

    category_counts = Counter()

    review_issues = []


    # ==================================================
    # ANALYZE EACH SENTENCE
    # ==================================================

    for sentence in sentences:

        corrected, issues = (
            analyze_sentence(
                sentence
            )
        )

        for issue in issues:

            all_issues.append(
                issue
            )

            category = issue[
                "category"
            ]


            # ------------------------------------------
            # Teacher review items are kept separate
            # ------------------------------------------

            if category == "Teacher Review":

                review_issues.append(
                    issue
                )

                continue


            # ------------------------------------------
            # Non-substantive corrections are preserved
            # in all_issues for traceability, but they do
            # not contribute to diagnostic category counts,
            # weaknesses, priorities, or recommendations.
            # ------------------------------------------

            if category == "Filtered / Non-Substantive":

                continue


            category_counts[
                category
            ] += 1

            category_examples[
                category
            ].append(
                issue
            )


    # ==================================================
    # MAIN WEAKNESSES
    #
    # Same philosophy used in the frozen prototype:
    # repeated issues >= 2 become main weaknesses.
    # ==================================================

    main_weaknesses = []

    other_issues = []


    for category, count in (
        category_counts.items()
    ):

        item = {
            "area":
                category,

            "count":
                count,

            "examples":
                category_examples[
                    category
                ]
        }

        if count >= 2:

            main_weaknesses.append(
                item
            )

        else:

            other_issues.append(
                item
            )


    # ==================================================
    # SORT BY FREQUENCY
    # ==================================================

    main_weaknesses.sort(
        key=lambda item:
            item["count"],
        reverse=True
    )

    other_issues.sort(
        key=lambda item:
            item["count"],
        reverse=True
    )


    # ==================================================
    # PRIORITIES
    # ==================================================

    priorities = [
        item["area"]
        for item
        in main_weaknesses
    ]


    # ==================================================
    # RECOMMENDATIONS
    # ==================================================

    recommendations = []


    recommendation_map = {

        "Prepositions":
            (
                "Practice choosing appropriate "
                "prepositions and connectors."
            ),

        "Subject-Verb Agreement":
            (
                "Practice matching singular and plural "
                "subjects with the correct verb forms."
            ),

        "Articles / Determiners":
            (
                "Review the use of articles such as "
                "'a', 'an', and 'the'."
            ),

        "Verb Tense":
            (
                "Practice maintaining appropriate "
                "verb tense throughout sentences."
            ),

        "Verb Form":
            (
                "Review correct verb forms and "
                "verb patterns."
            ),

        "Singular / Plural Nouns":
            (
                "Practice choosing correct singular "
                "and plural noun forms."
            ),

        "Pronouns":
            (
                "Review pronoun form, reference, "
                "and agreement."
            ),

        "Connectors / Conjunctions":
            (
                "Practice connecting clauses using "
                "appropriate conjunctions."
            ),

        "Adjectives":
            (
                "Review adjective form and use in context."
            ),

        "Adverbs":
            (
                "Review adverb form and placement in sentences."
            ),

        "Spelling / Orthography":
            (
                "Review recurring spelling and orthographic patterns."
            )
    }


    for priority in priorities:

        if priority in recommendation_map:

            recommendations.append(
                recommendation_map[
                    priority
                ]
            )


    # ==================================================
    # FALLBACK RECOMMENDATION
    # ==================================================

    if (
        not main_weaknesses
        and not other_issues
        and not review_issues
    ):

        recommendations.append(
            "No clear grammar weakness was detected "
            "using the current prototype."
        )


    # ==================================================
    # RETURN STRUCTURED RESULTS
    # ==================================================

    return {

        "sentence_count":
            len(sentences),

        "candidate_issue_count":
            len(all_issues),

        "category_counts":
            dict(category_counts),

        "main_weaknesses":
            main_weaknesses,

        "other_issues":
            other_issues,

        "review_issues":
            review_issues,

        "priorities":
            priorities,

        "recommendations":
            recommendations
    }
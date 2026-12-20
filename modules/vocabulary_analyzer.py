# Teacher Compass — conservative vocabulary revision (candidate; validate locally).
import re
import spacy
import errant

from collections import Counter
from difflib import SequenceMatcher
from lexicalrichness import LexicalRichness

from transformers import (
    T5ForConditionalGeneration,
    T5Tokenizer
)


# ======================================================
# LOAD MODELS
# ======================================================

MODEL_NAME = "Unbabel/gec-t5_small"

print("Loading Vocabulary Analyzer...")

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

print("Vocabulary Analyzer ready.")


# ======================================================
# BASIC / GENERAL WORDS
# ======================================================

BASIC_GENERAL_WORDS = {
    "like",
    "good",
    "bad",
    "nice",
    "big",
    "small",
    "very",
    "thing",
    "people",
    "get",
    "make",
    "do",
    "go",
    "have",
    "want",
    "really",
    "lot"
}


# ======================================================
# DIRECT LEXICAL ERRANT TYPES
# ======================================================

DIRECT_LEXICAL_TYPES = {
    "R:NOUN",
    "R:VERB",
    "R:ADJ",
    "R:ADV"
}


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
# WORD EXTRACTION
# ======================================================

def extract_words(text):

    text = normalize_text(
        text
    )

    return re.findall(
        r"[A-Za-z]+(?:'[A-Za-z]+)?",
        text.lower()
    )


def normalized_single_word(text):

    words = extract_words(
        text
    )

    if len(words) == 1:

        return words[0]

    return ""


# ======================================================
# COMPACT FORM
# ======================================================

def compact_form(text):

    text = normalize_text(
        text
    ).lower()

    return re.sub(
        r"[^a-z]",
        "",
        text
    )


# ======================================================
# EDIT DISTANCE
# ======================================================

def edit_distance(a, b):

    if not a:
        return len(b)

    if not b:
        return len(a)

    previous = list(
        range(len(b) + 1)
    )

    for i, ca in enumerate(
        a,
        start=1
    ):

        current = [i]

        for j, cb in enumerate(
            b,
            start=1
        ):

            cost = (
                0
                if ca == cb
                else 1
            )

            current.append(
                min(
                    previous[j] + 1,
                    current[j - 1] + 1,
                    previous[j - 1] + cost
                )
            )

        previous = current

    return previous[-1]


# ======================================================
# GET LEMMA
# ======================================================

def get_lemma(word):

    doc = nlp(
        normalize_text(word)
    )

    alpha_tokens = [
        token
        for token in doc
        if token.is_alpha
    ]

    if len(alpha_tokens) != 1:

        return ""

    return (
        alpha_tokens[0]
        .lemma_
        .lower()
    )


# ======================================================
# GET POS TAGS
# ======================================================

def get_pos_tags(text):

    doc = nlp(
        normalize_text(
            text
        )
    )

    return [
        token.pos_
        for token in doc
        if token.is_alpha
    ]


# ======================================================
# PUNCTUATION-ONLY CHANGE
# ======================================================

def punctuation_only_change(
    original,
    correction
):

    return (
        extract_words(original)
        ==
        extract_words(correction)
    )


# ======================================================
# SMALL REPLACEMENT
# ======================================================

def small_replacement(
    original,
    correction
):

    o_words = extract_words(
        original
    )

    c_words = extract_words(
        correction
    )

    if not o_words:
        return False

    if not c_words:
        return False

    if len(o_words) > 2:
        return False

    if len(c_words) > 2:
        return False

    return True


# ======================================================
# GRAMMAR / FORM DETECTOR
# ======================================================

def looks_like_grammar_form_change(
    original,
    correction
):

    o = normalized_single_word(
        original
    )

    c = normalized_single_word(
        correction
    )

    if not o or not c:
        return False


    # --------------------------------------------------
    # NEGATIVE AUXILIARIES
    # --------------------------------------------------

    negative_forms = {
        "won't",
        "wouldn't",
        "don't",
        "doesn't",
        "didn't",
        "can't",
        "couldn't",
        "isn't",
        "aren't",
        "wasn't",
        "weren't",
        "haven't",
        "hasn't",
        "hadn't"
    }

    auxiliaries = {
        "will",
        "would",
        "do",
        "does",
        "did",
        "can",
        "could",
        "is",
        "are",
        "was",
        "were",
        "have",
        "has",
        "had"
    }

    if (
        o in negative_forms
        and c in auxiliaries
    ):
        return True


    # --------------------------------------------------
    # SAME LEMMA
    #
    # kind -> kinds
    # has -> have
    # stay -> stayed
    # --------------------------------------------------

    lemma_o = get_lemma(
        o
    )

    lemma_c = get_lemma(
        c
    )

    if (
        lemma_o
        and lemma_c
        and lemma_o == lemma_c
        and o != c
    ):

        return True


    # --------------------------------------------------
    # APOSTROPHE / POSSESSIVE
    # --------------------------------------------------

    if (
        o.replace("'", "")
        ==
        c.replace("'", "")
    ):

        return True


    # --------------------------------------------------
    # SIMPLE FORM CHANGES
    # --------------------------------------------------

    suffixes = {
        "s",
        "es",
        "ed",
        "ing",
        "er",
        "est"
    }

    for suffix in suffixes:

        if o.endswith(
            suffix
        ):

            stem = o[
                :-len(suffix)
            ]

            if (
                len(stem) >= 3
                and c.startswith(
                    stem
                )
            ):

                return True

        if c.endswith(
            suffix
        ):

            stem = c[
                :-len(suffix)
            ]

            if (
                len(stem) >= 3
                and o.startswith(
                    stem
                )
            ):

                return True

    return False


# ======================================================
# SPELLING DETECTOR
# ======================================================

def looks_like_spelling_change(
    original,
    correction
):

    o_words = extract_words(
        original
    )

    c_words = extract_words(
        correction
    )


    # --------------------------------------------------
    # JOINING / SPLITTING
    #
    # Now days -> Nowadays
    # --------------------------------------------------

    compact_o = compact_form(
        original
    )

    compact_c = compact_form(
        correction
    )

    if (
        compact_o
        and compact_c
        and compact_o == compact_c
    ):

        return True


    if (
        len(o_words) != 1
        or len(c_words) != 1
    ):

        return False

    o = o_words[0]
    c = c_words[0]

    if o == c:

        return False

    distance = edit_distance(
        o,
        c
    )

    similarity = SequenceMatcher(
        None,
        o,
        c
    ).ratio()

    max_length = max(
        len(o),
        len(c)
    )

    if (
        distance <= 2
        and max_length >= 4
    ):

        return True

    if (
        similarity >= 0.72
        and max_length >= 5
    ):

        return True

    return False


# ======================================================
# PHRASE FORM CHANGE
# ======================================================

def looks_like_phrase_form_change(
    original,
    correction
):

    original_words = extract_words(
        original
    )

    correction_words = extract_words(
        correction
    )

    if (
        len(original_words) == 2
        and len(correction_words) == 1
        and "-" in correction
    ):

        return True

    return False


# ======================================================
# FUNCTION WORD CHANGE
# ======================================================

FUNCTION_LIKE_POS = {
    "ADP",
    "AUX",
    "CCONJ",
    "SCONJ",
    "DET",
    "PRON",
    "PART"
}


def function_word_only_change(
    original,
    correction
):

    original_pos = get_pos_tags(
        original
    )

    correction_pos = get_pos_tags(
        correction
    )

    if not original_pos:
        return False

    if not correction_pos:
        return False

    all_pos = (
        original_pos
        +
        correction_pos
    )

    return all(
        pos in FUNCTION_LIKE_POS
        for pos in all_pos
    )


# ======================================================
# HIGH-CONFIDENCE R:OTHER
# ======================================================

def high_confidence_other_lexical(
    original,
    correction
):

    if not small_replacement(
        original,
        correction
    ):

        return False

    if function_word_only_change(
        original,
        correction
    ):

        return False

    if looks_like_phrase_form_change(
        original,
        correction
    ):

        return False

    original_pos = get_pos_tags(
        original
    )

    correction_pos = get_pos_tags(
        correction
    )

    content_pos = {
        "NOUN",
        "VERB",
        "ADJ",
        "ADV"
    }

    has_content_word = any(
        pos in content_pos
        for pos in (
            original_pos
            +
            correction_pos
        )
    )

    if not has_content_word:

        return False

    return True


# ======================================================
# CLASSIFY GEC EDIT
# ======================================================

def _protected_lexical_span(tokens):
    """Named entities and proper nouns can change factual meaning."""
    return any(t.pos_ == "PROPN" or bool(t.ent_type_) for t in tokens)


def _grammatical_role(token):
    # spaCy/ERRANT English parsers can use different labels for equivalent roles.
    return {
        "dobj": "obj", "nsubjpass": "nsubj:pass",
        "auxpass": "aux:pass", "relcl": "acl:relcl",
    }.get(token.dep_, token.dep_)


def _context_anchors(token):
    """Lemmas of immediately related content words in the parsed sentence.

    Shared anchors support a contextualized lexical candidate; they do not
    prove that the proposed replacement is semantically better.
    """
    anchors = set()
    content = {"NOUN", "VERB", "ADJ", "ADV"}
    if token.head != token and token.head.pos_ in content and token.head.is_alpha:
        anchors.add(token.head.lemma_.lower())
    for child in token.children:
        if child.pos_ in content and child.is_alpha and child.dep_ not in {
            "conj", "parataxis", "punct", "dep"
        }:
            anchors.add(child.lemma_.lower())
    return anchors


def route_edit(original, correction, errant_type,
               original_span=None, correction_span=None):
    """Route one proposed edit, retaining its reason as research evidence.

    The full sentence's aligned ERRANT token spans are required for a
    contextual WORD_CHOICE candidate. A model edit or character similarity
    by itself cannot establish an incorrect lexical choice.
    """
    original = normalize_text(original)
    correction = normalize_text(correction)
    if not extract_words(original) or not extract_words(correction):
        return "REVIEW", "Insertion, deletion or non-lexical edit; insufficient evidence of lexical replacement."
    if punctuation_only_change(original, correction):
        return "IGNORE", "No substantive change to the words."

    before = list(original_span) if original_span is not None else []
    after = list(correction_span) if correction_span is not None else []

    if _protected_lexical_span(before + after):
        return "REVIEW", "A proper noun or named entity may have been changed; factual meaning is uncertain."
    if looks_like_grammar_form_change(original, correction) or looks_like_phrase_form_change(original, correction):
        return "GRAMMAR_FORM", "The change is consistent with grammatical or morphological form."
    # Spelling concerns written word form (orthography), not grammar or
    # contextual lexical meaning. Spelling / Orthography is grouped within
    # the existing Grammar reporting module for reporting convenience.
    if errant_type == "R:SPELL":
        return "SPELLING", "ERRANT classified the proposed edit as spelling."
    if looks_like_spelling_change(original, correction):
        return "REVIEW", "Similar written forms may indicate a spelling error or distinct words; lexical meaning is uncertain."

    # Do not promote the generic R:OTHER label, insertions, deletions,
    # multi-word rewrites, or edits lacking contextual token information.
    if errant_type not in DIRECT_LEXICAL_TYPES:
        return "REVIEW", "ERRANT did not supply a direct supported lexical replacement category."
    if (len(before) != 1 or len(after) != 1 or
            not before[0].is_alpha or not after[0].is_alpha):
        return "REVIEW", "A single alphabetic contextual token on each side is required."

    old, new = before[0], after[0]
    expected_pos = errant_type.split(":", 1)[1]
    if old.pos_ != expected_pos or new.pos_ != expected_pos:
        return "REVIEW", "The aligned words do not share the lexical POS category indicated by ERRANT."
    if _grammatical_role(old) != _grammatical_role(new):
        return "REVIEW", "The proposed replacement changes grammatical role."
    if _grammatical_role(old) in {
        "aux", "aux:pass", "cop", "det", "mark", "cc", "case", "expl", "dep", "discourse"
    }:
        return "REVIEW", "The grammatical role does not provide clear lexical-choice evidence."
    if old.is_stop and new.is_stop and expected_pos == "ADV":
        return "REVIEW", "Common adverbial or discourse alternatives require contextual teacher judgment."

    # A replacement in a stable grammatical relationship must retain at
    # least one shared lexical anchor. This excludes unsupported isolated
    # swaps and many rewrites that alter the surrounding content.
    shared = sorted(_context_anchors(old) & _context_anchors(new))
    if not shared:
        return "REVIEW", "No stable related content word was identified in both sentence versions."
    return ("WORD_CHOICE",
            "Context-supported lexical candidate: direct ERRANT replacement, "
            "matching grammatical roles, shared lexical anchor(s): "
            + ", ".join(shared) + ". Contextual appropriateness remains subject to expert judgment.")


def classify_edit(original, correction, errant_type,
                  original_span=None, correction_span=None):
    """Compatibility wrapper. Contextless lexical edits remain review."""
    category, _ = route_edit(original, correction, errant_type,
                             original_span, correction_span)
    return category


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
# ANALYZE GEC EDITS
# ======================================================

def parse_for_errant(text):
    """Tokenize raw sentences, including punctuation, before edit alignment."""
    return annotator.parse(text, tokenise=True)


def analyze_sentence_edits(
    sentence
):

    normalized_sentence = normalize_text(
        sentence
    )

    corrected = correct_sentence(
        normalized_sentence
    )

    original_doc = parse_for_errant(
        normalized_sentence
    )

    corrected_doc = parse_for_errant(
        corrected
    )

    edits = annotator.annotate(
        original_doc,
        corrected_doc
    )

    results = []

    for edit in edits:

        category, reason = route_edit(
            edit.o_str,
            edit.c_str,
            edit.type,
            original_doc[edit.o_start:edit.o_end],
            corrected_doc[edit.c_start:edit.c_end],
        )

        if category == "IGNORE":

            continue

        results.append(
            {
                "category":
                    category,

                "original":
                    edit.o_str,

                "suggestion":
                    edit.c_str,

                "errant_type":
                    edit.type,
                "reason":
                    reason
            }
        )

    return (
        corrected,
        results
    )


# ======================================================
# PUBLIC FUNCTION
#
# Integration V2 calls:
#
# analyze_vocabulary(student_essay)
# ======================================================

def analyze_vocabulary(text):

    text = normalize_text(
        text
    )

    doc = nlp(
        text
    )


    # ==================================================
    # LEXICAL TOKENS
    # ==================================================

    lexical_tokens = [
        token.lemma_.lower()
        for token in doc
        if (
            token.is_alpha
            and not token.is_space
            and not token.is_punct
        )
    ]

    lexical_count = len(
        lexical_tokens
    )

    lexical_text = " ".join(
        lexical_tokens
    )


    # ==================================================
    # CONTENT WORDS
    # ==================================================

    content_words = []

    noun_words = []

    for token in doc:

        if (
            token.is_alpha
            and not token.is_stop
            and token.pos_ in {
                "NOUN",
                "VERB",
                "ADJ",
                "ADV"
            }
        ):

            lemma = (
                token
                .lemma_
                .lower()
            )

            content_words.append(
                lemma
            )

            if token.pos_ == "NOUN":

                noun_words.append(
                    lemma
                )


    content_count = len(
        content_words
    )

    unique_content_words = len(
        set(content_words)
    )

    word_counts = Counter(
        content_words
    )

    noun_counts = Counter(
        noun_words
    )


    # ==================================================
    # TTR
    # ==================================================

    if content_count:

        ttr = (
            unique_content_words
            /
            content_count
        )

    else:

        ttr = None


    # ==================================================
    # MATTR + MTLD
    # ==================================================

    mattr = None

    mtld = None

    evidence_level = "Limited"

    if lexical_count >= 25:

        lex = LexicalRichness(
            lexical_text
        )

        mattr = lex.mattr(
            window_size=25
        )

        mtld = lex.mtld(
            threshold=0.72
        )

        if lexical_count >= 100:

            evidence_level = (
                "Strong"
            )

        elif lexical_count >= 50:

            evidence_level = (
                "Moderate"
            )

        else:

            evidence_level = (
                "Limited"
            )


    # ==================================================
    # TOPIC WORDS
    # ==================================================

    topic_words = {
        word
        for word, count
        in noun_counts.items()
        if count >= 3
    }

    topic_repetition = sorted(
        [
            {
                "word": word,
                "count":
                    word_counts[word]
            }

            for word
            in topic_words
        ],

        key=lambda x:
            x["count"],

        reverse=True
    )


    # ==================================================
    # BASIC WORD OVERUSE
    # ==================================================

    basic_repetition_review = sorted(
        [
            {
                "word": word,
                "count": count
            }

            for word, count
            in word_counts.items()

            if (
                word in BASIC_GENERAL_WORDS
                and count >= 2
                and word
                not in topic_words
            )
        ],

        key=lambda x:
            x["count"],

        reverse=True
    )


    # ==================================================
    # OTHER REPETITION
    # ==================================================

    other_repetition = sorted(
        [
            {
                "word": word,
                "count": count
            }

            for word, count
            in word_counts.items()

            if (
                count >= 3
                and word
                not in topic_words
                and word
                not in BASIC_GENERAL_WORDS
            )
        ],

        key=lambda x:
            x["count"],

        reverse=True
    )


    # ==================================================
    # GEC EDIT ROUTING
    # ==================================================

    word_choice_issues = []

    spelling_issues = []

    grammar_form_issues = []

    review_issues = []


    sentences = [
        sent.text.strip()
        for sent in doc.sents
        if sent.text.strip()
    ]


    for sentence in sentences:

        corrected, edits = (
            analyze_sentence_edits(
                sentence
            )
        )

        for edit in edits:

            item = {

                "sentence":
                    sentence,

                "corrected":
                    corrected,

                "original":
                    edit["original"],

                "suggestion":
                    edit["suggestion"],

                "errant_type":
                    edit["errant_type"],
                "reason":
                    edit.get("reason", "")
            }

            category = edit[
                "category"
            ]


            if category == "WORD_CHOICE":

                word_choice_issues.append(
                    item
                )

            elif category == "SPELLING":

                spelling_issues.append(
                    item
                )

            elif category == "GRAMMAR_FORM":

                grammar_form_issues.append(
                    item
                )

            else:

                review_issues.append(
                    item
                )


    # ==================================================
    # TEACHER RECOMMENDATIONS
    # ==================================================

    recommendations = []


    if basic_repetition_review:

        recommendations.append(
            "Review the repeated general/basic words in context; "
            "frequency alone does not establish inappropriate repetition."
        )


    if word_choice_issues:

        recommendations.append(
            "Inspect the contextual word-choice candidates and their supporting evidence; "
            "the model's proposed replacement is not proof of an error."
        )

    if review_issues:

        recommendations.append(
            "Ambiguous lexical changes are kept for teacher review and excluded from error counts."
        )


    if (
        not basic_repetition_review
        and not word_choice_issues
        and not review_issues
    ):

        recommendations.append(
            "No clear vocabulary weakness was detected "
            "using the current prototype rules."
        )


    # ==================================================
    # RETURN STRUCTURED RESULT
    # ==================================================

    return {

        "lexical_tokens":
            lexical_count,

        "meaningful_content_words":
            content_count,

        "unique_content_words":
            unique_content_words,

        "ttr":
            round(ttr, 3) if ttr is not None else None,

        "mattr":
            (
                round(
                    mattr,
                    3
                )
                if mattr
                is not None
                else None
            ),

        "mtld":
            (
                round(
                    mtld,
                    2
                )
                if mtld
                is not None
                else None
            ),

        "evidence_level":
            evidence_level,

        "measurement_scope": {
            "ttr": "unique content-word lemmas / content-word tokens",
            "mattr": "all alphabetic lemmatized tokens; window=25",
            "mtld": "all alphabetic lemmatized tokens; threshold=0.72",
            "evidence_level": "sample-length category, not vocabulary proficiency",
            "basic_repetition": "frequency-only review, excluded from needs"
        },

        "basic_overuse":
            [],  # Legacy profile interface: frequency alone is not a counted need.

        "basic_repetition_review":
            basic_repetition_review,

        "topic_repetition":
            topic_repetition,

        "other_repetition":
            other_repetition,

        "word_choice_issues":
            word_choice_issues,

        "spelling_issues":
            spelling_issues,

        "grammar_form_issues":
            grammar_form_issues,

        "review_issues":
            review_issues,

        "recommendations":
            recommendations
    }
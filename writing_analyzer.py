import re
import spacy
from collections import Counter


# ======================================================
# LOAD SPACY
# ======================================================

nlp = spacy.load("en_core_web_sm")


# ======================================================
# TRANSITION GROUPS
# ======================================================

TRANSITIONS = {

    "Addition": {
        "also",
        "furthermore",
        "moreover",
        "besides",
        "additionally",
        "in addition"
    },

    "Contrast": {
        "however",
        "but",
        "although",
        "though",
        "nevertheless",
        "on the other hand"
    },

    "Cause / Result": {
        "because",
        "so",
        "therefore",
        "thus",
        "consequently",
        "as a result"
    },

    "Sequence": {
        "first",
        "second",
        "next",
        "then",
        "finally",
        "after",
        "before"
    },

    "Example": {
        "for example",
        "for instance",
        "such as"
    }
}


# ======================================================
# PARAGRAPH DETECTION
# ======================================================

def split_paragraphs(text):
    """
    Detect true essay paragraphs.

    A paragraph boundary is defined as one or more blank
    lines between blocks of text.

    Single line breaks inside a paragraph are treated as
    normal line wrapping rather than paragraph boundaries.

    This function supports:
    - Windows line endings: \\r\\n
    - Unix line endings: \\n
    - Mac line endings: \\r
    - Blank lines containing spaces or tabs
    """

    if not text or not text.strip():
        return []

    # --------------------------------------------------
    # Normalize line endings
    # --------------------------------------------------

    text = text.replace("\r\n", "\n")
    text = text.replace("\r", "\n")

    # --------------------------------------------------
    # Split only where there is a blank line.
    #
    # Examples:
    #
    # Paragraph one.
    #
    # Paragraph two.
    #
    # OR a blank line containing spaces/tabs.
    # --------------------------------------------------

    raw_paragraphs = re.split(
        r"\n[ \t]*\n+",
        text.strip()
    )

    paragraphs = []

    for paragraph in raw_paragraphs:

        # ----------------------------------------------
        # A single newline inside a paragraph usually
        # represents text wrapping from copy/paste.
        #
        # Convert those remaining line breaks to spaces.
        # ----------------------------------------------

        paragraph = re.sub(
            r"[ \t]*\n[ \t]*",
            " ",
            paragraph
        )

        # Normalize repeated spaces/tabs
        paragraph = re.sub(
            r"[ \t]+",
            " ",
            paragraph
        )

        paragraph = paragraph.strip()

        if paragraph:
            paragraphs.append(paragraph)

    return paragraphs


# ======================================================
# ORGANIZATION ANALYSIS
# ======================================================

def analyze_organization(text):

    paragraphs = split_paragraphs(text)

    paragraph_details = []

    total_sentences = 0

    # --------------------------------------------------
    # Analyze each detected paragraph
    # --------------------------------------------------

    for paragraph in paragraphs:

        doc = nlp(paragraph)

        sentences = [
            sent.text.strip()
            for sent in doc.sents
            if any(token.is_alpha for token in sent)
        ]

        sentence_count = len(sentences)

        total_sentences += sentence_count

        paragraph_details.append(
            {
                "sentence_count": sentence_count,
                "examples": sentences[:2]
            }
        )

    issues = []
    evidence = []

    # --------------------------------------------------
    # RULE 1:
    # Single long paragraph
    #
    # If the entire essay contains only one detected
    # paragraph and that paragraph contains at least
    # 8 sentences, flag insufficient paragraphing.
    # --------------------------------------------------

    if (
        len(paragraphs) == 1
        and total_sentences >= 8
    ):

        issues.append(
            f"One detected paragraph contains {total_sentences} sentences "
            "(prototype review threshold: 8)."
        )
        evidence.append({
            "rule": "single_paragraph_8",
            "reason": issues[-1],
            "paragraph_index": 1,
            "sentence_count": total_sentences,
            "examples": paragraph_details[0]["examples"],
        })

    # --------------------------------------------------
    # RULE 2:
    # Very long paragraph in a multi-paragraph essay
    #
    # Only apply this rule when multiple paragraphs
    # were actually detected.
    # --------------------------------------------------

    elif len(paragraphs) > 1:

        for index, item in enumerate(
            paragraph_details,
            start=1
        ):

            if item["sentence_count"] >= 10:

                issues.append(
                    f"Paragraph {index} is very long "
                    f"({item['sentence_count']} sentences; review threshold: 10)."
                )
                evidence.append({
                    "rule": "multi_paragraph_10",
                    "reason": issues[-1],
                    "paragraph_index": index,
                    "sentence_count": item["sentence_count"],
                    "examples": item["examples"],
                })

    return {
        "paragraph_count": len(paragraphs),
        "total_sentences": total_sentences,
        "paragraph_details": paragraph_details,
        "issues": issues,
        "evidence": evidence
    }


# ======================================================
# CONTEXTUAL TRANSITION SCREENING
# ======================================================

# Preserve the original expression inventory. Longest expression first
# and one combined regex prevent overlapping matches. Internal whitespace
# may include line wrapping, but not blank-line paragraph boundaries.
EXPRESSION_CATEGORY = {
    expression: category for category, expressions in TRANSITIONS.items()
    for expression in expressions
}
TRANSITION_PATTERN = re.compile(
    r"\b(?:" + "|".join(
        r"[ \t\r\n]+".join(re.escape(word) for word in expression.split())
        for expression in sorted(EXPRESSION_CATEGORY, key=lambda e: (-len(e), e))
    ) + r")\b", re.IGNORECASE
)


def screen_transition(expression, span):
    """Selected context exclusions, not a general discourse parser.

    Keep explicit contextual evidence, exclude selected non-connective
    uses, and preserve unresolved forms as REVIEW.
    """
    if span is None or not len(span):
        return "REVIEW", "Could not align expression with parser tokens."
    if len(span) > 1:
        return "RETAIN", "Listed multiword connector."
    token = span[0]
    pos, dependency, head_pos = token.pos_, token.dep_, token.head.pos_
    if expression in {"first", "second", "next"}:
        if dependency in {"amod", "compound", "nummod", "det"} and head_pos in {"NOUN", "PROPN", "NUM"}:
            return "EXCLUDE", "Modifier of a noun/number rather than a sequence marker."
        if pos == "ADV" and dependency == "advmod" and head_pos in {"VERB", "AUX"}:
            return "RETAIN", "Adverbial sequence marker."
        # Explicit sentence-initial enumeration, e.g., First, we read.
        following = token.doc[token.i + 1] if token.i + 1 < len(token.doc) else None
        if token.i == token.sent.start and following is not None and following.text == ",":
            return "RETAIN", "Sentence-initial enumeration marker."
        return "REVIEW", "Sequence-marker function uncertain."
    if expression in {"so", "however"}:
        if dependency == "advmod" and head_pos in {"ADJ", "ADV"}:
            return "EXCLUDE", "Degree or manner modifier rather than a connector."
        if expression == "so":
            if dependency in {"cc", "mark"} or pos in {"CCONJ", "SCONJ"}:
                return "RETAIN", "Parsed conjunction or clause marker."
            return "REVIEW", "Connective function of 'so' uncertain."
    if expression in {"after", "before", "besides", "but"}:
        if (dependency == "prep" or pos == "ADP") and any(
            child.dep_ == "pobj" and child.pos_ in {"NOUN", "PROPN", "PRON", "NUM"}
            for child in token.children
        ):
            return "EXCLUDE", "Nominal prepositional use rather than an explicit clause/discourse connector."
        if expression in {"after", "before"} and dependency not in {"mark", "advmod"}:
            return "REVIEW", "Temporal connective function uncertain."
    if not token.pos_ or not token.dep_:
        return "REVIEW", "Missing linguistic parsing evidence."
    return "RETAIN", "Listed connector; no implemented context exclusion applies."


def transition_evidence(text):
    retained, excluded, review = [], [], []
    for paragraph_index, paragraph in enumerate(split_paragraphs(text), 1):
        doc = nlp(paragraph)
        for match in TRANSITION_PATTERN.finditer(paragraph):
            expression = " ".join(match.group().lower().split())
            span = doc.char_span(match.start(), match.end(), alignment_mode="strict")
            status, reason = screen_transition(expression, span)
            sentence = span[0].sent.text.strip() if span is not None and len(span) else paragraph
            item = {
                "expression": expression,
                "category": EXPRESSION_CATEGORY[expression],
                "paragraph_index": paragraph_index,
                "sentence": sentence,
                "reason": reason,
                "status": status,
            }
            {"RETAIN": retained, "EXCLUDE": excluded, "REVIEW": review}[status].append(item)
    return retained, excluded, review


def summarize_transitions(retained):
    frequency = Counter(item["expression"] for item in retained)
    found = [
        (expression, EXPRESSION_CATEGORY[expression], count)
        for expression, count in sorted(frequency.items(), key=lambda t: (-t[1], t[0]))
    ]
    category_counts = Counter(item["category"] for item in retained)
    return found, category_counts


def find_transitions(text):
    """Backward-compatible return shape; detailed evidence is kept by analyze_cohesion."""
    retained, _, _ = transition_evidence(text)
    return summarize_transitions(retained)


# ======================================================
# COHESION RULES
# ======================================================

def analyze_cohesion(text, total_sentences):
    retained, excluded, review = transition_evidence(text)
    return classify_cohesion(total_sentences, retained, excluded, review)


def classify_cohesion(total_sentences, retained, excluded, review):
    """Keep the original thresholds; unresolved uses cannot create a stronger flag."""
    found_transitions, category_counts = summarize_transitions(retained)
    transition_count = len(retained)
    uncertain_count = len(review)
    maximum_count = transition_count + uncertain_count
    evidence_level = "Limited" if total_sentences < 4 else "Usable"
    issues, evidence = [], []
    dominant = None

    def flag(rule, reason, **details):
        issues.append(reason)
        evidence.append({"rule": rule, "reason": reason,
                         "total_sentences": total_sentences,
                         "transition_count": transition_count,
                         "uncertain_count": uncertain_count, **details})

    if evidence_level == "Usable":
        # Apply the stronger zero-transition rule first: no duplicate low-use flag.
        # Count all uncertain uses as possible connectors for a conservative upper bound.
        if total_sentences >= 6 and maximum_count == 0:
            flag("no_transitions_6",
                 f"No listed connector was retained in {total_sentences} sentences.")
        elif total_sentences >= 8 and maximum_count <= 1:
            flag("few_transitions_8",
                 f"At most {maximum_count} listed connector(s) were identified "
                 f"in {total_sentences} sentences, including uncertain matches.")
        # Same >=3 occurrences and >=70% threshold. Even if every uncertain
        # match turns out to be a different connector, the share must still qualify.
        if transition_count >= 3 and found_transitions:
            expression, category, count = found_transitions[0]
            if count >= 3 and 10 * count >= 7 * maximum_count:
                dominant = {"expression": expression, "category": category,
                            "count": count, "dominance_ratio": count / transition_count,
                            "minimum_dominance_ratio": count / maximum_count}
                flag("dominant_transition_70",
                     f"'{expression}' occurs {count} times among {transition_count} "
                     f"retained connectors ({count/transition_count:.1%}); "
                     f"minimum share including uncertain matches: {count/maximum_count:.1%}.",
                     **dominant,
                     examples=[item["sentence"] for item in retained
                               if item["expression"] == expression][:3])

    return {
        "transition_count": transition_count,
        "unique_transition_count": len(found_transitions),
        "category_variety": len(category_counts),
        "found_transitions": found_transitions,
        "category_counts": category_counts,
        "dominant_transition": dominant,
        "issues": issues, "evidence": evidence,
        "evidence_level": evidence_level,
        "raw_transition_count": transition_count + len(excluded) + uncertain_count,
        "retained_transitions": retained,
        "excluded_transitions": excluded,
        "transition_review": review,
    }


def analyze_writing(text):
    text = text or ""
    organization = analyze_organization(text)
    cohesion = analyze_cohesion(text, organization["total_sentences"])
    recommendations = []
    if organization["issues"]:
        recommendations.append(
            "Review whether paragraph breaks would better separate major ideas.")
    if cohesion["dominant_transition"]:
        recommendations.append(
            "Review whether a wider range of appropriate connectors would improve clarity.")
    elif cohesion["issues"]:
        recommendations.append(
            "Review whether additional explicit connectors would improve clarity.")
    return {"organization": organization, "cohesion": cohesion,
            "recommendations": recommendations}

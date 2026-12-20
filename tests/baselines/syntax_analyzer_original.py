import spacy
from collections import Counter, defaultdict


# ======================================================
# LOAD SPACY
# ======================================================

nlp = spacy.load("en_core_web_sm")


# ======================================================
# CONNECTORS
# ======================================================

COORDINATORS = {
    "and",
    "but",
    "or",
    "nor",
    "for",
    "so",
    "yet"
}


SUBORDINATORS = {
    "because",
    "although",
    "though",
    "while",
    "when",
    "whenever",
    "after",
    "before",
    "since",
    "if",
    "unless",
    "until",
    "whereas"
}


COMPLEMENT_VERBS = {
    "think",
    "believe",
    "know",
    "say",
    "tell",
    "feel",
    "hope",
    "expect",
    "suppose",
    "understand",
    "remember",
    "realize",
    "notice",
    "agree",
    "admit",
    "claim",
    "decide"
}


# ======================================================
# NORMALIZATION
# ======================================================

def normalize_text(text):

    return (
        text
        .replace("´", "'")
        .replace("’", "'")
        .replace("‘", "'")
        .replace("`", "'")
    )


def parse_sentence(sentence):

    return nlp(
        normalize_text(sentence)
    )


# ======================================================
# 1. FRAGMENT DETECTOR
# ======================================================

def detect_fragment(sentence):

    doc = parse_sentence(sentence)

    # --------------------------------------------------
    # Existential there
    #
    # There is a problem.
    # There was an expansion.
    # --------------------------------------------------

    has_expl = any(
        token.dep_ == "expl"
        for token in doc
    )

    has_root = any(
        token.dep_ == "ROOT"
        for token in doc
    )

    if has_expl and has_root:

        return False, ""


    # --------------------------------------------------
    # Root
    # --------------------------------------------------

    root = next(
        (
            token
            for token in doc
            if token.dep_ == "ROOT"
        ),
        None
    )


    # --------------------------------------------------
    # Copular/adjectival structures
    #
    # You're wrong.
    # She is happy.
    # --------------------------------------------------

    if root is not None:

        has_subject = any(
            child.dep_ in {
                "nsubj",
                "nsubjpass",
                "expl"
            }
            for child in root.children
        )

        has_copula = any(
            child.dep_ == "cop"
            for child in root.children
        )

        if (
            has_subject
            and (
                root.pos_ in {
                    "ADJ",
                    "NOUN",
                    "PROPN"
                }
                or has_copula
            )
        ):

            return False, ""


    # --------------------------------------------------
    # Standard subject + main predicate
    # --------------------------------------------------

    has_subject = any(
        token.dep_ in {
            "nsubj",
            "nsubjpass",
            "csubj"
        }
        for token in doc
    )

    has_main_predicate = any(
        token.dep_ == "ROOT"
        and token.pos_ in {
            "VERB",
            "AUX",
            "ADJ",
            "NOUN"
        }
        for token in doc
    )

    if (
        not has_subject
        or not has_main_predicate
    ):

        return (
            True,
            "The sentence may be incomplete because it "
            "does not contain a complete subject-predicate structure."
        )


    # --------------------------------------------------
    # Dependent clause standing alone
    # --------------------------------------------------

    first_word = doc[0].text.lower()

    if first_word in SUBORDINATORS:

        has_mark = any(
            token.dep_ == "mark"
            and token.text.lower()
            in SUBORDINATORS
            for token in doc
        )

        if (
            has_mark
            and "," not in sentence
        ):

            return (
                True,
                "The sentence appears to contain only a dependent clause "
                "and may need a complete main clause."
            )

    return False, ""


# ======================================================
# RUN-ON HELPERS
# ======================================================

def get_subject(token):

    for child in token.children:

        if child.dep_ in {
            "nsubj",
            "nsubjpass",
            "csubj",
            "expl"
        }:

            return child

    return None


def is_clearly_dependent(token):

    # --------------------------------------------------
    # Relative / subordinate clauses
    # --------------------------------------------------

    if token.dep_ in {
        "relcl",
        "acl",
        "advcl",
        "xcomp"
    }:

        return True


    # --------------------------------------------------
    # Complement clauses
    #
    # I think she is...
    # I believe he is...
    # --------------------------------------------------

    if token.dep_ == "ccomp":

        head_lemma = (
            token.head.lemma_.lower()
        )

        if head_lemma in COMPLEMENT_VERBS:

            return True


    # --------------------------------------------------
    # Subordinating marker
    # --------------------------------------------------

    for child in token.children:

        if (
            child.dep_ == "mark"
            and child.text.lower()
            in SUBORDINATORS
        ):

            return True


    # --------------------------------------------------
    # Relative words
    # --------------------------------------------------

    for child in token.children:

        if (
            child.text.lower()
            in {
                "who",
                "which",
                "that",
                "whom",
                "whose"
            }
            and child.dep_
            in {
                "nsubj",
                "nsubjpass",
                "dobj",
                "obj",
                "mark"
            }
        ):

            return True

    return False


def find_clause_candidates(doc):

    candidates = []

    for token in doc:

        if token.pos_ in {
            "VERB",
            "AUX"
        }:

            subject = get_subject(token)

            if subject is None:

                continue

            if is_clearly_dependent(token):

                continue

            candidates.append(
                {
                    "verb": token,
                    "subject": subject
                }
            )


        elif (
            token.pos_ == "ADJ"
            and token.dep_ == "ROOT"
        ):

            subject = get_subject(token)

            if subject is not None:

                candidates.append(
                    {
                        "verb": token,
                        "subject": subject
                    }
                )

    return candidates


def proper_connection(
    doc,
    first,
    second
):

    first_pos = min(
        first["subject"].i,
        first["verb"].i
    )

    second_pos = min(
        second["subject"].i,
        second["verb"].i
    )

    if second_pos < first_pos:

        first_pos, second_pos = (
            second_pos,
            first_pos
        )

    between = doc[
        first_pos + 1:
        second_pos
    ]

    between_words = {
        token.text.lower()
        for token in between
    }


    # --------------------------------------------------
    # Coordinating conjunction
    # --------------------------------------------------

    if any(
        word in COORDINATORS
        for word in between_words
    ):

        return True


    # --------------------------------------------------
    # Coordinator immediately before second subject
    # --------------------------------------------------

    second_subject = second[
        "subject"
    ]

    start = max(
        0,
        second_subject.i - 3
    )

    left_words = {
        token.text.lower()
        for token in doc[
            start:
            second_subject.i
        ]
    }

    if any(
        word in COORDINATORS
        for word in left_words
    ):

        return True


    # --------------------------------------------------
    # Strong punctuation
    # --------------------------------------------------

    if any(
        token.text in {
            ";",
            ":",
            ".",
            "!",
            "?"
        }
        for token in between
    ):

        return True

    return False


# ======================================================
# 2. RUN-ON DETECTOR
# ======================================================

def detect_runon(sentence):

    doc = parse_sentence(sentence)

    clauses = find_clause_candidates(
        doc
    )

    if len(clauses) < 2:

        return False, ""


    for i in range(
        len(clauses) - 1
    ):

        first = clauses[i]
        second = clauses[i + 1]

        if proper_connection(
            doc,
            first,
            second
        ):

            continue


        second_subject = second[
            "subject"
        ]

        start = max(
            0,
            second_subject.i - 3
        )

        preceding = {
            token.text.lower()
            for token in doc[
                start:
                second_subject.i
            ]
        }


        # --------------------------------------------------
        # Do not flag subordinated second clause
        # --------------------------------------------------

        if any(
            word in SUBORDINATORS
            for word in preceding
        ):

            continue


        first_index = first[
            "verb"
        ].i

        second_index = second[
            "verb"
        ].i

        start_i = min(
            first_index,
            second_index
        )

        end_i = max(
            first_index,
            second_index
        )

        between = doc[
            start_i + 1:
            end_i
        ]


        # --------------------------------------------------
        # Comma splice
        # --------------------------------------------------

        if any(
            token.text == ","
            for token in between
        ):

            return (
                True,
                "Two complete clauses may be joined only by a comma."
            )


        # --------------------------------------------------
        # Fused sentence
        # --------------------------------------------------

        return (
            True,
            "Two complete clauses may be joined without "
            "appropriate punctuation or a conjunction."
        )


    return False, ""


# ======================================================
# 3. WORD ORDER V3
# ======================================================

def detect_word_order(sentence):

    doc = parse_sentence(sentence)

    problems = []

    flagged_spans = set()


    # --------------------------------------------------
    # Rule 1:
    # unusual phrase between subject and verb
    #
    # She every day studies English.
    # --------------------------------------------------

    for token in doc:

        if token.dep_ != "nsubj":

            continue

        subject = token
        verb = token.head

        if verb.pos_ not in {
            "VERB",
            "AUX"
        }:

            continue

        if subject.i >= verb.i:

            continue

        between = doc[
            subject.i + 1:
            verb.i
        ]

        if len(between) < 2:

            continue


        # --------------------------------------------------
        # Normal auxiliary/adverb structures
        #
        # I have just finished...
        # --------------------------------------------------

        if all(
            t.pos_ in {
                "AUX",
                "ADV",
                "PART"
            }
            for t in between
        ):

            continue


        # --------------------------------------------------
        # Normal noun / prepositional structures
        # --------------------------------------------------

        if any(
            t.dep_ in {
                "prep",
                "pobj",
                "poss",
                "compound",
                "appos"
            }
            for t in between
        ):

            continue


        # --------------------------------------------------
        # Embedded / relative clauses
        # --------------------------------------------------

        if any(
            t.dep_ in {
                "relcl",
                "acl",
                "ccomp",
                "xcomp",
                "advcl"
            }
            for t in between
        ):

            continue


        if any(
            t.text.lower()
            in {
                "why",
                "how",
                "where",
                "when",
                "that",
                "who",
                "which"
            }
            for t in between
        ):

            continue


        has_adverbial = any(
            t.pos_ == "ADV"
            or t.dep_ in {
                "advmod",
                "npadvmod"
            }
            for t in between
        )


        if has_adverbial:

            phrase = " ".join(
                t.text
                for t in between
            )

            problems.append(
                (
                    "Possible misplaced adverbial phrase",
                    phrase
                )
            )

            flagged_spans.add(
                (
                    subject.i,
                    verb.i
                )
            )


    # --------------------------------------------------
    # Rule 2:
    # very + determiner
    #
    # very this class
    # --------------------------------------------------

    for token in doc:

        if token.pos_ != "DET":

            continue

        if token.i == 0:

            continue

        previous = doc[
            token.i - 1
        ]

        if (
            previous.text.lower()
            == "very"
        ):

            problems.append(
                (
                    "Possible incorrect determiner placement",
                    f"{previous.text} {token.text}"
                )
            )


    # --------------------------------------------------
    # Rule 3:
    # suspicious noun between pronoun subject and verb
    #
    # I English study every day.
    # --------------------------------------------------

    for token in doc:

        if token.dep_ != "nsubj":

            continue

        subject = token

        if subject.pos_ != "PRON":

            continue

        verb = subject.head

        if verb.pos_ not in {
            "VERB",
            "AUX"
        }:

            continue

        if subject.i >= verb.i:

            continue


        span_key = (
            subject.i,
            verb.i
        )

        if span_key in flagged_spans:

            continue


        between = doc[
            subject.i + 1:
            verb.i
        ]

        if not between:

            continue


        if all(
            t.pos_ in {
                "AUX",
                "ADV",
                "PART"
            }
            for t in between
        ):

            continue


        suspicious_nouns = [
            t
            for t in between
            if t.pos_ in {
                "NOUN",
                "PROPN"
            }
        ]


        if suspicious_nouns:

            phrase = " ".join(
                t.text
                for t in between
            )

            problems.append(
                (
                    "Possible unusual word order "
                    "between subject and verb",
                    phrase
                )
            )


    # --------------------------------------------------
    # Remove duplicates
    # --------------------------------------------------

    unique_problems = []

    seen = set()

    for problem in problems:

        if problem not in seen:

            seen.add(
                problem
            )

            unique_problems.append(
                problem
            )


    if unique_problems:

        return (
            True,
            unique_problems
        )

    return False, []


# ======================================================
# 4. CLAUSE STRUCTURE
# ======================================================

def detect_clause_structure(sentence):

    doc = parse_sentence(sentence)

    problems = []

    text_lower = normalize_text(
        sentence
    ).lower()

    incomplete_dependent_clause = False


    # --------------------------------------------------
    # although + but
    # --------------------------------------------------

    if (
        (
            text_lower.startswith(
                "although "
            )
            or text_lower.startswith(
                "though "
            )
            or text_lower.startswith(
                "even though "
            )
        )
        and " but " in text_lower
    ):

        problems.append(
            (
                "Redundant clause connectors",
                "Use either 'although/though' or 'but', not both."
            )
        )


    # --------------------------------------------------
    # because + so
    # --------------------------------------------------

    if (
        text_lower.startswith(
            "because "
        )
        and " so " in text_lower
    ):

        problems.append(
            (
                "Redundant cause-and-result connectors",
                "Use either 'because' or 'so' to connect the clauses."
            )
        )


    # --------------------------------------------------
    # dependent clause alone
    # --------------------------------------------------

    first_word = doc[0].text.lower()

    if first_word in SUBORDINATORS:

        has_mark = any(
            token.dep_ == "mark"
            and token.text.lower()
            in SUBORDINATORS
            for token in doc
        )

        if (
            has_mark
            and "," not in sentence
        ):

            subject_count = sum(
                1
                for token in doc
                if token.dep_ in {
                    "nsubj",
                    "nsubjpass",
                    "csubj"
                }
            )

            if subject_count <= 1:

                incomplete_dependent_clause = True

                problems.append(
                    (
                        "Incomplete dependent-clause structure",
                        "The sentence begins with a dependent connector "
                        "but does not clearly include a complete main clause."
                    )
                )


    # --------------------------------------------------
    # double coordinating connectors
    #
    # but so
    # --------------------------------------------------

    tokens_lower = [
        token.text.lower()
        for token in doc
    ]

    for i in range(
        len(tokens_lower) - 1
    ):

        if (
            tokens_lower[i]
            in COORDINATORS
            and tokens_lower[
                i + 1
            ]
            in COORDINATORS
        ):

            problems.append(
                (
                    "Multiple coordinating connectors",
                    f"'{tokens_lower[i]} "
                    f"{tokens_lower[i + 1]}' may be "
                    "an incorrect connector combination."
                )
            )


    if problems:

        return (
            True,
            problems,
            incomplete_dependent_clause
        )

    return (
        False,
        [],
        False
    )


# ======================================================
# PUBLIC FUNCTION
#
# Integration V2 calls:
#
# analyze_syntax(student_essay)
# ======================================================

def analyze_syntax(text):

    normalized_text = normalize_text(
        text
    )

    doc = nlp(
        normalized_text
    )

    sentences = [
        sent.text.strip()
        for sent in doc.sents
        if sent.text.strip()
    ]


    issue_counts = Counter()

    examples = defaultdict(
        list
    )


    # ==================================================
    # ANALYZE EACH SENTENCE
    # ==================================================

    for sentence in sentences:

        # ----------------------------------------------
        # Clause Structure FIRST
        # ----------------------------------------------

        (
            has_clause_problem,
            clause_problems,
            incomplete_dependent_clause
        ) = detect_clause_structure(
            sentence
        )


        if has_clause_problem:

            issue_counts[
                "Clause Structure"
            ] += 1

            details = "; ".join(
                explanation
                for _,
                explanation
                in clause_problems
            )

            examples[
                "Clause Structure"
            ].append(
                {
                    "sentence": sentence,
                    "reason": details
                }
            )


        # ----------------------------------------------
        # Fragment
        #
        # Avoid double-counting a dependent clause
        # already captured by Clause Structure.
        # ----------------------------------------------

        if not incomplete_dependent_clause:

            is_fragment, reason = (
                detect_fragment(
                    sentence
                )
            )

            if is_fragment:

                issue_counts[
                    "Sentence Fragments"
                ] += 1

                examples[
                    "Sentence Fragments"
                ].append(
                    {
                        "sentence": sentence,
                        "reason": reason
                    }
                )


        # ----------------------------------------------
        # Word Order
        # ----------------------------------------------

        (
            has_word_order,
            word_problems
        ) = detect_word_order(
            sentence
        )


        if has_word_order:

            issue_counts[
                "Word Order"
            ] += 1

            details = "; ".join(
                f"{problem}: {evidence}"
                for problem,
                evidence
                in word_problems
            )

            examples[
                "Word Order"
            ].append(
                {
                    "sentence": sentence,
                    "reason": details
                }
            )


    # ==================================================
    # REPEATED WEAKNESSES
    #
    # Same rule used during validation:
    # >= 2 occurrences = main weakness
    # ==================================================

    main_weaknesses = []

    isolated_issues = []


    for area, count in issue_counts.items():

        item = {
            "area": area,
            "count": count,
            "examples": examples[
                area
            ]
        }

        if count >= 2:

            main_weaknesses.append(
                item
            )

        else:

            isolated_issues.append(
                item
            )


    # --------------------------------------------------
    # Highest counts first
    # --------------------------------------------------

    main_weaknesses.sort(
        key=lambda x: x["count"],
        reverse=True
    )

    isolated_issues.sort(
        key=lambda x: x["count"],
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
    # TOTAL ISSUES
    # ==================================================

    total_issues = sum(
        issue_counts.values()
    )


    # ==================================================
    # RETURN STRUCTURED RESULT
    # ==================================================

    return {

        "sentence_count":
            len(sentences),

        "total_issues":
            total_issues,

        "issue_counts":
            dict(issue_counts),

        "main_weaknesses":
            main_weaknesses,

        "isolated_issues":
            isolated_issues,

        "priorities":
            priorities
    }
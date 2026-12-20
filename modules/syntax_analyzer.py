# Teacher Compass: conservative syntax revision v2 (draft; local validation required).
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
# CONSERVATIVE STRUCTURAL CHECKS
# ======================================================

SUBJECT_DEPS = {"nsubj", "nsubjpass", "csubj", "csubjpass", "nsubj:pass", "csubj:pass"}
OBJECT_DEPS = {"dobj", "obj", "iobj", "dative"}
FINITE_TAGS = {"VBD", "VBP", "VBZ", "MD"}
MODIFIER_DEPS = {"prep", "pobj", "poss", "compound", "appos", "relcl",
                 "acl", "ccomp", "xcomp", "advcl", "parataxis"}
SUBORDINATE_DEPS = {"advcl", "acl", "relcl", "ccomp", "xcomp"}


def _root(doc):
    return next((t for t in doc if t.dep_ == "ROOT"), None)


def _subjects(predicate):
    return [t for t in predicate.children if t.dep_ in SUBJECT_DEPS or t.dep_ == "expl"]


def _finite_predicate(predicate):
    """Finite lexical verb, finite auxiliary, or finite copula."""
    if predicate is None:
        return False
    if predicate.pos_ in {"VERB", "AUX"} and (
        predicate.tag_ in FINITE_TAGS or "Fin" in (predicate.morph.get("VerbForm") or ())
    ):
        return True
    # The parser can label an independent present-tense lexical predicate
    # VB rather than VBP. An explicit grammatical subject and a non-
    # infinitival clause structure supply evidence of a main predicate.
    # Agreement is handled by Grammar; a VB tag alone is not a fragment.
    if (predicate.pos_ in {"VERB", "AUX"} and predicate.tag_ == "VB"
            and predicate.dep_ in {"ROOT", "conj", "advcl", "ccomp", "relcl"}
            and _subjects(predicate)
            and not any(t.tag_ == "TO" and t.lower_ == "to"
                        and t.dep_ in {"mark", "aux"} for t in predicate.children)):
        return True
    return any(
        t.dep_ in {"aux", "auxpass", "aux:pass", "cop"}
        and (t.tag_ in FINITE_TAGS or "Fin" in (t.morph.get("VerbForm") or ()))
        for t in predicate.children
    )


def _subordinate_marker(predicate):
    return next((t for t in predicate.children
                 if t.dep_ == "mark" and t.lower_ in SUBORDINATORS), None)


def _initial_marker(doc):
    """Recognize an initial subordinator, including 'even though'."""
    content = [t for t in doc if not t.is_space and not t.is_punct]
    if not content:
        return None
    first = content[0]
    if first.lower_ in SUBORDINATORS:
        return first
    if len(content) > 1 and first.lower_ == "even" and content[1].lower_ == "though":
        return content[1]
    return None


def _imperative(predicate):
    """Subjectless independent base-form predicate, not a to-infinitive.

    Commands may use an understood second-person subject, auxiliaries or
    'please'.  A marked dependent clause or infinitive is not assumed to be
    an imperative. Parsing ambiguity is handled separately as review.
    """
    if predicate is None or _subjects(predicate) or _subordinate_marker(predicate):
        return False
    if predicate.dep_ != "ROOT":
        return False
    if any(t.lower_ == "to" and t.tag_ == "TO"
           and t.dep_ in {"aux", "mark"} for t in predicate.children):
        return False
    if predicate.pos_ in {"VERB", "AUX"} and predicate.tag_ == "VB":
        return True
    return any(t.dep_ == "cop" and t.lemma_ == "be" and t.tag_ == "VB"
               for t in predicate.children)


def _assess_fragment(doc):
    """Return (retained reason, review reason); both empty for no observation."""
    root = _root(doc)
    if root is None:
        return "", ""
    if _imperative(root):
        return "", ""

    subject = bool(_subjects(root))
    finite = _finite_predicate(root)
    if subject and finite:
        return "", ""

    content = [t for t in doc if not t.is_space and not t.is_punct]
    terminal = content and doc.text.rstrip().endswith((".", "?", "!"))
    # Do not infer an error from a heading, exclamation, rhetorical question,
    # conversational ellipsis, list label or other incomplete-looking item.
    if (not terminal or doc.text.rstrip().endswith(("?", "!"))
            or len(content) <= 1 or root.pos_ == "INTJ"
            or any(t.dep_ == "vocative" for t in doc)):
        return "", "Potential fragment in a heading, address, question, exclamation or short expression; context is needed."

    # Retain a nominal/prepositional phrase written as a declarative sentence
    # when no finite predicate occurs. A verbless subject-predicate structure
    # is also a candidate if the root has an explicit subject.
    if not finite and not any(_finite_predicate(t) for t in doc):
        if root.pos_ in {"NOUN", "PROPN", "PRON", "ADP", "ADJ", "NUM"} or subject:
            return ("The declarative sentence lacks a finite main predicate; "
                    "a complete sentence structure may be needed.", "")
    # Subjectless finite clauses may be intentional conversational ellipsis;
    # nonfinite verbal strings may also be legitimate in context.
    return "", "A complete independent subject-predicate structure could not be established; teacher review is needed."


def detect_fragment(sentence):
    """Compatibility wrapper: only substantive candidate detections are counted."""
    reason, _ = _assess_fragment(parse_sentence(sentence))
    return bool(reason), reason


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
# WORD ORDER: STRUCTURAL EVIDENCE VS MARKED STYLE
# ======================================================

def _has_interposed_structure(between):
    """Parenthetical, embedded and nominal structure is not a misplaced phrase."""
    return any(
        t.is_punct or t.dep_ in MODIFIER_DEPS
        or t.dep_ in {"cc", "conj", "vocative"}
        or t.lower_ in {"why", "how", "where", "when", "that", "who", "which"}
        for t in between
    )


def _assess_word_order(doc):
    problems = []
    review = []

    for subject in doc:
        if subject.dep_ != "nsubj":
            continue
        verb = subject.head
        # An unusual nested subject relation (pronoun -> nominal subject
        # -> predicate) can arise when the parser misidentifies a preverbal
        # object as a subject. The relation is ambiguous and can also come
        # from legitimate constructions, so it is review only, never error.
        if (subject.pos_ == "PRON" and verb.pos_ in {"NOUN", "PROPN"}
                and verb.dep_ == "nsubj" and verb.head.pos_ in {"VERB", "AUX"}
                and subject.i < verb.i < verb.head.i
                and not _has_interposed_structure(list(doc[subject.i + 1:verb.head.i]))):
            phrase = " ".join(t.text for t in doc[subject.i:verb.head.i + 1])
            review.append(("Ambiguous nested subject relation; possible misplaced noun", phrase))
            continue
        if verb.pos_ not in {"VERB", "AUX"} or subject.i >= verb.i:
            continue
        between = list(doc[subject.i + 1:verb.i])
        if not between or _has_interposed_structure(between):
            continue
        if all(t.pos_ in {"AUX", "ADV", "PART"} for t in between):
            continue
        phrase = " ".join(t.text for t in between)

        # An object directly governed by the same predicate, placed after
        # its pronoun subject and before the verb, can support a structural
        # finding. Mere presence of a noun is not sufficient.
        direct_objects = [
            t for t in between
            if t.pos_ in {"NOUN", "PROPN", "PRON"}
            and t.dep_ in OBJECT_DEPS and t.head == verb
        ]
        if subject.pos_ == "PRON" and direct_objects:
            problems.append(("Object precedes its governing verb",
                             f"'{phrase}' occurs between the subject and its governing verb."))
            continue

        # Position alone cannot distinguish a marked but grammatical
        # adverbial from an error. Keep as review, not counted evidence.
        if len(between) >= 2 and any(
            t.pos_ == "ADV" or t.dep_ in {"advmod", "npadvmod"} for t in between
        ):
            review.append(("Possibly marked adverbial placement", phrase))
        elif subject.pos_ == "PRON" and any(
            t.pos_ in {"NOUN", "PROPN"} for t in between
        ):
            review.append(("Possible unusual noun placement; object relation not established", phrase))

    for det in doc:
        if det.pos_ != "DET" or det.i == 0:
            continue
        previous = doc[det.i - 1]
        if previous.lower_ != "very":
            continue
        # A determiner and degree adverb must be linked by the parse,
        # not simply be adjacent text. Otherwise the result is uncertain.
        phrase = f"{previous.text} {det.text}"
        if (previous.pos_ == "ADV" and previous.dep_ == "advmod"
                and previous.head == det and det.dep_ == "det"):
            problems.append(("Possible incorrect degree modification of a determiner", phrase))
        else:
            review.append(("Possible determiner placement; grammatical relation uncertain", phrase))

    return list(dict.fromkeys(problems)), list(dict.fromkeys(review))


def detect_word_order(sentence):
    """Compatibility wrapper; teacher-review records do not count as errors."""
    problems, _ = _assess_word_order(parse_sentence(sentence))
    return bool(problems), problems


# ======================================================
# CLAUSE STRUCTURE: CONNECTOR ROLE AND CLAUSE BOUNDARY
# ======================================================

def _leading_dependent_root(doc):
    """The initial subordinator must actually mark the parsed root."""
    root = _root(doc)
    marker = _initial_marker(doc)
    return bool(root is not None and marker is not None
                and marker.dep_ == "mark" and marker.head == root)


def _independent_suffix(doc):
    """An explicit subject and finite, unmarked main predicate are required."""
    root = _root(doc)
    if root is None or not _finite_predicate(root) or _subordinate_marker(root):
        return False
    subjects = _subjects(root)
    if not subjects:
        return False
    subject = subjects[0]
    left_edge = subject.left_edge.i
    # A coordinate connector must introduce this main clause directly,
    # not modify an adjective/adverb or occur inside a preceding phrase.
    before = [t for t in doc[:left_edge] if not t.is_space and not t.is_punct]
    return all(t.pos_ == "ADV" and t.dep_ == "advmod" for t in before) and not any(
        t.is_punct for t in doc[:left_edge]
    )


def _assess_clause_structure(doc):
    problems = []
    review = []
    dependency_handled = False
    marker = _initial_marker(doc)

    if marker is not None and marker.lower_ in {"although", "though", "because"}:
        paired = "so" if marker.lower_ == "because" else "but"
        for token in doc:
            if token.i <= marker.i or token.lower_ != paired:
                continue
            # A degree adverb such as "so cold" is not a clause connector.
            if token.lower_ == "so" and token.dep_ == "advmod" and token.head.pos_ in {"ADJ", "ADV"}:
                continue

            left_text = doc[:token.i].text.rstrip(" ,;:")
            right_text = doc[token.i + 1:].text.strip(" ,;:")
            if not left_text or not right_text:
                continue
            left = parse_sentence(left_text)
            right = parse_sentence(right_text)

            if not _leading_dependent_root(left) or not _independent_suffix(right):
                # A later coordinating conjunction within an already complete
                # independent sentence does not connect the initial pair.
                continue

            # Require syntactic coordinator evidence, or the particular
            # adverbial discourse-link use of 'so' attaching to a verb.
            coordinator = token.dep_ == "cc" or token.pos_ == "CCONJ"
            result_discourse = (token.lower_ == "so" and token.pos_ == "ADV"
                                and token.dep_ in {"advmod", "discourse"}
                                and token.head.pos_ in {"VERB", "AUX"})
            label = ("Redundant cause-and-result connectors" if paired == "so"
                     else "Redundant contrast connectors")
            if marker.dep_ == "mark" and (coordinator or result_discourse):
                problems.append((label,
                    "An initial dependent clause and a following independent clause "
                    f"appear connected by both '{marker.text}' and '{token.text}'."))
                dependency_handled = True
            else:
                review.append((label, "The connector's syntactic role is uncertain."))

    # A standalone subordinate clause is assigned to Clause Structure
    # once. Neither comma presence nor number of subjects establishes
    # completeness. Coordinated finite clauses can be ambiguous in scope.
    if _leading_dependent_root(doc) and not dependency_handled:
        root = _root(doc)
        dependency_handled = True
        # A later independent-looking finite conjunct could indicate a
        # parser attachment error; retain it for human review.
        uncertain_conj = any(
            t.dep_ in {"conj", "parataxis"} and _finite_predicate(t) and _subjects(t)
            for t in doc
        )
        if (_finite_predicate(root) and _subjects(root) and not uncertain_conj
                and doc.text.rstrip().endswith(".") and not doc.text.rstrip().endswith("...")):
            problems.append(("Incomplete dependent-clause structure",
                "A marked dependent clause has no clear independent main clause."))
        else:
            review.append(("Possibly incomplete dependent-clause structure",
                "A subordinate root was detected, but its completion or intended use is uncertain."))

    # Adjacent words from the conjunction list do not establish an error.
    # Ordinary constructions may combine coordinators/discourse expressions.
    # Only identical coordinating conjunctions sharing a head support a
    # counted repeated-connector finding; other syntactic pairs are review.
    for first, second in zip(doc, list(doc)[1:]):
        if first.lower_ not in COORDINATORS or second.lower_ not in COORDINATORS:
            continue
        both_cc = ((first.dep_ == "cc" or first.pos_ == "CCONJ")
                   and (second.dep_ == "cc" or second.pos_ == "CCONJ"))
        if not both_cc:
            continue
        if (first.lower_ == second.lower_ and first.dep_ == second.dep_ == "cc"
                and first.head == second.head):
            problems.append(("Repeated coordinating connector",
                             f"'{first.text} {second.text}' occupies the same syntactic relation."))
        else:
            review.append(("Adjacent coordinating connectors",
                           f"'{first.text} {second.text}' requires contextual review."))

    return list(dict.fromkeys(problems)), list(dict.fromkeys(review)), dependency_handled


def detect_clause_structure(sentence):
    """Compatibility wrapper; review status is not a confirmed clause finding."""
    problems, _, handled = _assess_clause_structure(parse_sentence(sentence))
    return bool(problems), problems, handled


# ======================================================
# PUBLIC FUNCTION — existing output contract preserved
# ======================================================

def analyze_syntax(text):
    """Return sentence-level category counts plus non-counted Teacher Review.

    Counts are per affected sentence and category, not per triggering rule.
    Two or more affected sentences retain the existing main-weakness label.
    A repeated candidate is not proof of a student's underlying ability.
    """
    doc = nlp(normalize_text(text))
    sentences = [sent.text.strip() for sent in doc.sents if sent.text.strip()]
    issue_counts = Counter()
    examples = defaultdict(list)
    review_examples = defaultdict(list)

    def add(area, sentence, findings, target):
        if findings:
            reason = "; ".join(f"{label}: {explanation}" for label, explanation in findings)
            target[area].append({"sentence": sentence, "reason": reason})

    for sentence in sentences:
        parsed = parse_sentence(sentence)
        if not len(parsed):
            continue

        clauses, clause_reviews, handled = _assess_clause_structure(parsed)
        if clauses:
            issue_counts["Clause Structure"] += 1
            add("Clause Structure", sentence, clauses, examples)
        if clause_reviews:
            add("Clause Structure", sentence, clause_reviews, review_examples)

        # Do not count the same subordinate-clause observation as a fragment.
        if not handled:
            fragment, fragment_review = _assess_fragment(parsed)
            if fragment:
                issue_counts["Sentence Fragments"] += 1
                add("Sentence Fragments", sentence, [("Possible fragment", fragment)], examples)
            elif fragment_review:
                add("Sentence Fragments", sentence, [("Uncertain fragment", fragment_review)], review_examples)

        order, order_reviews = _assess_word_order(parsed)
        if order:
            issue_counts["Word Order"] += 1
            add("Word Order", sentence, order, examples)
        if order_reviews:
            add("Word Order", sentence, order_reviews, review_examples)

    def grouped(source, counts):
        return sorted(
            [{"area": area, "count": count, "examples": source[area]}
             for area, count in counts.items()],
            key=lambda item: item["count"], reverse=True,
        )

    retained = grouped(examples, issue_counts)
    main_weaknesses = [item for item in retained if item["count"] >= 2]
    isolated_issues = [item for item in retained if item["count"] == 1]
    teacher_review = grouped(review_examples, {area: len(items)
                                                for area, items in review_examples.items()})

    return {
        "sentence_count": len(sentences),
        "total_issues": sum(issue_counts.values()),
        "issue_counts": dict(issue_counts),
        "main_weaknesses": main_weaknesses,
        "isolated_issues": isolated_issues,
        "priorities": [item["area"] for item in main_weaknesses],
        "teacher_review": teacher_review,
    }

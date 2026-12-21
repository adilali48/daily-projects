"""Offline support-ticket routing for human-reviewed queue suggestions."""

import argparse
import json
import re
import sys
import unicodedata
from dataclasses import dataclass

import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import FeatureUnion

from fixtures import TEST, TRAIN, VALIDATION, records

REVIEW = "review"
MAX_LENGTH = 1500
KEYWORDS = {
    "access": (
        "password",
        "login",
        "sign in",
        "account recovery",
        "credentials",
        "verification",
    ),
    "billing": ("charged", "charge", "invoice", "payment", "receipt", "bill"),
    "delivery": ("delivery", "tracking", "courier", "shipping", "shipment", "parcel"),
    "returns": ("return", "refund", "exchange", "cancel", "replacement", "swap"),
    "technical": ("crash", "error", "upload", "download", "freeze", "browser"),
}


def normalize(message: str) -> str:
    if len(message) > MAX_LENGTH or any(
        not (c.isprintable() or c in "\n\t\r") for c in message
    ):
        raise ValueError(
            "Message must be printable and no longer than 1500 characters."
        )
    message = " ".join(unicodedata.normalize("NFKC", message).casefold().split())
    if not 1 <= len(message) <= MAX_LENGTH or not any(c.isalnum() for c in message):
        raise ValueError("Message must contain text.")
    return message


@dataclass(frozen=True)
class Candidate:
    label: str
    confidence: float
    margin: float
    similarity: float


class Router:
    def __init__(self, hybrid: bool = True):
        features = [("word", TfidfVectorizer(ngram_range=(1, 2), sublinear_tf=True))]
        if hybrid:
            features.append(
                (
                    "char",
                    TfidfVectorizer(
                        analyzer="char_wb", ngram_range=(3, 5), sublinear_tf=True
                    ),
                )
            )
        self.vectorizer = FeatureUnion(features)
        self.classifier = LogisticRegression(C=8, max_iter=1000, random_state=17)
        self.train_matrix = None
        self.hybrid = hybrid

    def fit(self, examples: list[tuple[str, str]]) -> None:
        normalized = [normalize(text) for text, _ in examples]
        labels = [label for _, label in examples]
        if set(labels) != set(KEYWORDS) or len(set(normalized)) != len(normalized):
            raise ValueError(
                "Training data contains missing classes or duplicate messages."
            )
        self.train_matrix = self.vectorizer.fit_transform(normalized)
        self.classifier.fit(self.train_matrix, labels)

    def candidates(self, messages: list[str]) -> list[Candidate]:
        if self.train_matrix is None:
            raise ValueError("Model must be trained first.")
        matrix = self.vectorizer.transform([normalize(message) for message in messages])
        scores = self.classifier.predict_proba(matrix)
        # Each individual TF-IDF vector has unit norm or is zero. Divide by the
        # number of feature families to obtain a bounded overlap score.
        similarities = (matrix @ self.train_matrix.T).max(axis=1).toarray().ravel()
        similarities = similarities / (2 if self.hybrid else 1)
        output = []
        for p, similarity in zip(scores, similarities, strict=True):
            ranked = np.argsort(p)
            first, second = int(ranked[-1]), int(ranked[-2])
            output.append(
                Candidate(
                    str(self.classifier.classes_[first]),
                    float(p[first]),
                    float(p[first] - p[second]),
                    float(similarity),
                )
            )
        return output


@dataclass(frozen=True)
class Policy:
    confidence: float
    margin: float
    similarity: float

    def route(self, candidate: Candidate) -> str:
        return (
            candidate.label
            if (
                candidate.confidence >= self.confidence
                and candidate.margin >= self.margin
                and candidate.similarity >= self.similarity
            )
            else REVIEW
        )


def metrics(labels: list[str], decisions: list[str]) -> dict:
    if len(labels) != len(decisions) or not labels:
        raise ValueError("Expected equal nonempty label and decision lists.")
    routed = sum(d != REVIEW for d in decisions)
    known = sum(t != REVIEW for t in labels)
    unknown = len(labels) - known
    correct = sum(
        t == d and d != REVIEW for t, d in zip(labels, decisions, strict=True)
    )
    wrong_unknown = sum(
        t == REVIEW and d != REVIEW for t, d in zip(labels, decisions, strict=True)
    )
    return {
        "tickets": len(labels),
        "routed": routed,
        "correct_routes": correct,
        "incorrect_routes": routed - correct,
        "known_tickets": known,
        "unknown_tickets": unknown,
        "unknown_misroutes": wrong_unknown,
        "precision": correct / max(1, routed),
        "recall": correct / max(1, known),
        "f1": 2 * correct / max(1, routed + known),
        "coverage": routed / len(labels),
    }


def choose_policy(candidates: list[Candidate], labels: list[str]) -> Policy:
    best = None
    best_key = (-1.0, -1.0, -1.0)
    for confidence in (0.2, 0.3, 0.4, 0.5, 0.6, 0.7):
        for margin in (0.0, 0.1, 0.2, 0.3):
            for similarity in (0.05, 0.1, 0.15, 0.2, 0.25, 0.3):
                policy = Policy(confidence, margin, similarity)
                report = metrics(labels, [policy.route(c) for c in candidates])
                # Prioritize zero unknown misroutes on validation, then recall/precision balance.
                key = (
                    -float(report["unknown_misroutes"]),
                    report["f1"],
                    report["precision"],
                )
                if key > best_key or best is None:
                    best, best_key = policy, key
    assert best is not None
    return best


def keyword_route(message: str) -> str:
    message = normalize(message)
    counts = [
        (
            sum(
                bool(re.search(r"\b" + re.escape(k) + r"\w*\b", message))
                for k in keywords
            ),
            label,
        )
        for label, keywords in KEYWORDS.items()
    ]
    counts.sort(reverse=True)
    return counts[0][1] if counts[0][0] > counts[1][0] else REVIEW


def splits() -> tuple[
    list[tuple[str, str]], list[tuple[str, str]], list[tuple[str, str]]
]:
    groups = records(TRAIN), records(VALIDATION), records(TEST)
    keys = [normalize(message) for group in groups for message, _ in group]
    if len(keys) != len(set(keys)):
        raise ValueError("Duplicate messages between dataset splits.")
    return groups


def fit_policy(hybrid: bool = True) -> tuple[Router, Policy]:
    # Only train and validation fixtures determine both fit and policy.
    train, validation = records(TRAIN), records(VALIDATION)
    model = Router(hybrid)
    model.fit(train)
    return model, choose_policy(
        model.candidates([x for x, _ in validation]), [y for _, y in validation]
    )


def benchmark() -> dict:
    train, validation, test = splits()
    messages, labels = [x for x, _ in test], [y for _, y in test]
    report = {
        "train_tickets": len(train),
        "validation_tickets": len(validation),
        "test_tickets": len(test),
        "keywords": metrics(labels, [keyword_route(x) for x in messages]),
    }
    for hybrid in (False, True):
        model, policy = fit_policy(hybrid)
        decisions = [
            policy.route(candidate) for candidate in model.candidates(messages)
        ]
        report["hybrid" if hybrid else "word_only"] = {
            "policy": vars(policy),
            **metrics(labels, decisions),
        }
    return report


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--ticket", action="store_true", help="Read one ticket from standard input."
    )
    args = parser.parse_args(argv)
    try:
        if args.ticket:
            # Allow a two-character terminator and read one extra character
            # so a longer stream cannot masquerade as a complete ticket.
            raw = sys.stdin.read(MAX_LENGTH + 3)
            ending = "\r\n" if raw.endswith("\r\n") else "\n"
            message = normalize(raw.removesuffix(ending))
            model, policy = fit_policy()
            candidate = model.candidates([message])[0]
            result = {
                "queue": policy.route(candidate),
                "score": round(candidate.confidence, 4),
                "margin": round(candidate.margin, 4),
                "overlap": round(candidate.similarity, 4),
            }
        else:
            result = benchmark()
    except (OSError, ValueError):
        print(
            "Unable to process ticket data. Check the text and size limits.",
            file=sys.stderr,
        )
        return 2
    print(json.dumps(result, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

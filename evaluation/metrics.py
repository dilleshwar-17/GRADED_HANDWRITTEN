"""Reusable evaluation metrics for recognition and grading experiments.

All metrics are pure functions with no I/O so they can be unit-tested and
reused identically by benchmark scripts, the API and the reports.
"""

from __future__ import annotations

from typing import List, Sequence


def _levenshtein_distance(reference: Sequence, hypothesis: Sequence) -> int:
    """Edit distance between two sequences (characters or words)."""
    m, n = len(reference), len(hypothesis)
    if m == 0:
        return n
    if n == 0:
        return m

    prev = list(range(n + 1))
    for i in range(1, m + 1):
        curr = [i] + [0] * n
        for j in range(1, n + 1):
            cost = 0 if reference[i - 1] == hypothesis[j - 1] else 1
            curr[j] = min(
                prev[j] + 1,        # deletion
                curr[j - 1] + 1,    # insertion
                prev[j - 1] + cost, # substitution
            )
        prev = curr
    return prev[n]


def character_error_rate(reference: str, hypothesis: str) -> float:
    """CER = edit_distance(ref, hyp) / len(ref) at character level.

    Follows the same convention as the workflow scripts:
    - both empty  -> 0.0
    - empty ref with non-empty hypothesis -> 1.0
    """
    if len(reference) == 0:
        return 1.0 if len(hypothesis) > 0 else 0.0
    return _levenshtein_distance(reference, hypothesis) / len(reference)


def word_error_rate(reference: str, hypothesis: str) -> float:
    """WER = edit_distance(ref_words, hyp_words) / len(ref_words)."""
    ref_words = reference.split()
    hyp_words = hypothesis.split()
    if len(ref_words) == 0:
        return 1.0 if len(hyp_words) > 0 else 0.0
    return _levenshtein_distance(ref_words, hyp_words) / len(ref_words)


def mean_absolute_error(predicted: Sequence[float], actual: Sequence[float]) -> float:
    """Average absolute difference between predicted and actual values."""
    if len(predicted) != len(actual):
        raise ValueError(
            f"Length mismatch: predicted={len(predicted)}, actual={len(actual)}"
        )
    if len(predicted) == 0:
        return 0.0
    return sum(abs(p - a) for p, a in zip(predicted, actual)) / len(predicted)


def mean_absolute_percentage_error(
    predicted: Sequence[float], actual: Sequence[float]
) -> float:
    """MAPE over non-zero actual values; zero actuals are skipped."""
    if len(predicted) != len(actual):
        raise ValueError("Length mismatch")
    pairs = [(p, a) for p, a in zip(predicted, actual) if a != 0]
    if not pairs:
        return 0.0
    return sum(abs(p - a) / abs(a) for p, a in pairs) / len(pairs)


def mark_agreement(predicted: Sequence[float], actual: Sequence[float]) -> float:
    """Fraction of marks that match exactly."""
    if len(predicted) != len(actual):
        raise ValueError("Length mismatch")
    if len(predicted) == 0:
        return 0.0
    exact = sum(1 for p, a in zip(predicted, actual) if p == a)
    return exact / len(predicted)


def false_acceptance_rate(
    predicted_correct: Sequence[bool], actual_correct: Sequence[bool]
) -> float:
    """FAR = false positives / all actual negatives (student was actually wrong)."""
    negatives = sum(1 for a in actual_correct if not a)
    if negatives == 0:
        return 0.0
    false_positives = sum(
        1 for p, a in zip(predicted_correct, actual_correct) if p and not a
    )
    return false_positives / negatives


def false_rejection_rate(
    predicted_correct: Sequence[bool], actual_correct: Sequence[bool]
) -> float:
    """FRR = false negatives / all actual positives (student was actually right)."""
    positives = sum(1 for a in actual_correct if a)
    if positives == 0:
        return 0.0
    false_negatives = sum(
        1 for p, a in zip(predicted_correct, actual_correct) if not p and a
    )
    return false_negatives / positives


def over_marking_count(
    predicted: Sequence[float], actual: Sequence[float]
) -> int:
    """Number of cases where the automated mark exceeds the teacher mark."""
    return sum(1 for p, a in zip(predicted, actual) if p > a)


def under_marking_count(
    predicted: Sequence[float], actual: Sequence[float]
) -> int:
    """Number of cases where the automated mark is below the teacher mark."""
    return sum(1 for p, a in zip(predicted, actual) if p < a)

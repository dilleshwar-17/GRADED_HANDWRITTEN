"""Unit tests for CER/WER and grading-agreement metrics."""

import pytest

from evaluation.metrics import (
    character_error_rate,
    word_error_rate,
    mean_absolute_error,
    mark_agreement,
    false_acceptance_rate,
    false_rejection_rate,
)


class TestCharacterErrorRate:
    def test_perfect_match_is_zero(self):
        assert character_error_rate("hello world", "hello world") == 0.0

    def test_completely_wrong_is_one(self):
        assert character_error_rate("abcd", "wxyz") == pytest.approx(1.0)

    def test_empty_reference_empty_hypothesis(self):
        assert character_error_rate("", "") == 0.0

    def test_empty_reference_nonempty_hypothesis(self):
        assert character_error_rate("", "abc") == 1.0

    def test_single_substitution(self):
        # one substitution over 4 chars
        assert character_error_rate("abcd", "abxd") == pytest.approx(0.25)

    def test_insertion_counts(self):
        # one insertion over 4 reference chars
        assert character_error_rate("abcd", "abcde") == pytest.approx(0.25)


class TestWordErrorRate:
    def test_perfect_match(self):
        assert word_error_rate("the cat sat", "the cat sat") == 0.0

    def test_one_word_wrong(self):
        assert word_error_rate("the cat sat", "the dog sat") == pytest.approx(1 / 3)

    def test_empty_reference(self):
        assert word_error_rate("", "") == 0.0
        assert word_error_rate("", "words") == 1.0


class TestGradingMetrics:
    def test_mae(self):
        assert mean_absolute_error([1.0, 2.0], [2.0, 2.0]) == pytest.approx(0.5)

    def test_mae_length_mismatch_raises(self):
        with pytest.raises(ValueError):
            mean_absolute_error([1.0], [1.0, 2.0])

    def test_mark_agreement(self):
        assert mark_agreement([1, 0, 2], [1, 1, 2]) == pytest.approx(2 / 3)

    def test_false_acceptance_rate(self):
        # predicted correct but actually wrong (out of all negatives)
        predicted = [True, True, False, False]
        actual = [True, False, False, False]
        # 1 false acceptance, 3 actual negatives
        assert false_acceptance_rate(predicted, actual) == pytest.approx(1 / 3)

    def test_false_rejection_rate(self):
        predicted = [True, False, False, True]
        actual = [True, True, False, True]
        # 1 false rejection, 3 actual positives
        assert false_rejection_rate(predicted, actual) == pytest.approx(1 / 3)

    def test_far_no_negatives(self):
        assert false_acceptance_rate([True], [True]) == 0.0

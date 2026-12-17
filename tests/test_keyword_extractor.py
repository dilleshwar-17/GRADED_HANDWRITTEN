"""Tests for keyword extractor."""

import sys
from pathlib import Path

_PROJECT_ROOT = str(Path(__file__).resolve().parent.parent)
if _PROJECT_ROOT not in sys.path:
    sys.path.insert(0, _PROJECT_ROOT)

from app.orchestrator.keyword_extractor import extract_sa_keywords, extract_keywords_from_text, build_sa_keyword_prompt


def test_extract_keywords_from_text():
    """Test keyword extraction from text."""
    text = "A type of ML where the model is trained on labeled data with known inputs and outputs."
    keywords = extract_keywords_from_text(text, max_keywords=10)

    # Should contain key concepts
    assert "type" in keywords or "ml" in keywords
    assert "model" in keywords
    assert "trained" in keywords
    assert "labeled" in keywords
    assert "data" in keywords
    assert "inputs" in keywords
    assert "outputs" in keywords

    # Should not contain stop words
    assert "the" not in keywords
    assert "and" not in keywords
    assert "with" not in keywords
    assert "on" not in keywords
    assert "a" not in keywords
    assert "is" not in keywords


def test_extract_sa_keywords():
    """Test extracting SA keywords from answer key."""
    answer_key = {
        "Q21": {"type": "Short_Answer", "correct": "A type of ML where the model is trained on labeled data with known inputs and outputs."},
        "Q22": {"type": "Short_Answer", "correct": "Overfitting; the model has memorized the training data but failed to generalize."},
        "Q1": {"type": "MCQ", "correct": "B"},  # Should be ignored
        "Q35": {"type": "Short_Answer", "correct": "It transforms data into a higher-dimensional space to find a non-linear decision boundary."},
    }

    keywords = extract_sa_keywords(answer_key)

    assert "Q21" in keywords
    assert "Q22" in keywords
    assert "Q35" in keywords
    assert "Q1" not in keywords  # MCQ should be ignored

    # Check Q21 keywords
    q21_kw = keywords["Q21"]
    assert "supervised" in q21_kw or "labeled" in q21_kw or "ml" in q21_kw
    assert "model" in q21_kw
    assert "trained" in q21_kw
    assert "data" in q21_kw

    # Check Q22 keywords
    q22_kw = keywords["Q22"]
    assert "overfitting" in q22_kw
    assert "memorized" in q22_kw
    assert "training" in q22_kw
    assert "generalize" in q22_kw

    # Check Q35 keywords
    q35_kw = keywords["Q35"]
    assert "transforms" in q35_kw or "higher" in q35_kw or "dimensional" in q35_kw
    assert "non" in q35_kw or "linear" in q35_kw or "boundary" in q35_kw


def test_build_sa_keyword_prompt():
    """Test building SA keyword prompt."""
    sa_keywords = {
        "Q21": ["supervised", "learning", "labeled", "data"],
        "Q22": ["overfitting", "memorized", "training", "generalize"],
        "Q35": ["transforms", "higher", "dimensional", "space", "non", "linear", "boundary"],
    }

    prompt = build_sa_keyword_prompt(sa_keywords)

    assert "Q21: supervised, learning, labeled, data" in prompt
    assert "Q22: overfitting, memorized, training, generalize" in prompt
    assert "Q35: transforms, higher, dimensional, space, non, linear, boundary" in prompt

    # Check ordering
    lines = prompt.strip().split("\n")
    assert lines[0].startswith("Q21")
    assert lines[1].startswith("Q22")
    assert lines[2].startswith("Q35")


if __name__ == "__main__":
    test_extract_keywords_from_text()
    test_extract_sa_keywords()
    test_build_sa_keyword_prompt()
    print("All tests passed!")
"""Keyword extraction from answer key for short-answer grading.

Extracts key concepts from answer key text to enable keyword-based
matching against student handwritten responses.
"""

import re
from typing import Dict, List, Set

# Common stop words to filter out
STOP_WORDS: Set[str] = {
    "a", "an", "the", "and", "or", "but", "in", "on", "at", "to", "for",
    "of", "with", "by", "from", "as", "is", "was", "were", "been", "be",
    "are", "am", "has", "have", "had", "do", "does", "did", "will", "would",
    "should", "could", "may", "might", "must", "can", "shall", "that",
    "this", "these", "those", "it", "its", "they", "them", "their", "there",
    "here", "where", "when", "why", "how", "what", "which", "who", "whom",
    "i", "you", "he", "she", "we", "us", "me", "my", "your", "his", "her",
    "our", "not", "no", "yes", "if", "then", "else", "so", "than", "too",
    "very", "just", "only", "also", "even", "still", "back", "up", "down",
    "out", "over", "under", "again", "once", "more", "most", "some", "any",
    "all", "each", "every", "both", "few", "many", "much", "such", "own",
    "other", "another", "same", "different", "new", "old", "first", "last",
    "next", "previous", "following", "preceding", "above", "below", "between",
    "among", "through", "during", "before", "after", "since", "until", "while",
}


def extract_keywords_from_text(text: str, max_keywords: int = 10) -> List[str]:
    """Extract meaningful keywords from answer key text.

    Args:
        text: The correct answer text from answer key
        max_keywords: Maximum number of keywords to return

    Returns:
        List of lowercase keywords sorted by importance
    """
    if not text:
        return []

    # Split on common delimiters (semicolons, commas, periods)
    parts = re.split(r'[;,\.]', text)

    keywords = []
    for part in parts:
        part = part.strip()
        if not part:
            continue

        # Extract words, keep alphanumeric and hyphens
        words = re.findall(r'\b[\w\-]+\b', part.lower())

        for word in words:
            # Filter stop words, short words, and pure numbers
            if (word not in STOP_WORDS
                and len(word) > 2
                and not word.isdigit()
                and word not in keywords):
                keywords.append(word)

                if len(keywords) >= max_keywords:
                    break
        if len(keywords) >= max_keywords:
            break

    return keywords


def extract_sa_keywords(answer_key: Dict[str, Dict]) -> Dict[str, List[str]]:
    """Extract keywords for all short-answer questions from answer key.

    Args:
        answer_key: Dict mapping question_id (e.g., "Q21") to
                   {"type": "Short_Answer", "correct": "answer text"}

    Returns:
        Dict mapping question_id to list of keywords
    """
    sa_keywords = {}

    for qid, qdata in answer_key.items():
        if not qid.startswith('Q'):
            continue

        qnum = int(qid[1:]) if qid[1:].isdigit() else 0

        # Only process short-answer questions (Q21-Q35)
        if 21 <= qnum <= 35:
            correct_answer = qdata.get("correct", "")
            if isinstance(correct_answer, dict):
                correct_answer = correct_answer.get("correct", "") if "correct" in correct_answer else str(correct_answer)

            keywords = extract_keywords_from_text(correct_answer, max_keywords=15)
            sa_keywords[qid] = keywords

    return sa_keywords


def build_sa_keyword_prompt(sa_keywords: Dict[str, List[str]]) -> str:
    """Build a formatted prompt section for SA keywords.

    Args:
        sa_keywords: Dict mapping Q# to keyword lists

    Returns:
        Formatted string for inclusion in Vision AI prompt
    """
    lines = []
    for qid in sorted(sa_keywords.keys(), key=lambda x: int(x[1:])):
        keywords = sa_keywords[qid]
        lines.append(f"{qid}: {', '.join(keywords)}")
    return "\n".join(lines)
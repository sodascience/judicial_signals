"""Shared stylistic-feature extraction.

Used by 060_stylistic_extract_legacy.py (legacy classification pipeline) and
042_stylistic_extract_survival.py (survival cohort). Split out so both
compute word count / average word length identically rather than
maintaining two copies of the same regex.
"""

import re

WORD_PATTERN = re.compile(r"[^\W_]+(?:[-'][^\W_]+)*", flags=re.UNICODE)


def extract_stylistic_features(text: str) -> tuple[int, float]:
    """Return (word_count, avg_word_length). (0, 0.0) if no words found."""
    normalized_text = re.sub(r"\s+", " ", text).strip()
    if not normalized_text:
        return 0, 0.0

    words = WORD_PATTERN.findall(normalized_text)
    if not words:
        return 0, 0.0

    word_count = len(words)
    avg_word_length = sum(len(word) for word in words) / word_count

    return word_count, avg_word_length

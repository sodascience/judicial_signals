"""Shared text-eligibility check.

Used by 040_combine_dataset_legacy.py to exclude judgements with no
extractable full text from the analysis dataset up front, so every
downstream script in that legacy track (060, 070-073, 080 - all now
_legacy.py/.R, see docs/survival_migration.md) works from the same row
set. Previously only 060_stylistic_extract_legacy.py applied this check
(via its own separate WORD_PATTERN), which meant models joining against
its output silently ended up with fewer rows than models that didn't.
"""

import re
from typing import Optional

WORD_PATTERN = re.compile(r"[^\W_]+(?:[-'][^\W_]+)*", flags=re.UNICODE)


def has_usable_text(text: Optional[str]) -> bool:
    """True if `text` contains at least one extractable word."""
    if not text:
        return False
    return bool(WORD_PATTERN.search(text))

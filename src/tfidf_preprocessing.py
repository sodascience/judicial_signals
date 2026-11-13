"""Shared TF-IDF text-cleaning logic.

Used by 070_tfidf_preprocess_legacy.py (legacy classification pipeline) and
043_tfidf_preprocess_survival.py (survival cohort). Split out so both
apply identical cleaning rather than maintaining two copies.
"""

import re

# Legal stopwords
LEGAL_STOPWORDS = {
    # Courts/institutions/judges
    "rechtbank", "hof", "instantie", "rechter", "raadsheer", "enkelvoudig", "voorzieningenrechter", "kantonrechter",
    # Procedure
    "procedure", "zaak", "vonnis", "uitspraak", "artikel", "zaaknummer",
    # months
    "januari", "februari", "maart", "april", "mei", "juni", "juli", "augustus", "september", "oktober", "november", "december",
    # Procedural parties
    "verweerder", "gedaagde", "verzoeker", "verzoekster", "appellant", "appellante", "geïntimeerde", "eiser", "eiseres", "eisers",
}


def normalize_text(text: str) -> str:
    text = text.lower()
    text = ''.join(ch if (ch.isalpha() or ch.isspace()) else ' ' for ch in text)
    return re.sub(r'\s+', ' ', text).strip()


def clean_text(text: str) -> str:
    words = text.split()
    filtered = []

    for word in words:
        if len(word) < 4:  # Skip short words: van, het, een, art
            continue

        if word in LEGAL_STOPWORDS:
            continue

        if word.isdigit():  # Skip numbers: ID's, years, articles
            continue

        filtered.append(word)  # Keep original word (no stemming)

    return ' '.join(filtered)

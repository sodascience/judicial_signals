"""
Find judgement sentences containing a search term and legislation citing each judgement.

Inputs: cited judgement full text (022), legislation-to-ECLI links (011),
and the original legislation XML files. Output: one row per judgement, with
multiple documents and sentences collected in their respective columns. Set
SEARCH_TERM below before running the script. The CSV is saved in processed_data
as 099_<search_term>_citation_sentences.csv.
"""

# Change this word or phrase before running the script
SEARCH_TERM = "toelichting"

# step 0: set up libraries and directories

import re
import xml.etree.ElementTree as ET
from pathlib import Path

import polars as pl

JUDGEMENTS_CSV = Path("processed_data/022_judgement_cited_fulltext.csv")
LINKS_CSV = Path("processed_data/011_legislation_find_ecli.csv")
LEGISLATION_DIR = Path("raw_data/01_legislation")
OUTPUT_DIR = Path("processed_data")

# step 1: define patterns and text extraction functions

ecli_pattern = ( # ECLI specification: ECLI:[CC:][COURT:][YEAR[:LETTER/NUMBER]]
    r"ECLI:" # prefix
    r"(?:[A-Z]{2}[:;\s])?" # optional 2-char country code
    r"[A-Z]+[:;\s]\s*" # court code
    r"(?:\d{4}|[A-Z]{2}\d{4})" # year
     r"(?:[-:][A-Z0-9]+(?:[.\-][A-Z0-9]+)*)?" # case number
    r"(?!\w)" #stop at word boundary
)
# A period inside an ECLI, date, abbreviation, or section number is not a
# sentence boundary unless followed by whitespace and an uppercase letter.
SENTENCE_BREAK = re.compile(r"(?<=[.!?])\s+(?=[\"'«“(]*[A-ZÀ-ÖØ-Þ])")


def normalize_ecli(ecli: str) -> str:
    """Normalize a reference using the same steps as 011_legislation_find_ecli.py."""
    ecli = ecli.upper() #uppercase
    ecli = re.sub(r"\s+", ":", ecli) #remove whitespace with column
    ecli = ecli.replace(";", ":") #repair malformed separators
    ecli = re.sub(r"(\d{4})-([A-Z0-9])", r"\1:\2", ecli) #replace hyphen 
    ecli = re.sub(r":+", ":", ecli) #remove duplicate
    return ecli


def sentences(text: str) -> list[str]:
    """Split source text without inventing punctuation or changing case."""
    text = re.sub(r"\s+", " ", text).strip()
    return [part.strip() for part in SENTENCE_BREAK.split(text) if part.strip()]


def text_without_notes(element: ET.Element) -> str:
    """Exclude inline footnotes from a paragraph; their text is searched separately."""
    pieces = [element.text or ""]
    for child in element:
        if child.tag.split("}")[-1] != "noot":
            pieces.append(text_without_notes(child))
        pieces.append(child.tail or "")
    return "".join(pieces)


def citation_sentences(xml_path: Path) -> dict[str, list[str]]:
    """Find source sentences containing each ECLI, including footnotes."""
    root = ET.parse(xml_path).getroot()
    result: dict[str, list[str]] = {}
    for element in root.iter():
        if element.tag.split("}")[-1] not in {"al", "noot"}:
            continue
        for sentence in sentences(text_without_notes(element)):
            for match in re.finditer(ecli_pattern, sentence, flags=re.IGNORECASE | re.DOTALL):
                ecli = normalize_ecli(match.group())
                found = result.setdefault(ecli, [])
                if sentence not in found:
                    found.append(sentence)
    return result


# step 2: find matching judgement sentences and their legislative citations

def main() -> None:
    term = SEARCH_TERM.strip()
    if not term or not any(char.isalnum() for char in term):
        raise ValueError("SEARCH_TERM must contain at least one letter or number.")
    # Treat the input as literal text, not a regular expression. Avoid matching
    # the term as part of a longer word, while allowing multi-word phrases.
    word = re.compile(r"(?<!\w)" + re.escape(term) + r"(?!\w)", re.IGNORECASE)
    filename = re.sub(r"[^\w-]+", "_", term, flags=re.UNICODE).strip("_")
    output_csv = OUTPUT_DIR / f"099_{filename}_citation_sentences.csv"

    judgements = pl.read_csv(JUDGEMENTS_CSV, infer_schema_length=10000)
    links = pl.read_csv(LINKS_CSV, infer_schema_length=10000)
    judgement_sentences = {}
    for row in judgements.select("ecli", "uitspraak").iter_rows(named=True):
        matches = [s for s in sentences(row["uitspraak"] or "") if word.search(s)]
        if matches:
            judgement_sentences[row["ecli"].upper()] = list(dict.fromkeys(matches))

    grouped = {}
    missing_xml = []
    missing_citation_sentences = 0
    for link in links.iter_rows(named=True):
        publication = link["publication_id"]
        eclis = sorted(set((link["ecli"] or "").split(";")) & judgement_sentences.keys())
        if not eclis:
            continue
        xml_path = LEGISLATION_DIR / f"{publication}_enriched.xml"
        if not xml_path.is_file():
            missing_xml.append(publication)
            citation_map = {}
        else:
            citation_map = citation_sentences(xml_path)
        for ecli in eclis:
            references = citation_map.get(ecli, [])
            if not references:
                missing_citation_sentences += 1
            entry = grouped.setdefault(ecli, {"documents": [], "references": []})
            if publication not in entry["documents"]:
                entry["documents"].append(publication)
            for reference in references:
                # Identify the source when several documents cite the judgement.
                labelled_reference = f"[{publication}] {reference}"
                if labelled_reference not in entry["references"]:
                    entry["references"].append(labelled_reference)

    # step 3: save one row per judgement
    rows = [
        {
            "ecli": ecli,
            "legislative_document": "\n".join(entry["documents"]),
            "judgement_sentence_search_term": "\n".join(judgement_sentences[ecli]),
            "legislative_sentence_ecli": "\n".join(entry["references"]),
        }
        for ecli, entry in sorted(grouped.items())
    ]

    schema = {
        "ecli": pl.String,
        "legislative_document": pl.String,
        "judgement_sentence_search_term": pl.String,
        "legislative_sentence_ecli": pl.String,
    }
    result = pl.DataFrame(rows, schema=schema)
    output_csv.parent.mkdir(parents=True, exist_ok=True)
    result.write_csv(output_csv)
    print(f"Saved {len(result)} judgements to {output_csv}")
    print(f"Legislative documents: {len({doc for entry in grouped.values() for doc in entry['documents']})}")
    if missing_xml:
        print(f"Missing legislation XML files: {len(missing_xml)}")
    if missing_citation_sentences:
        print(f"Links without an extractable citation sentence: {missing_citation_sentences}")


if __name__ == "__main__":
    main()

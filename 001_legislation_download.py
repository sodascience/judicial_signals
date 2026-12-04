"""List Acts, AMvBs and ECLI-matching explanatory memoranda, then download their XML.

Input: overheid.nl SRU API.
Output: processed_data/001_legislation_download.csv,
- raw_data/001_legislation_download/staatsblad/*.xml,
- raw_data/001_legislation_download/memoranda/*.xml and logs/001_legislation_download_failed.log.

The ECLI flag reflects the SRU text-and-indexes search, not a full-text check.
Existing XML files are skipped.
"""


# step 0: set up libraries and directories

import time, random
from pathlib import Path
import requests, xml.etree.ElementTree as ET
import polars as pl

OUTPUT_CSV = Path("processed_data", "001_legislation_download.csv")
FAILED_LOG = Path("logs", "001_legislation_download_failed.log")
LEGISLATION_DIR = Path("raw_data", "001_legislation_download", "staatsblad")
MEMORANDA_DIR = Path("raw_data", "001_legislation_download", "memoranda")
TEST_YEAR = None
MAX_DOWNLOADS = None  # for testing: handled Acts, AMvBs and memoranda, separately

# step 1: configure SRU-queries

API_BASE = "https://repository.overheid.nl/sru"
QUERY = (
    'c.product-area=="officielepublicaties" '
    'AND w.publicatienaam=="Staatsblad" '
    f'AND dt.date>="{TEST_YEAR if TEST_YEAR is not None else 2013}-01-01" '
    f'AND dt.date<="{TEST_YEAR if TEST_YEAR is not None else 2025}-12-31"'
)
ECLI_QUERY = QUERY + ' AND cql.textAndIndexes ANY "ECLI"'
MEMORANDA_QUERY = (
    'c.product-area=="officielepublicaties" '
    'AND w.publicatienaam=="Kamerstuk" '
    'AND w.documenttitel all "memorie van toelichting" '
    'AND cql.textAndIndexes ANY "ECLI"'
)
PAGE_SIZE = 50
MAX_RETRIES = 3
NAMESPACES = {
    "dcterms": "http://purl.org/dc/terms/",
    "sru": "http://docs.oasis-open.org/ns/search-ws/sruResponse",
    "gzd": "http://standaarden.overheid.nl/sru",
    "c": "http://standaarden.overheid.nl/collectie/",
    "overheidwetgeving": "http://standaarden.overheid.nl/wetgeving/",
    "diag": "http://docs.oasis-open.org/ns/search-ws/diagnostic",
}

# step 2: read and paginate SRU records

def query_records(query: str, label: str, page_size: int = PAGE_SIZE, reported_counts=None):
    """Read paginated SRU records, retrying failed requests."""
    start_record = 1
    reported = None
    while True:
        params = {
            "operation": "searchRetrieve", "version": "2.0", "query": query,
            "recordSchema": "gzd", "maximumRecords": page_size, "startRecord": start_record,
        }
        for attempt in range(MAX_RETRIES + 1):
            time.sleep(random.uniform(0.5, 1.0))
            try:
                response = requests.get(API_BASE, params=params, timeout=30)
                response.raise_for_status()
                root = ET.fromstring(response.content)
                total = int(root.findtext("sru:numberOfRecords", namespaces=NAMESPACES))
                break
            except (requests.RequestException, ET.ParseError, TypeError, ValueError) as e:
                if attempt == MAX_RETRIES:
                    FAILED_LOG.parent.mkdir(parents=True, exist_ok=True)
                    with open(FAILED_LOG, "a", encoding="utf-8") as f:
                        f.write(f"{label}, startRecord {start_record}: {e}\n")
                    raise RuntimeError(f"{label}, startRecord {start_record} failed; CSV not written") from e
        if reported is None:
            reported = total
            if reported_counts is not None:
                reported_counts[label] = reported
        for record in root.findall(".//sru:record", NAMESPACES):
            yield record
        next_record = root.findtext("sru:nextRecordPosition", namespaces=NAMESPACES)
        if not next_record:
            break
        if not next_record.isdigit() or int(next_record) <= start_record:
            raise ValueError(f"{label}: invalid nextRecordPosition {next_record}")
        start_record = int(next_record)

# step 3: collect metadata and match memoranda by dossier

def read_staatsblad():
    """Read Staatsblad records and retain Acts and AMvBs with their dossiers."""
    publications = {}
    dossiers = {}
    other_type_count = 0
    reported_counts = {}

    for record in query_records(QUERY, "Staatsblad", reported_counts=reported_counts):
        original = record.find(".//gzd:originalData", NAMESPACES)
        if original is None:
            other_type_count += 1
            continue
        record_types = [e.text for e in original.findall(".//dcterms:type", NAMESPACES) if e.text]
        publication_type = next((value for value in record_types if value in ("Wet", "AMvB")), None)
        if not publication_type:
            other_type_count += 1
        identifier = original.findtext(".//dcterms:identifier", namespaces=NAMESPACES)
        if not publication_type or not identifier:
            continue
        if identifier not in publications:
            publications[identifier] = {
                "publication_id": identifier, "type": publication_type,
                "issued_date": original.findtext(".//dcterms:issued", namespaces=NAMESPACES),
                "short_title": original.findtext(".//dcterms:alternative", namespaces=NAMESPACES),
                "dossiers": set(), "staatsblad_has_ecli": False, "xml_url": None, "memoranda": {},
                "link_uncertain": False,
            }
        publication = publications[identifier]
        for item in original.findall(".//overheidwetgeving:behandeldDossier", NAMESPACES):
            dossier = (item.text or "").split(";", 1)[0].strip()
            if dossier:
                publication["dossiers"].add(dossier)
                dossiers.setdefault(dossier, set()).add(identifier)
    return publications, dossiers, other_type_count, reported_counts


def mark_ecli_publications(publications):
    """Mark publications returned by the Staatsblad ECLI search."""
    for record in query_records(ECLI_QUERY, "Staatsblad ECLI"):
        original = record.find(".//gzd:originalData", NAMESPACES)
        if original is not None:
            identifier = original.findtext(".//dcterms:identifier", namespaces=NAMESPACES)
            if identifier in publications:
                publications[identifier]["staatsblad_has_ecli"] = True
                publications[identifier]["xml_url"] = record.findtext(
                    ".//gzd:enrichedData//gzd:itemUrl[@manifestation='xml']", namespaces=NAMESPACES)


def find_memoranda():
    """Find ECLI-matching memorandum records and their metadata."""
    memoranda = []
    for record in query_records(MEMORANDA_QUERY, "Kamerstuk", page_size=1000):
        original = record.find(".//gzd:originalData", NAMESPACES)
        if original is None:
            continue
        title = original.findtext(".//overheidwetgeving:documenttitel", namespaces=NAMESPACES)
        if not title or "memorie van toelichting" not in title.casefold():
            continue
        dossier = original.findtext(".//overheidwetgeving:dossiernummer", namespaces=NAMESPACES)
        identifier = original.findtext(".//dcterms:identifier", namespaces=NAMESPACES)
        issued = original.findtext(".//dcterms:issued", namespaces=NAMESPACES)
        xml_url = record.findtext(".//gzd:enrichedData//gzd:itemUrl[@manifestation='xml']", namespaces=NAMESPACES)
        dossier_title = original.findtext(".//overheidwetgeving:dossiertitel", namespaces=NAMESPACES)
        memoranda.append((dossier, identifier, issued, xml_url, dossier_title))
    return memoranda


def link_memoranda_to_acts(publications, dossiers, memoranda):
    """Link memoranda by dossier and, for multi-dossier Acts, short title."""
    for dossier, identifier, issued, xml_url, dossier_title in memoranda:
        if identifier:
            for publication_id in dossiers.get(dossier, set()):
                publication = publications[publication_id]
                short_title = (publication["short_title"] or "").strip()
                if publication["type"] == "Wet" and (
                    len(publication["dossiers"]) == 1 or
                    (short_title and short_title.casefold() in (dossier_title or "").casefold())
                ):
                    publication["memoranda"][identifier] = (issued, xml_url)
    for publication in publications.values():
        if publication["type"] == "Wet" and len(publication["dossiers"]) > 1:
            publication["link_uncertain"] = not bool(publication["memoranda"])


def write_list(publications):
    """Save the publication and memorandum list to CSV."""
    rows = []
    for publication in publications.values():
        memoranda = sorted(publication["memoranda"].items())
        rows.append({
            "publication_id": publication["publication_id"], "type": publication["type"],
            "issued_date": publication["issued_date"],
            "dossiernummer": ";".join(sorted(publication["dossiers"])),
            "link_uncertain": publication["link_uncertain"],
            "staatsblad_has_ecli": publication["staatsblad_has_ecli"],
            "xml_url": publication["xml_url"],
            "memorandum_id": ";".join(identifier for identifier, _ in memoranda),
            "memorandum_issued_date": ";".join(date or "" for _, (date, _) in memoranda),
            "memorandum_xml_url": ";".join(url or "" for _, (_, url) in memoranda),
        })
    OUTPUT_CSV.parent.mkdir(parents=True, exist_ok=True)
    pl.DataFrame(rows, schema={"publication_id": pl.String, "type": pl.String,
        "issued_date": pl.String, "dossiernummer": pl.String, "link_uncertain": pl.Boolean,
        "staatsblad_has_ecli": pl.Boolean,
        "xml_url": pl.String, "memorandum_id": pl.String, "memorandum_issued_date": pl.String,
        "memorandum_xml_url": pl.String}).sort("publication_id").write_csv(OUTPUT_CSV)


def print_summary(publications, other_type_count, reported_counts, memoranda):
    """Print the publication and memorandum summary."""
    print(f"Acts and AMvBs {TEST_YEAR if TEST_YEAR is not None else '2013–2025'}: {len(publications)}")
    print(f"  of which Acts (Wet): {sum(p['type'] == 'Wet' for p in publications.values())}")
    print(f"  of which AMvBs: {sum(p['type'] == 'AMvB' for p in publications.values())}")
    print(f"  of which mentioning ECLI in their own text: {sum(p['staatsblad_has_ecli'] for p in publications.values())}")
    print(f"Acts with at least one memorandum mentioning ECLI: {sum(p['type'] == 'Wet' and bool(p['memoranda']) for p in publications.values())}")
    print(f"  memoranda linked to these Acts: {len({identifier for p in publications.values() if p['type'] == 'Wet' for identifier in p['memoranda']})}")
    multi_dossier = [p for p in publications.values() if p['type'] == 'Wet' and len(p['dossiers']) > 1]
    print(f"Acts with several dossiers: {len(multi_dossier)}")
    print(f"  matched by title: {sum(not p['link_uncertain'] for p in multi_dossier)}")
    print(f"  link uncertain: {sum(p['link_uncertain'] for p in multi_dossier)}")



# step 4: download helpers

def log_failure(message: str):
    """Append a failure to the download log."""
    FAILED_LOG.parent.mkdir(parents=True, exist_ok=True)
    with open(FAILED_LOG, "a", encoding="utf-8") as f:
        f.write(f"{message}\n")


def request_with_retry(url: str):
    """Request a URL with retries and log exhausted failures."""
    for attempt in range(MAX_RETRIES + 1):
        time.sleep(random.uniform(0.5, 1.0))
        try:
            response = requests.get(url, timeout=30)
            response.raise_for_status()
            return response
        except requests.RequestException as e:
            if attempt == MAX_RETRIES:
                log_failure(f"{url}: {e}")
                print(f"Failed: {url}: {e}")
                return None
            print(f"Retrying ({attempt + 1}/{MAX_RETRIES}): {url}: {e}")

# step 5: download and save the XML

def download_file(identifier: str, url: str, output_dir: Path) -> str:
    """Download one XML file unless it already exists."""
    out_path = output_dir / f"{identifier}_enriched.xml"
    if out_path.exists():
        return "skipped"
    if not url:
        log_failure(f"{identifier}: missing XML URL")
        return "failed"
    response = request_with_retry(url)
    if response is None:
        return "failed"
    try:
        output_dir.mkdir(parents=True, exist_ok=True)
        out_path.write_bytes(response.content)
        return "saved"
    except OSError as e:
        log_failure(f"{identifier}: {e}")
        return "failed"

# step 6: select and download records

def read_list():
    """Read back the saved publication and memorandum list."""
    return pl.read_csv(OUTPUT_CSV, schema_overrides={"publication_id": pl.String,
        "type": pl.String, "staatsblad_has_ecli": pl.Boolean, "xml_url": pl.String,
        "memorandum_id": pl.String, "memorandum_xml_url": pl.String})


def download_staatsblad_texts(df):
    """Download ECLI-matching Staatsblad texts within each type's limit."""
    counts = {"Wet": 0, "AMvB": 0}
    results = {"saved": 0, "skipped": 0, "failed": 0}

    for row in df.iter_rows(named=True):
        identifier, kind = row["publication_id"], row["type"]
        if not row["staatsblad_has_ecli"] or not identifier:
            continue
        if MAX_DOWNLOADS is not None and counts[kind] >= MAX_DOWNLOADS:
            continue
        counts[kind] += 1
        result = download_file(identifier, row["xml_url"], LEGISLATION_DIR)
        results[result] += 1
        print(f"[{counts[kind]}] {result}: {identifier}")
    return counts, results


def download_memoranda(df, results):
    """Download each distinct listed memorandum within the limit."""
    memoranda = {}
    for row in df.iter_rows(named=True):
        urls = (row["memorandum_xml_url"] or "").split(";")
        for index, memorandum in enumerate((row["memorandum_id"] or "").split(";")):
            memorandum = memorandum.strip()
            if memorandum:
                url = urls[index].strip() if index < len(urls) else ""
                if memorandum not in memoranda or not memoranda[memorandum]:
                    memoranda[memorandum] = url
    for identifier, url in list(memoranda.items())[:MAX_DOWNLOADS]:
        result = download_file(identifier, url, MEMORANDA_DIR)
        results[result] += 1
        print(f"[{sum(results.values())}] {result}: {identifier}")
    return len(memoranda) if MAX_DOWNLOADS is None else min(len(memoranda), MAX_DOWNLOADS)


def print_download_summary(counts, memorandum_count, results):
    """Print the download counts and any failure log location."""
    print(f"\nHandled Acts: {counts['Wet']}, AMvBs: {counts['AMvB']}, memoranda: {memorandum_count}")
    print(f"Downloaded: {results['saved']}, Skipped: {results['skipped']}, Failed: {results['failed']}")
    if results["failed"]:
        print(f"Errors logged to: {FAILED_LOG.resolve()}")


# step 7: main function

def main():
    """Run the listing and download steps in order."""
    print("Running 001: listing Acts, AMvBs and memoranda...")
    publications, dossiers, other_type_count, reported_counts = read_staatsblad()
    mark_ecli_publications(publications)
    memoranda = find_memoranda()
    link_memoranda_to_acts(publications, dossiers, memoranda)
    write_list(publications)
    print_summary(publications, other_type_count, reported_counts, memoranda)

    print("\nDownloading legislation and memoranda...")
    df = read_list()
    counts, results = download_staatsblad_texts(df)
    memorandum_count = download_memoranda(df, results)
    print_download_summary(counts, memorandum_count, results)


if __name__ == "__main__":
    main()
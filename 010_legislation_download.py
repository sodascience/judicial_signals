"""
Downloading legislation XML files from officielepublicaties.nl

What this script does:
1) Set-ups the SRU query for Dutch legislation (published in Staatsblad) containing an ECLI reference
2) Finding the enriched data by using an XML item 'enrichedData' (or: XML file containing full text)
3) Downloads enriched XML file to raw_data/01_legislation
4) Records each publication's own issued date (dcterms:issued), needed downstream to compute a
   judgement's time-to-citation. This date is only present in the SRU response parsed here -
   the enriched/xml manifestation saved to raw_data does not carry it (it only points to a
   separate metadata file), so it has to be captured at download time rather than re-parsed later.

Skips those already saved

Output:
    raw_data/01_legislation/*.xml
    processed_data/010_legislation_download.csv  (columns: publication_id, issued_date, type)
"""

# step 0: set up libraries and directories

import time, random
from pathlib import Path
import requests, xml.etree.ElementTree as ET
import polars as pl

OUTPUT_DIR = Path("raw_data", "01_legislation")
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
FAILED_LOG = Path("logs", "010_failed_downloads.log")
OUTPUT_CSV = Path("processed_data", "010_legislation_download.csv")

# step 1: configure SRU-query

API_BASE = "https://repository.overheid.nl/sru"

QUERY = (
    'c.product-area=="officielepublicaties" '
    'AND w.publicatienaam=="Staatsblad" '
    'AND cql.textAndIndexes ANY "ECLI" ' #LJN is op 28 juni 2013 vervangen # tried it now without LJN
    'AND dt.date>="2013-01-01" '
    'AND dt.date<="2025-12-31" ' 
)

PAGE_SIZE = 50
MAX_DOWNLOADS = 2000

NAMESPACES = {
    #potentially "overheidswet": "http://standaarden.overheid.nl/wetgeving",
    "dcterms": "http://purl.org/dc/terms/",
    "sru": "http://docs.oasis-open.org/ns/search-ws/sruResponse",
    "gzd": "http://standaarden.overheid.nl/sru",
    "c": "http://standaarden.overheid.nl/collectie/",
}

#prefixed in output instead of ns01/ns1
ET.register_namespace("gzd", NAMESPACES["gzd"])
ET.register_namespace("sru", NAMESPACES["sru"])
ET.register_namespace("dcterms", NAMESPACES["dcterms"])

#step 2: find the XML itemurl in enrichedData

def save_enriched(identifier: str, enriched: ET.Element) -> str:
    """Download and save enriched XML if contains ECLI. 
    Returns: 'saved', 'skipped', or 'failed'
    """
    out_path = OUTPUT_DIR / f"{identifier}_enriched.xml"
    
    if out_path.exists():
        return "skipped"
    
    item_urls = enriched.findall(".//gzd:itemUrl[@manifestation='xml']", NAMESPACES)
    if not item_urls:
        return "failed"
    
    xml_url = item_urls[0].text
    if not xml_url:
        return "failed"
    
    try:
        response = requests.get(xml_url, timeout=30)
        response.raise_for_status()
        
        out_path.write_bytes(response.content)
        return "saved"
    
    except Exception as e:
        with open(FAILED_LOG, 'a') as f:
            f.write(f"{identifier}: {e}\n")
        return "failed"


# step 3: download and process records

def main():
    print("Downloading legislation...\n")

    count = 0
    failed = 0
    date_rows = []

    start_record = 1
    while True:
        params = {
            "operation": "searchRetrieve",
            "version": "2.0",
            "query": QUERY,
            "recordSchema": "gzd",
            "maximumRecords": PAGE_SIZE,
            "startRecord": start_record,
        }
        
        try:
            response = requests.get(API_BASE, params=params, timeout=30)
            response.raise_for_status()
            root = ET.fromstring(response.text)
            
            # Get total records found by API
            num_records = root.findtext(".//sru:numberOfRecords", namespaces=NAMESPACES)
            if num_records and start_record == 1:
                print(f"Total records found: {num_records}\n")

            for record in root.findall(".//sru:record", NAMESPACES):
                content_area = record.findtext(".//c:content-area", namespaces=NAMESPACES)
                identifier = record.findtext(".//dcterms:identifier", namespaces=NAMESPACES)
                
                if not content_area or not content_area.startswith("officielepublicaties/stb"):
                    continue

                enriched = record.find(".//gzd:enrichedData", namespaces=NAMESPACES)
                if not identifier or enriched is None:
                    continue

                issued_date = record.findtext(".//dcterms:issued", namespaces=NAMESPACES)
                publication_type = record.findtext(".//gzd:originalData//dcterms:type[@scheme='OVERHEIDop.Staatsblad']", namespaces=NAMESPACES)
                date_rows.append({"publication_id": identifier, "issued_date": issued_date, "type": publication_type})

                result = save_enriched(identifier, enriched)
                
                if result == "saved":
                    count += 1
                    print(f"[{count}] saved: {identifier}")
                elif result == "skipped":
                    print(f"[{count + failed}] skipped: {identifier}")
                else:  # failed
                    failed += 1
                    print(f"[{count + failed}] failed: {identifier}")

                if count >= MAX_DOWNLOADS:
                    break

            if count >= MAX_DOWNLOADS:
                break

            next_record = root.findtext(".//sru:nextRecordPosition", namespaces=NAMESPACES)
            if not next_record:
                break
            start_record = int(next_record)
            time.sleep(random.uniform(0.5, 1.0))

        except Exception as e:
            print(f"Error: {e}")
            break

    print(f"\nDownloaded: {count}, Failed: {failed}")
    if failed > 0:
        print(f"Errors logged to: {FAILED_LOG.resolve()}")

    if date_rows:
        OUTPUT_CSV.parent.mkdir(parents=True, exist_ok=True)
        pl.DataFrame(date_rows).unique(subset=["publication_id"]).write_csv(OUTPUT_CSV)
        print(f"Saved {len(date_rows)} publication dates to {OUTPUT_CSV}")


#If this file is run directly (not imported), execute function main()
if __name__ == "__main__":
    main()

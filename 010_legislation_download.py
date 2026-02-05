"""
Downloading legislation XML files from officielepublicaties.nl

What this script does:
1) Set-ups the SRU query for Dutch legislation (published in Staatsblad) containing an ELCI/LJN reference
2) Finding the enriched data by using an XML item 'enrichedData' (or: XML file containing full text)
3) Downloads enriched XML file to raw_data/01_legislation

skips those already saved

"""

# step 0: set up libraries and directories 

import time, random 
from pathlib import Path
import requests, xml.etree.ElementTree as ET

OUTPUT_DIR = Path("raw_data", "01_legislation")
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
FAILED_LOG = Path("logs", "010_failed_downloads.log")

# step 1: configure SRU-query

API_BASE = "https://repository.overheid.nl/sru"

QUERY = (
    'c.product-area=="officielepublicaties" '
    'AND w.publicatienaam=="Staatsblad" '
    'AND cql.textAndIndexes ANY "ECLI LJN" ' #LJN is op 28 juni 2013 vervangen 
    'AND dt.date>="1994-01-01" ' # inwerkingtreding eerste en tweede tranche awb
    'AND dt.date<="2026-01-01" ' 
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
    """Download and save enriched XML if contains ECLI/LJN. 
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
        xml_text = response.text
        
        if "ECLI" not in xml_text and "LJN" not in xml_text:
            return "failed"
        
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


#If this file is run directly (not imported), execute function main()
if __name__ == "__main__":
    main()

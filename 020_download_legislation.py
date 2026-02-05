"""
DOWNLOADING LEGISLATION FROM THE DUTCH GOVERNEMT REPOSITORY

WHAT THIS SCRIPT DOES:
1) Configuring SRU-query (and finding the meta-data?)
2) Finding the enriched Data using an XML item 'enrichedData' 
3) Downloads the enriched data and saves it to data/legislation/raw

The parameters are set on:
- officielepublicaties
- Staatsblad & Staatscourant
- Textfilter: ECLI NJN

TWO OPTIONS: 

1) Use ECLI NUMBERS to find the specific legislation that it relates to. But how to filter out what is relevant mention of legislation, and when not? Also, very likely most mentions of legislation is not relevant. While meanwhile, legislative changes may be initiated based on court judgements that are not linked. 
2) Search for legislation matching any of my ECLI's in part 1. 

"""
# Step 0: import libraries and set-up

import time, random #TIME AND RANDOM IS NOT YET INCORPORATED 
from pathlib import Path
import requests, xml.etree.ElementTree as ET

OUTPUT_DIR = Path("raw_data", "legislation")
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
FAILED_LOG = Path("logs", "020_failed_downloads.log")

# Step 1: Configure SRU-query

API_BASE = "https://repository.overheid.nl/sru"

QUERY = (
    'c.product-area=="officielepublicaties" '
    'AND w.publicatienaam=="Staatsblad" '
    'AND cql.textAndIndexes ANY "ECLI LJN" '
    'AND dt.date>="2002-01-01" ' #publicatiedatum
    'AND dt.date<="2026-12-31" '
)
    #OR #w.publicatienaam=="Staatscourant)" ' 
    #'AND (dt.type=="Wet" OR dt.type=="AMvB" OR dt.type=="algemeen verbindend voorschrift (ministeriële regeling)") ' THIS DOES NOT SEEM TO WORK AS 'WET" IS NOT UDNER DT.TYPE BUT UNDER <dc:type>Wet</dc/:type>.
        # AND cql.textAndIndexes ANY "ECLI LJN" #is this only for the meta-data or the enriched data??
        #'OR cql.textAndIndexes="Hoge Raad" '
        #'OR cql.textAndIndexes="Centrale Raad van Beroep" '
        #'OR cql.textAndIndexes="Raad van State" since I'm getting Raad van State gehoord' 
        #'OR cql.textAndIndexes="College van Beroep voor het bedrijfsleven" '

PAGE_SIZE = 250
MAX_DOWNLOADS = 250

NAMESPACES = {
    "overheidswet": "http://standaarden.overheid.nl/wetgeving",
    "dcterms": "http://purl.org/dc/terms/",
    "cd": "http://standaarden.overheid.nl/cup/data", 
    "sru": "http://docs.oasis-open.org/ns/search-ws/sruResponse",
    "gzd": "http://standaarden.overheid.nl/sru",
    "diag": "http://docs.oasis-open.org/ns/search-ws/diagnostic",
    "facet": "http://docs.oasis-open.org/ns/search-ws/facetedResults", 
    "c": "http://standaarden.overheid.nl/collectie/",
} # Namespaces zijn gekoppeld aan korte prefixen, om XML elementen op te halen en correct te interpreteren bij parsen en XPath-query's. 

# Human-friendly prefixes in output instead of ns0/ns1
ET.register_namespace("gzd", NAMESPACES["gzd"])
ET.register_namespace("sru", NAMESPACES["sru"])
ET.register_namespace("dcterms", NAMESPACES["dcterms"])

# Step 2: Find the XML itemUrl in enrichedData
def save_enriched(identifier: str, enriched: ET.Element) -> bool:
    item_urls = enriched.findall(".//gzd:itemUrl[@manifestation='xml']", NAMESPACES)
    if not item_urls:
        print(f"✗ No XML URL found for {identifier}")
        return False
    
    xml_url = item_urls[0].text
    if not xml_url:
        print(f"✗ Empty XML URL for {identifier}")
        return False
    
    # Download XML and check for ECLI or LJN
    try:
        response = requests.get(xml_url, timeout=30)
        response.raise_for_status()
        xml_content = response.content
        xml_tree = ET.fromstring(xml_content)
        xml_text = response.text if hasattr(response, 'text') else xml_content.decode('utf-8', errors='ignore')
        # Check for ECLI or LJN anywhere in the XML text
        
        if "ECLI" not in xml_text and "LJN" not in xml_text:
            print(f"✗ Skipped {identifier}: no ECLI or LJN in enriched XML")
            return False
        out_path = OUTPUT_DIR / f"{identifier}_enriched.xml"
        out_path.write_bytes(xml_content)
        return True
    
    except Exception as e:
        print(f"✗ Error downloading {identifier}: {e}")
        return False

def main() -> None:
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    print("\nDownloading...\n")
    start_record = 1
    successful = 0
    failed = 0
    failed_enriched = []
    total_processed = 0
    filtered_out = 0

    while True:
        # Fetch page
        params = {
            "operation": "searchRetrieve",
            "version": "2.0",
            "query": QUERY,
            "recordSchema": "gzd",
            "maximumRecords": PAGE_SIZE,
            "startRecord": start_record,
        }
        response = requests.get(API_BASE, params=params, timeout=30)
        response.raise_for_status()
        root = ET.fromstring(response.text)

        total_available = root.findtext(".//sru:numberOfRecords", namespaces=NAMESPACES)
        if total_available is not None and start_record == 1:
            print(f"Total available records = {total_available}")

        #Step 3: Save enrichedData elements
        for record in root.findall(".//sru:record", NAMESPACES):
            content_area = record.findtext(".//c:content-area", namespaces=NAMESPACES)
            identifier = record.findtext(".//dcterms:identifier", namespaces=NAMESPACES)
            
            if not content_area or not content_area.startswith("officielepublicaties/stb"): ##or content_area.startswith("officielepublicaties/stcrt")
                filtered_out += 1
                print(f"[FILTERED] {identifier}: content_area={content_area}")
                continue ## WHY DO I HAVE TWO TIMES STCRT AND STB , HERE AND IN THE QUERY?

            enriched = record.find(".//gzd:enrichedData", namespaces=NAMESPACES)
            if not identifier or enriched is None:
                continue

            total_processed += 1
            if save_enriched(identifier, enriched):
                print(f"[{total_processed}] saved")
                successful += 1
            else:
                print(f"[{total_processed}] fail")
                failed += 1
                failed_enriched.append(identifier)

            if successful + failed >= MAX_DOWNLOADS:
                break

        if successful + failed >= MAX_DOWNLOADS:
            break

        next_record = root.findtext(".//sru:nextRecordPosition", namespaces=NAMESPACES)
        if not next_record:
            break
        start_record = int(next_record)

    # Print summary
    print("\nDone.")
    print(f"Sucessful download={successful} Failed download={failed} Filtered out={filtered_out}")
    print(f"dir={OUTPUT_DIR.resolve()}")
    if failed_enriched:
        print(f"failed log: {FAILED_LOG}")

if __name__ == "__main__":
    main()

"""
Helper module for extracting metadata from Dutch court judgement XML files.

Provides reusable functions for extracting ECLI, creator, dates, procedures, 
spatial location, subject, and references from rechtspraak.nl XML files.

This module centralizes metadata extraction logic so changes only need to be 
made in one place for both 021 and 031 workflows.
"""

import xml.etree.ElementTree as ET
from pathlib import Path
from typing import Dict, Optional, List

# Define namespaces for rechtspraak.nl XML files
NAMESPACES = {
    'dcterms': 'http://purl.org/dc/terms/',
    'psi': 'http://psi.rechtspraak.nl/',
    'rdfs': 'http://www.w3.org/2000/01/rdf-schema#',
    'rdf': 'http://www.w3.org/1999/02/22-rdf-syntax-ns#',
    'rechtspraak': 'http://www.rechtspraak.nl/schema/rechtspraak-1.0'
}


def extract_all_text(element: ET.Element) -> str:
    """Extract all text content from an XML element."""
    return ''.join(element.itertext()).strip()


def find_element_text(root: ET.Element, tag: str, namespace: Optional[str] = None) -> Optional[str]:
    """Find first element by tag and return its text content."""
    if namespace:
        ns_tag = f"{{{namespace}}}{tag}"
    else:
        ns_tag = tag
    
    elem = root.find(f".//{ns_tag}")
    if elem is not None:
        return extract_all_text(elem)
    return None


def find_all_element_text(root: ET.Element, tag: str, namespace: Optional[str] = None) -> List[str]:
    """Find all elements by tag and return their text content."""
    if namespace:
        ns_tag = f"{{{namespace}}}{tag}"
    else:
        ns_tag = tag
    
    elements = root.findall(f".//{ns_tag}")
    return [extract_all_text(elem) for elem in elements if elem.text]


def extract_ecli(xml_path: Path) -> Optional[str]:
    """Extract ECLI identifier from dcterms:identifier."""
    try:
        tree = ET.parse(xml_path)
        root = tree.getroot()
        ecli = find_element_text(root, 'identifier', NAMESPACES['dcterms'])
        return ecli if ecli and ecli.startswith('ECLI:') else None
    except Exception as e:
        print(f"Error extracting ECLI from {xml_path}: {e}")
        return None


def extract_creator(xml_path: Path) -> Optional[str]:
    """Extract creator (court/institution) from dcterms:creator."""
    try:
        tree = ET.parse(xml_path)
        root = tree.getroot()
        return find_element_text(root, 'creator', NAMESPACES['dcterms'])
    except Exception as e:
        print(f"Error extracting creator from {xml_path}: {e}")
        return None


def extract_decision_date(xml_path: Path) -> Optional[str]:
    """Extract the judgement's decision date from dcterms:date.

    NOT dcterms:issued, which is this document's publication date to the
    open-data feed - confirmed directly against live examples (e.g.
    ECLI:NL:RBMNE:2021:6991: decided 2021-10-11 per dcterms:date, but not
    published until 2026-09-01 per dcterms:issued, a ~5-year lag). A
    judgement's entry into the survival cohort must be its decision date;
    using the publication date understates every judgement's time-at-risk
    and can, for long-lag cases, push the entry date past STUDY_END_DATE
    entirely. See docs/survival_migration.md.
    """
    try:
        tree = ET.parse(xml_path)
        root = tree.getroot()
        return find_element_text(root, 'date', NAMESPACES['dcterms'])
    except Exception as e:
        print(f"Error extracting decision date from {xml_path}: {e}")
        return None


def extract_procedure(xml_path: Path) -> Optional[str]:
    """Extract procedure type from psi:procedure."""
    try:
        tree = ET.parse(xml_path)
        root = tree.getroot()
        return find_element_text(root, 'procedure', NAMESPACES['psi'])
    except Exception as e:
        print(f"Error extracting procedure from {xml_path}: {e}")
        return None


def extract_spatial(xml_path: Path) -> Optional[str]:
    """Extract sitting location (zittingsplaats) from dcterms:spatial."""
    try:
        tree = ET.parse(xml_path)
        root = tree.getroot()
        return find_element_text(root, 'spatial', NAMESPACES['dcterms'])
    except Exception as e:
        print(f"Error extracting spatial from {xml_path}: {e}")
        return None


def extract_subject(xml_path: Path) -> Optional[str]:
    """Extract legal field (Rechtsgebied) from dcterms:subject."""
    try:
        tree = ET.parse(xml_path)
        root = tree.getroot()
        return find_element_text(root, 'subject', NAMESPACES['dcterms'])
    except Exception as e:
        print(f"Error extracting subject from {xml_path}: {e}")
        return None


def extract_references(xml_path: Path) -> Optional[str]:
    """Extract all law references from dcterms:references."""
    try:
        tree = ET.parse(xml_path)
        root = tree.getroot()
        refs = find_all_element_text(root, 'references', NAMESPACES['dcterms'])
        return '; '.join(refs) if refs else None
    except Exception as e:
        print(f"Error extracting references from {xml_path}: {e}")
        return None


def extract_judgement_metadata(xml_path: Path) -> Dict:
    return {
        'ecli': extract_ecli(xml_path),
        'creator': extract_creator(xml_path),
        'decision_date': extract_decision_date(xml_path),
        'procedure': extract_procedure(xml_path),
        'spatial': extract_spatial(xml_path),
        'subject': extract_subject(xml_path),
        'references': extract_references(xml_path),
    }


def extract_full_text(xml_path: Path) -> str: ## OLD CODE
    try:
        tree = ET.parse(xml_path)
        root = tree.getroot()
        return extract_all_text(root)
    except Exception as e:
        print(f"Error extracting full text from {xml_path}: {e}")
        return ""


def extract_rdf_metadata(xml_path: Path) -> str:
    """Extract text from RDF metadata section."""
    try:
        tree = ET.parse(xml_path)
        root = tree.getroot()
        rdf_elem = root.find(f".//{{{NAMESPACES['rdf']}}}RDF")
        if rdf_elem is not None:
            return extract_all_text(rdf_elem)
        return ""
    except Exception as e:
        print(f"Error extracting RDF metadata from {xml_path}: {e}")
        return ""


def extract_inhoudsindicatie(xml_path: Path) -> str:
    """Extract text from inhoudsindicatie section."""
    try:
        tree = ET.parse(xml_path)
        root = tree.getroot()
        inhoud_elem = root.find(f".//{{{NAMESPACES['rechtspraak']}}}inhoudsindicatie")
        if inhoud_elem is not None:
            return extract_all_text(inhoud_elem)
        return ""
    except Exception as e:
        print(f"Error extracting inhoudsindicatie from {xml_path}: {e}")
        return ""


def extract_uitspraak(xml_path: Path) -> str:
    """Extract text from uitspraak section."""
    try:
        tree = ET.parse(xml_path)
        root = tree.getroot()
        uitspraak_elem = root.find(f".//{{{NAMESPACES['rechtspraak']}}}uitspraak")
        if uitspraak_elem is not None:
            return extract_all_text(uitspraak_elem)
        return ""
    except Exception as e:
        print(f"Error extracting uitspraak from {xml_path}: {e}")
        return ""

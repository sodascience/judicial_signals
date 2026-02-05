"""XML parsing utilities for legislation documents."""

import xml.etree.ElementTree as ET


def extract_namespace(root):
    """Extract namespace URI from XML root element, or None if no namespace."""
    if root.tag.startswith("{"):
        return root.tag.split("}")[0].strip("{")
    return None


def extract_all_text(elem):
    """Recursively extract and concatenate all text from an element and its children."""
    parts = []
    if elem.text:
        parts.append(elem.text.strip())
    for child in elem:
        parts.append(extract_all_text(child))
        if child.tail:
            parts.append(child.tail.strip())
    return " ".join(p for p in parts if p)

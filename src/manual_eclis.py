"""Parser for the manually curated cited-ECLI list (manual_data/020_judgement_manual_eclis.txt)."""

import re

PUBLICATION_ID = re.compile(r"^stb-\d{4}-\d+$")
SEPARATOR = re.compile(r"\s+:\s+")


def parse_manual_ecli_list(text: str) -> dict[str, set[str]]:
    """Parse lines of `<ECLI> : <pub id> [& <pub id> ...]` into {ecli: {source, ...}}.

    A bare ECLI (no ` : `) gets the source 'manual', i.e. undated. Blank lines
    and lines starting with '#' are skipped. Raises ValueError on a malformed
    line rather than silently dropping a citation.
    """
    result: dict[str, set[str]] = {}
    for number, raw in enumerate(text.splitlines(), start=1):
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        parts = SEPARATOR.split(line)
        ecli = parts[0].strip()
        if not ecli.startswith("ECLI:") or len(parts) > 2:
            raise ValueError(f"manual ECLI list line {number}: cannot parse {raw!r}")
        if len(parts) == 1:
            sources = {"manual"}
        else:
            sources = {p.strip() for p in parts[1].split("&")}
            bad = [p for p in sources if not PUBLICATION_ID.match(p)]
            if bad:
                raise ValueError(f"manual ECLI list line {number}: bad publication id {bad} in {raw!r}")
        result.setdefault(ecli, set()).update(sources)
    return result

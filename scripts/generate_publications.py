#!/usr/bin/env python3
"""Generate website journal articles from the read-only links/my-cv repository.

Zotero supplements missing DOI metadata. CV citations take precedence; existing
website-only entries and supplementary links are retained by default.
"""
from __future__ import annotations

import argparse
import html
import re
from collections import defaultdict
from copy import deepcopy
from pathlib import Path

from cv_publications import load_cv_publications, matches
from publication_utils import (
    CV_ROOT, ROOT, KNOWLEDGE_DIR, DOI_LINK_RE,
    GENERATED_PUBLICATIONS, WEBSITE_PUBLICATIONS, OVERRIDES,
    extract_year, item_record, load_yaml, normalize_doi, publication_period,
    selected_zotero_items, write_yaml,
)


PERIOD_OPEN_DEFAULTS = {
    "2020-present": True, "2014-2019": False, "2004-2013": False,
    "1999-2002": False, "1994-1996": False,
}


def generate_data(cv: list[dict], current_data: dict, zotero: list[dict],
                  overrides: dict) -> dict:
    current = []
    for period in current_data.get("periods", []):
        current.extend(period.get("entries_html", []))
    by_title = defaultdict(list)
    for record in zotero:
        by_title[record["title_norm"]].append(record)
    used = set()
    rows = []
    # website_entries metadata is reconstructed without writing temporary files.
    existing = []
    for text in current:
        doi = DOI_LINK_RE.search(text)
        existing.append({"entry_html": text, "doi": normalize_doi(doi.group(1)) if doi else "",
                         "year": extract_year(text)})
    for record in cv:
        citation = record["entry_html"]
        if not record["doi"]:
            supplements = by_title.get(record["title_norm"], [])
            dois = {r["doi"] for r in supplements if r["doi"] and r["year"] == record["year"]}
            if len(dois) == 1:
                doi = html.escape(dois.pop(), quote=True)
                citation += f' <a class="text-link" href="https://doi.org/{doi}" target="_blank" rel="noreferrer">DOI</a>'
        for index, entry in enumerate(existing):
            if matches(record, entry):
                used.add(index)
                # Preserve website press links/notes after its DOI citation.
                anchor = re.search(r'<a\b[^>]*href=["\']https?://(?:dx\.)?doi\.org/[^>]+>.*?</a>', entry["entry_html"], re.I)
                if anchor:
                    extra = entry["entry_html"][anchor.end():].strip()
                    if extra and extra != ".":
                        citation += " " + extra
        rows.append({"year": record["year"], "entry_html": citation})
    if overrides.get("include_unmatched_current_articles", True):
        rows.extend(entry for index, entry in enumerate(existing) if index not in used)
    rows.sort(key=lambda row: -(row["year"] or 0))
    grouped = defaultdict(list)
    for row in rows:
        grouped[publication_period(row["year"])].append(row["entry_html"])
    return {"hero": deepcopy(current_data.get("hero", {})), "periods": [
        {"label": label, "open": PERIOD_OPEN_DEFAULTS.get(label, False), "entries_html": entries}
        for label, entries in grouped.items()
    ]}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=GENERATED_PUBLICATIONS)
    args = parser.parse_args()
    try:
        cv = load_cv_publications()
    except (OSError, ValueError) as error:
        parser.error(f"Cannot read authoritative CV publications: {error}")
    # Use the maintained legacy file for site-specific presentation and additions;
    # never feed generated output back into itself.
    current = load_yaml(WEBSITE_PUBLICATIONS, {})
    zotero = [item_record(item) for item in selected_zotero_items()]
    generated = generate_data(cv, current, zotero, load_yaml(OVERRIDES, {}))
    # Do not allow an output argument to write into the read-only source trees.
    output = args.output.resolve()
    if any(output.is_relative_to(path.resolve()) for path in (ROOT / "links", CV_ROOT, KNOWLEDGE_DIR)):
        parser.error("Output must be outside the read-only links/, CV, and knowledge/ trees")
    write_yaml(output, generated)
    print(f"CV journal articles: {len(cv)}")
    print(f"Supplementary Zotero records: {len(zotero)}")
    print(f"Generated website entries: {sum(len(p['entries_html']) for p in generated['periods'])}")
    print(f"Wrote {args.output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

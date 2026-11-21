#!/usr/bin/env python3
"""Check active website publication coverage against links/my-cv (primary).

Zotero coverage is supplementary information and never a completeness criterion.
"""
from __future__ import annotations

import argparse
from pathlib import Path

from cv_publications import load_cv_publications, matches
from publication_utils import (
    GENERATED_PUBLICATIONS, item_record, publication_period,
    selected_zotero_items, website_entries,
)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--website", type=Path, default=GENERATED_PUBLICATIONS)
    args = parser.parse_args()
    try:
        cv = load_cv_publications()
    except (OSError, ValueError) as error:
        parser.error(f"Cannot read authoritative CV publications: {error}")
    if not args.website.is_file():
        parser.error(f"Website data not found: {args.website}")
    website = website_entries(args.website)
    zotero = [item_record(item) for item in selected_zotero_items()]
    missing = [r for r in cv if not any(matches(r, w) for w in website)]
    cv_only = [r for r in cv if not any(matches(r, z) for z in zotero)]
    conflicts = []
    for record in cv:
        for supplement in zotero:
            if matches(record, supplement) and (
                record["year"] != supplement["year"] or
                (record["doi"] and supplement["doi"] and record["doi"] != supplement["doi"])
            ):
                conflicts.append({**record, "title": (
                    f"{record['title']} | Zotero year={supplement['year']} "
                    f"DOI={supplement['doi'] or 'NO DOI'}; CV takes precedence"
                )})
    additional = [w for w in website if not any(matches(r, w) for r in cv)]
    duplicates = [r for r in cv if sum(matches(r, w) for w in website) > 1]
    periods = [w for w in website if w["period"] != publication_period(w["year"])]
    order = [w for before, w in zip(website, website[1:])
             if (w["year"] or 0) > (before["year"] or 0)]
    print(f"Primary CV journal articles: {len(cv)}")
    print(f"Website entries ({args.website}): {len(website)}")
    print(f"Supplementary Zotero records: {len(zotero)}")
    for label, rows in [
        ("CV publications missing from website", missing),
        ("CV publications absent from Zotero (informational)", cv_only),
        ("CV/Zotero metadata conflicts (CV takes precedence)", conflicts),
        ("Additional website entries retained for review", additional),
        ("Duplicate CV publications on website", duplicates),
        ("Website period grouping issues", periods),
        ("Website reverse-year order issues", order),
    ]:
        print(f"\n{label}: {len(rows)}")
        for row in rows:
            print(f"- {row['year']} | {row['doi'] or 'NO DOI'} | {row.get('title', row.get('entry_html', ''))}")
    return int(bool(missing or duplicates or periods or order))


if __name__ == "__main__":
    raise SystemExit(main())

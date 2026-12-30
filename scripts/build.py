"""Rebuild data/states.json and the README tables from data/states.csv.

    python scripts/build.py           write the files
    python scripts/build.py --check   fail if they're out of date

Edit data/states.csv, then run this. Standard library only.
"""

import csv
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CSV, JSON, README = ROOT / "data/states.csv", ROOT / "data/states.json", ROOT / "README.md"
FREE = {"yes": "Yes", "limited": "Limited", "account": "With account", "no": "No", "unclear": "Unclear"}
USUAL = "Secretary of State"


def load():
    with CSV.open(newline="", encoding="utf-8") as file:
        rows = list(csv.DictReader(file))
    problems = []
    if len(rows) != 51 or len({r["code"] for r in rows}) != 51:
        problems.append("expected 51 rows with unique codes")
    if [r["state"] for r in rows] != sorted(r["state"] for r in rows):
        problems.append("rows must be in state-name order")
    for row in rows:
        for column in ("registry_url", "ucc_url"):
            if not re.fullmatch(r"https://[^\s|]+", row[column]):
                problems.append(f"{row['code']}: {column} is not an https link")
        if row["ucc_free"] not in FREE:
            problems.append(f"{row['code']}: ucc_free must be one of {', '.join(FREE)}")
        if row["ucc_free"] != "yes" and not row["ucc_note"]:
            problems.append(f"{row['code']}: say in ucc_note why the search isn't simply free")
    if problems:
        sys.exit("\n".join(problems))
    return rows


def business_table(rows):
    yield "| State | Business search | Run by | ID the state uses |"
    yield "|---|---|---|---|"
    for r in rows:
        note = f"<br><sub>{r['registry_note']}</sub>" if r["registry_note"] else ""
        yield (
            f"| **{r['state']}** ({r['code']}) | [Search {r['state']} businesses]({r['registry_url']}){note} "
            f"| {r['registry_agency']} | {r['registry_id']} |"
        )


def ucc_table(rows):
    yield "| State | UCC search | Filed with | Free? | Search by |"
    yield "|---|---|---|---|---|"
    for r in rows:
        note = f"<br><sub>{r['ucc_note']}</sub>" if r["ucc_note"] else ""
        yield (
            f"| **{r['state']}** ({r['code']}) | [Search {r['state']} UCC filings]({r['ucc_url']}){note} "
            f"| {r['ucc_office']} | {FREE[r['ucc_free']]} | {r['ucc_search_by'].replace(';', ', ')} |"
        )


def put(text, name, lines):
    start, end = f"<!-- {name}:start -->", f"<!-- {name}:end -->"
    before, rest = text.split(start)
    return f"{before}{start}\n" + "\n".join(lines) + f"\n{end}{rest.split(end)[1]}"


def main():
    rows = load()
    entries = [
        {
            "code": r["code"],
            "state": r["state"],
            "registry": {
                "agency": r["registry_agency"],
                "url": r["registry_url"],
                "idName": r["registry_id"],
                "note": r["registry_note"] or None,
            },
            "ucc": {
                "office": r["ucc_office"],
                "url": r["ucc_url"],
                "free": r["ucc_free"],
                "searchBy": r["ucc_search_by"].split(";"),
                "note": r["ucc_note"] or None,
            },
        }
        for r in rows
    ]
    readme = README.read_text(encoding="utf-8")
    readme = put(readme, "business", business_table(rows))
    readme = put(readme, "ucc", ucc_table(rows))
    outputs = {JSON: json.dumps(entries, indent=2, ensure_ascii=False) + "\n", README: readme}

    if "--check" in sys.argv:
        stale = [p.name for p, text in outputs.items() if not p.exists() or p.read_text(encoding="utf-8") != text]
        if stale:
            sys.exit(f"Out of date: {', '.join(stale)}. Run python scripts/build.py")
        print(f"{len(rows)} states, up to date")
        return
    for path, text in outputs.items():
        path.write_text(text, encoding="utf-8")
    not_sos = [r["code"] for r in rows if r["registry_agency"] != USUAL]
    print(f"{len(rows)} states written; {len(not_sos)} registries not named {USUAL}")


if __name__ == "__main__":
    main()

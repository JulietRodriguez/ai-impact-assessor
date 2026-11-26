"""Extract the NIST AI 600-1 (Generative AI Profile) risks and suggested actions into JSON.

Usage:
    pip install -e ".[extract]"
    python scripts/extract_genai_profile.py NIST.AI.600-1.pdf
    python scripts/extract_genai_profile.py NIST.AI.600-1.pdf -o src/ai_impact_assessor/data/genai_profile.json

Get the PDF from NIST: https://nvlpubs.nist.gov/nistpubs/ai/NIST.AI.600-1.pdf
NIST AI 600-1 is a U.S. Government work, so the extracted text can be committed.

What it reads:

  * Section 2: the numbered list of the 12 risks "unique to or exacerbated by" generative AI
    (name and one-sentence definition), and the section headings 2.1 to 2.12.
  * Section 3: the suggested-action tables. Each row has an Action ID (for example GV-1.5-001,
    which belongs to AI RMF subcategory GOVERN 1.5), the suggested action, and the GAI risks
    it addresses.

Checks, so a parsing error fails instead of producing a quietly wrong file:

  * exactly 12 risks, numbered 1 to 12, matching the 12 section headings in order;
  * the tables yield exactly the action IDs that start a line in the PDF's text, each once;
  * every action ID points at a subcategory in the bundled AI RMF 1.0 catalog;
  * every risk tag names one of the 12 risks, after the spellings in TAG_SPELLINGS.

What the source itself does, recorded rather than changed:

  * risk 6 is "Harmful Bias or Homogenization" in the list and "... and Homogenization" in its
    heading (the heading is used; see source.name_differences);
  * a few tags spell a risk differently (source.tag_normalizations);
  * a tag that isn't one of the 12 risks is kept under "other_tags" (source.other_tags);
  * where a subcategory's action numbers don't start at 001 or skip a number
    (source.numbering_notes).

Where the list and the section heading spell a risk differently, the heading is used and the
difference is recorded under source.name_differences.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
import unicodedata
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from ai_impact_assessor.catalog import load_catalog  # noqa: E402

X_TOLERANCE = 1.2  # see extract_ai_rmf.py: NIST's PDFs are tightly kerned
PREFIX = {"GV": "GOVERN", "MP": "MAP", "MS": "MEASURE", "MG": "MANAGE"}
ACTION_ID = re.compile(r"^(GV|MP|MS|MG)-(\d+)\.(\d+)-(\d{3})$")
LIST_ITEM = re.compile(r"^(\d{1,2})\. ([A-Z][^:]{2,60}): (.*)$")
HEADING = re.compile(r"^2\.(\d{1,2})\. ([A-Z].{2,60})$")
# An action ID that starts a line of page text is a table row; the explanatory prose before the
# tables also mentions IDs ("e.g., GV-1.1-002 corresponds to ..."), but never at a line start.
ROW_ACTION_ID = re.compile(r"^((GV|MP|MS|MG)-\d+\.\d+-\d{3})\b", re.M)

# Risk tags in the action tables that don't spell a risk exactly as its section 2 heading does.
# Each one used is written into source.tag_normalizations with the actions it applies to.
TAG_SPELLINGS = {
    "CBRN Information and Capability": ["CBRN Information or Capabilities"],
    "Environmental": ["Environmental Impacts"],  # the short form NIST uses in section 2's grouping paragraph
    "Human AI Configuration": ["Human-AI Configuration"],
    # one cell separates two risks with a comma instead of a semicolon
    "Human-AI Configuration, Dangerous, Violent, or Hateful Content": [
        "Human-AI Configuration",
        "Dangerous, Violent, or Hateful Content",
    ],
}


def normalize(text: str) -> str:
    text = unicodedata.normalize("NFKC", text)
    text = text.replace("’", "'").replace("‘", "'").replace("“", '"').replace("”", '"')
    return " ".join(text.split())


def _dehyphenate(lines: list[str]) -> str:
    out = ""
    for line in lines:
        if out.endswith("-") and line[:1].islower():
            out = out[:-1] + line
        else:
            out = f"{out} {line}" if out else line
    return out


def read_risks(pages_text: list[str]) -> tuple[list[dict], list[dict]]:
    """The numbered list (name + definition) and the 2.x headings, from section 2.

    A definition can run across a page break, with that page's footnotes in between: a footnote
    starts with its number and a capital letter ("6 Some commenters ...") and runs to the end of
    the page, so everything from there to the next page is skipped."""
    lines, page_break = [], "\f"
    for text in pages_text:
        lines += text.splitlines() + [page_break]
    start = next(i for i, ln in enumerate(lines) if ln.strip().startswith("1. CBRN Information or Capabilities:"))
    end = next(i for i, ln in enumerate(lines) if ln.strip().startswith("2.1. CBRN Information or Capabilities"))
    items, current, in_footnotes = [], None, False
    for raw in lines[start:end]:
        line = raw.strip()
        if raw == page_break:
            in_footnotes = False
            continue
        if in_footnotes or not line:
            continue
        if re.match(r"^\d{1,2} [A-Z]", line):
            in_footnotes = True
            continue
        if line.isdigit() or line in ("NIST AI 600-1", "July 2024"):
            continue  # page number and running header
        m = LIST_ITEM.match(line)
        if m and int(m.group(1)) == len(items) + 1:
            current = {"number": int(m.group(1)), "name": m.group(2), "lines": [m.group(3)]}
            items.append(current)
        elif current is not None:
            current["lines"].append(line)
    for it in items:
        definition = re.sub(r"(?<=[a-z.\"])\d{1,2}(?=\s|$)", "", _dehyphenate(it.pop("lines")))  # footnote marks
        it["definition"] = normalize(definition)

    headings = []
    for raw in lines[end:]:
        m = HEADING.match(raw.strip())
        if m and int(m.group(1)) == len(headings) + 1:
            headings.append({"number": int(m.group(1)), "name": normalize(m.group(2))})
        if len(headings) == 12:
            break
    return items, headings


def read_actions(pdf) -> list[dict]:
    actions = []
    for page_no, page in enumerate(pdf.pages, start=1):
        for table in page.extract_tables():
            for row in table:
                # In these cells a line ends in "-" only inside compound words ("red-\nteaming",
                # "third-\nparty"): keep the hyphen, drop the line break.
                cells = [normalize((c or "").replace("-\n", "-")) for c in row]
                aid = next((c for c in cells if ACTION_ID.match(c)), None)
                if not aid:
                    continue
                rest = [c for c in cells if c and c != aid]
                if len(rest) < 2:
                    raise SystemExit(f"page {page_no}: action {aid} has {len(rest)} text cells, expected 2")
                action_text, risks = rest[0], rest[-1]
                p, cat, sub, _ = ACTION_ID.match(aid).groups()
                actions.append(
                    {
                        "id": aid,
                        "subcategory": f"{PREFIX[p]} {int(cat)}.{int(sub)}",
                        "action": action_text,
                        "risks": [r.strip() for r in risks.split(";") if r.strip()],
                        "page": page_no,
                    }
                )
    return actions


def extract(pdf_path: Path) -> dict:
    import pdfplumber  # optional dependency: pip install -e ".[extract]"

    with pdfplumber.open(pdf_path) as pdf:
        pages_text = [page.extract_text(x_tolerance=X_TOLERANCE) or "" for page in pdf.pages]
        items, headings = read_risks(pages_text)
        actions = read_actions(pdf)
    ids_in_text = [m.group(1) for t in pages_text for m in ROW_ACTION_ID.finditer(t)]

    problems = []
    if [i["number"] for i in items] != list(range(1, 13)):
        problems.append(f"found {len(items)} numbered risks, expected 12")
    if [h["number"] for h in headings] != list(range(1, 13)):
        problems.append(f"found {len(headings)} section 2.x headings, expected 12")
    differences = []
    risks = []
    for item, head in zip(items, headings, strict=False):
        if item["name"] != head["name"]:
            differences.append({"number": item["number"], "list": item["name"], "heading": head["name"]})
        risks.append(
            {
                "id": f"GAI-{item['number']:02d}",
                "name": head["name"],
                "section": f"2.{head['number']}",
                "definition": item["definition"],
            }
        )

    names = {r["name"] for r in risks}
    aliases = {d["list"]: [d["heading"]] for d in differences} | TAG_SPELLINGS
    catalog = load_catalog()
    table_ids = [a["id"] for a in actions]
    if sorted(table_ids) != sorted(set(ids_in_text)) or len(table_ids) != len(set(table_ids)):
        missing = sorted(set(ids_in_text) - set(table_ids))
        extra = sorted({i for i in table_ids if table_ids.count(i) > 1})
        problems.append(
            f"tables gave {len(table_ids)} actions, text has {len(set(ids_in_text))}; "
            f"missing {missing[:10]}, repeated {extra[:10]}"
        )
    normalizations, other = defaultdict(list), defaultdict(list)
    per_sub = defaultdict(list)
    for a in actions:
        tags, others = [], []
        for raw in a["risks"]:
            if raw in names:
                tags.append(raw)
            elif raw in aliases:
                tags += aliases[raw]
                normalizations[raw].append(a["id"])
            else:
                others.append(raw)
                other[raw].append(a["id"])
        a["risks"] = list(dict.fromkeys(tags))
        if others:
            a["other_tags"] = others
        if a["subcategory"] not in catalog.subcategories:
            problems.append(f"{a['id']} points at {a['subcategory']}, which is not in the AI RMF 1.0 catalog")
        per_sub[a["subcategory"]].append(int(a["id"][-3:]))
    numbering = [
        {"subcategory": sub, "action_numbers": sorted(nums)}
        for sub, nums in per_sub.items()
        if sorted(nums) != list(range(1, len(nums) + 1))
    ]
    if problems:
        raise SystemExit("NIST AI 600-1 extraction failed:\n  " + "\n  ".join(problems))

    return {
        "source": {
            "title": "Artificial Intelligence Risk Management Framework: Generative Artificial Intelligence Profile",
            "identifier": "NIST AI 600-1",
            "date": "July 2024",
            "url": "https://doi.org/10.6028/NIST.AI.600-1",
            "text_type": "verbatim",
            "sha256": hashlib.sha256(pdf_path.read_bytes()).hexdigest(),
            "name_differences": differences,
            "tag_normalizations": [
                {"as_written": k, "read_as": aliases[k], "actions": v} for k, v in normalizations.items()
            ],
            "other_tags": [{"as_written": k, "actions": v} for k, v in other.items()],
            "numbering_notes": numbering,
        },
        "risks": risks,
        "actions": [{k: v for k, v in a.items() if k != "page"} for a in actions],
    }


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("pdf", type=Path, help="path to NIST.AI.600-1.pdf")
    ap.add_argument("-o", "--out", type=Path, default=ROOT / "src/ai_impact_assessor/data/genai_profile.json")
    args = ap.parse_args(argv)
    data = extract(args.pdf)
    subs = {a["subcategory"] for a in data["actions"]}
    print(f"{len(data['risks'])} risks, {len(data['actions'])} suggested actions across {len(subs)} subcategories")
    src = data["source"]
    for d in src["name_differences"]:
        print(f"  note: risk {d['number']} is '{d['list']}' in the list and '{d['heading']}' in its heading")
    for n in src["tag_normalizations"]:
        print(f"  note: tag '{n['as_written']}' read as {n['read_as']} in {', '.join(n['actions'])}")
    for n in src["other_tags"]:
        print(
            f"  note: tag '{n['as_written']}' is not one of the 12 risks; kept as written in {', '.join(n['actions'])}"
        )
    for n in src["numbering_notes"]:
        print(f"  note: {n['subcategory']} actions are numbered {n['action_numbers']}")
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"wrote {args.out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())

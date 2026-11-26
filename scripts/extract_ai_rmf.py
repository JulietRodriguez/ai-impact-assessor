"""Extract the AI RMF 1.0 Core (NIST AI 100-1, Tables 1-4) into the catalog JSON.

Usage:
    pip install -e ".[extract]"
    python scripts/extract_ai_rmf.py NIST.AI.100-1.pdf
    python scripts/extract_ai_rmf.py NIST.AI.100-1.pdf -o src/ai_impact_assessor/data/ai_rmf_core.json

Get the PDF from NIST: https://nvlpubs.nist.gov/nistpubs/ai/NIST.AI.100-1.pdf
NIST AI 100-1 is a U.S. Government work, so the extracted text can be committed.

How it works. Tables 1-4 have two columns: categories on the left, subcategories on
the right. For every page that holds table rows, the script:

  1. finds the x position of category IDs ("GOVERN 1:") and subcategory IDs
     ("GOVERN 1.1:") and splits the page between them;
  2. keeps only words between the table's top and bottom horizontal rules (a page can
     end one table and start a body-text section);
  3. groups words into lines and drops lines that run across the split with no gap
     (body text, not table cells), plus running headers, footers and column headings;
  4. joins each column's text across pages, resolves line-break hyphens (see
     join_lines) and splits the text on the IDs.

It then checks the published structure (6/5/4/4 categories; 19/18/22/13
subcategories; 72 total) and refuses to write a catalog that doesn't match.
Spot-check a few entries against the PDF before committing.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import statistics
import sys
import unicodedata
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from ai_impact_assessor.catalog import EXPECTED_COUNTS, FUNCTIONS, parse_catalog  # noqa: E402

FUNC = r"(GOVERN|MAP|MEASURE|MANAGE)"
CAT_ID = re.compile(rf"{FUNC} (\d+):")
SUB_ID = re.compile(rf"{FUNC} (\d+)\.(\d+):")
NOISE = re.compile(
    r"^(NIST AI 100-1|AI RMF 1\.0|Categories|Subcategories|Table \d+:.*|\d{1,3}|"
    r"Continued on next page|Page \d+|\d+\.\d+ (Govern|Map|Measure|Manage)|"
    r"This publication is available free of charge.*|https?://\S+)$"
)
# Line-break hyphens the PDF itself can't settle (the word appears nowhere else in
# NIST AI 100-1, hyphenated or not). Each decision is written into the catalog's
# source.line_break_decisions so a reviewer can check it against the PDF.
LINE_BREAK_DECISIONS = {
    "du-ties": "duties",
    "in-fringement": "infringement",
    "par-ticipation": "participation",
    "de-clines": "declines",
    "transfer-ring": "transferring",
    "context-relevant": "context-relevant",  # a compound adjective: the hyphen is part of the word
}
LINE_TOLERANCE = 3.0  # points; words within this vertical distance share a line
MIN_COLUMN_GAP = 8.0  # points; table cells leave at least this much space at the split
# NIST AI 100-1 is tightly kerned: at pdfplumber's default (3 pt) neighbouring words merge
# ("enablestheotherfunctions"). 1.2 pt keeps real spaces and splits nothing inside a word.
X_TOLERANCE = 1.2


def normalize(text: str) -> str:
    text = unicodedata.normalize("NFKC", text)
    return text.replace("’", "'").replace("‘", "'").replace("“", '"').replace("”", '"')


def _lines(words: list[dict]) -> list[list[dict]]:
    lines: list[list[dict]] = []
    for w in sorted(words, key=lambda w: (round(w["top"]), w["x0"])):
        if lines and abs(lines[-1][0]["top"] - w["top"]) <= LINE_TOLERANCE:
            lines[-1].append(w)
        else:
            lines.append([w])
    return [sorted(line, key=lambda w: w["x0"]) for line in lines]


def _id_positions(words: list[dict]) -> tuple[list[float], list[float]]:
    """x0 of category-ID words and subcategory-ID words on a page."""
    cat_x, sub_x = [], []
    for a, b in zip(words, words[1:], strict=False):
        if re.fullmatch(FUNC, a["text"]) and abs(a["top"] - b["top"]) <= LINE_TOLERANCE:
            if re.fullmatch(r"\d+\.\d+:", b["text"]):
                sub_x.append(a["x0"])
            elif re.fullmatch(r"\d+:", b["text"]):
                cat_x.append(a["x0"])
    return cat_x, sub_x


def table_band(rules: list[dict], split: float) -> tuple[float, float] | None:
    """Top and bottom of the table on a page: its horizontal rules that cross the category column.
    Body text above or below the table (a page can end one table and start a section) is outside."""
    ys = [r["top"] for r in rules if abs(r["top"] - r["bottom"]) < 1 and r["x0"] < split - 10 < r["x1"]]
    return (min(ys), max(ys)) if len(ys) >= 2 else None


def split_page(words: list[dict], split: float) -> tuple[list[str], list[str]]:
    """Return (left lines, right lines) of table text on one page."""
    left, right = [], []
    for line in _lines(words):
        lw = [w for w in line if w["x1"] <= split]
        rw = [w for w in line if w["x0"] >= split]
        straddle = [w for w in line if w["x0"] < split < w["x1"]]
        if straddle:
            continue  # body text running across the column boundary
        if lw and rw and (rw[0]["x0"] - lw[-1]["x1"]) < MIN_COLUMN_GAP:
            continue
        for bucket, ws in ((left, lw), (right, rw)):
            text = normalize(" ".join(w["text"] for w in ws)).strip()
            if text and not NOISE.match(text):
                bucket.append(text)
    return left, right


class LineBreakError(SystemExit):
    pass


def join_lines(lines: list[str], vocabulary: set[str], decisions: list[dict] | None = None) -> str:
    """Join wrapped lines. At a line-end hyphen: keep it if the PDF uses the hyphenated word
    elsewhere, drop it if it uses the joined word elsewhere, otherwise apply LINE_BREAK_DECISIONS.
    A break that none of these settles stops the extraction instead of being guessed."""
    out = ""
    for line in lines:
        if out.endswith("-") and line[:1].islower():
            head = re.search(r"(\w+)-$", out)
            tail = re.match(r"(\w+)", line)
            if head and tail:
                hyphenated = f"{head.group(1)}-{tail.group(1)}"
                joined = head.group(1) + tail.group(1)
                if hyphenated.lower() in vocabulary:
                    out += line
                elif joined.lower() in vocabulary:
                    out = out[:-1] + line
                elif hyphenated in LINE_BREAK_DECISIONS:
                    word = LINE_BREAK_DECISIONS[hyphenated]
                    if decisions is not None:
                        decisions.append({"break": hyphenated, "result": word})
                    out = out[: -len(head.group(1)) - 1] + word + line[len(tail.group(1)) :]
                else:
                    raise LineBreakError(
                        f"can't tell whether {hyphenated!r} is a line-break hyphen; add it to LINE_BREAK_DECISIONS"
                    )
                continue
            out += line
        else:
            out = f"{out} {line}" if out else line
    return " ".join(out.split())


def parse_columns(left: str, right: str) -> dict:
    cats = {}
    matches = list(CAT_ID.finditer(left))
    for i, m in enumerate(matches):
        end = matches[i + 1].start() if i + 1 < len(matches) else len(left)
        cid = f"{m.group(1)} {int(m.group(2))}"
        cats.setdefault(cid, {"id": cid, "text": left[m.end() : end].strip(), "subcategories": []})

    subs = list(SUB_ID.finditer(right))
    for i, m in enumerate(subs):
        end = subs[i + 1].start() if i + 1 < len(subs) else len(right)
        cid = f"{m.group(1)} {int(m.group(2))}"
        sid = f"{cid}.{int(m.group(3))}"
        if cid not in cats:
            raise SystemExit(f"subcategory {sid} has no category {cid} in the left column")
        if any(s["id"] == sid for s in cats[cid]["subcategories"]):
            continue
        cats[cid]["subcategories"].append({"id": sid, "text": right[m.end() : end].strip()})

    functions = []
    for fid in FUNCTIONS:
        fc = sorted((c for c in cats.values() if c["id"].split()[0] == fid), key=lambda c: int(c["id"].split()[1]))
        for c in fc:
            c["subcategories"].sort(key=lambda s: int(s["id"].split(".")[1]))
        functions.append({"id": fid, "categories": fc})
    return {"functions": functions}


def extract(pdf_path: Path) -> dict:
    import pdfplumber  # optional dependency: pip install -e ".[extract]"

    left_lines, right_lines, vocab = [], [], set()
    with pdfplumber.open(pdf_path) as pdf:
        for page in pdf.pages:
            words = page.extract_words(x_tolerance=X_TOLERANCE, keep_blank_chars=False, use_text_flow=False)
            vocab.update(t for t in (w["text"].lower().strip(".,;:()\"'") for w in words) if not t.endswith("-"))
            _, sub_x = _id_positions(words)
            if not sub_x:
                continue
            # the right column starts where subcategory IDs start; everything left of it is the category cell
            split = statistics.median(sub_x) - 2
            band = table_band(page.lines, split)
            if band:
                words = [w for w in words if band[0] <= w["top"] <= band[1]]
            left, right = split_page(words, split)
            left_lines += left
            right_lines += right

    decisions: list[dict] = []
    data = parse_columns(join_lines(left_lines, vocab, decisions), join_lines(right_lines, vocab, decisions))
    data["source"] = {
        "title": "Artificial Intelligence Risk Management Framework (AI RMF 1.0)",
        "identifier": "NIST AI 100-1",
        "version": "1.0",
        "tables": "Tables 1-4",
        "url": "https://doi.org/10.6028/NIST.AI.100-1",
        "text_type": "verbatim",
        "sha256": hashlib.sha256(pdf_path.read_bytes()).hexdigest(),
        "line_break_decisions": decisions,
    }
    return {"source": data["source"], "functions": data["functions"]}


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("pdf", type=Path, help="path to NIST.AI.100-1.pdf")
    ap.add_argument("-o", "--out", type=Path, default=ROOT / "src/ai_impact_assessor/data/ai_rmf_core.json")
    args = ap.parse_args(argv)

    data = extract(args.pdf)
    catalog = parse_catalog(data, strict=False)
    for fid, (n_cat, n_sub) in EXPECTED_COUNTS.items():
        cats = catalog.functions.get(fid, [])
        got = sum(len(c["subcategories"]) for c in cats)
        flag = "ok" if (len(cats), got) == (n_cat, n_sub) else "MISMATCH"
        print(f"{fid:<8} {len(cats)}/{n_cat} categories  {got}/{n_sub} subcategories  {flag}")
    parse_catalog(data, strict=True)  # raises if the structure doesn't match AI RMF 1.0

    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"wrote {args.out} ({len(catalog.subcategories)} subcategories)")
    return 0


if __name__ == "__main__":
    sys.exit(main())

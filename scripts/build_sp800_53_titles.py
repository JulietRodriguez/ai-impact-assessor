"""Check the SP 800-53 controls in the mapping against NIST's OSCAL catalog and record their titles.

Usage:
    python scripts/build_sp800_53_titles.py NIST_SP-800-53_rev5_catalog-min.json
    python scripts/build_sp800_53_titles.py NIST_SP-800-53_rev5_catalog-min.json --check

The catalog is NIST's own OSCAL file, pinned to one commit of usnistgov/oscal-content:
https://raw.githubusercontent.com/usnistgov/oscal-content/<COMMIT>/nist.gov/SP800-53/rev5/json/NIST_SP-800-53_rev5_catalog-min.json

The script refuses a catalog whose SHA-256 isn't the pinned one, and fails if any mapped control
is not in the catalog or is withdrawn. It writes src/ai_impact_assessor/data/sp800_53_titles.json
(titles of the mapped controls only, as NIST writes them). With --check it writes nothing and
fails if the committed file differs from what it would write; CI runs it that way.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "src" / "ai_impact_assessor" / "data"
OSCAL_CONTENT_COMMIT = "f0de6d8d8c059d374f15e0ae07508d82e370fc1d"
CATALOG_SHA256 = "1cbaf5f25aa1c70610324e278323f1d3be380b9183a0e1f44074976d5da55291"
CATALOG_URL = (
    f"https://raw.githubusercontent.com/usnistgov/oscal-content/{OSCAL_CONTENT_COMMIT}"
    "/nist.gov/SP800-53/rev5/json/NIST_SP-800-53_rev5_catalog-min.json"
)


def control_index(catalog: dict) -> dict[str, tuple[str, bool]]:
    """OSCAL control id -> (title, withdrawn), enhancements included."""
    idx: dict[str, tuple[str, bool]] = {}

    def walk(controls: list[dict]) -> None:
        for c in controls:
            withdrawn = any(p.get("name") == "status" and p.get("value") == "withdrawn" for p in c.get("props", []))
            idx[c["id"]] = (c["title"], withdrawn)
            walk(c.get("controls", []))

    for group in catalog["catalog"].get("groups", []):
        walk(group.get("controls", []))
    return idx


def oscal_id(label: str) -> str:
    """'CA-2.1' (this tool's form for CA-2(1)) -> 'ca-2.1'."""
    return label.lower()


def build(catalog_path: Path) -> dict:
    digest = hashlib.sha256(catalog_path.read_bytes()).hexdigest()
    if digest != CATALOG_SHA256:
        raise SystemExit(f"{catalog_path} has SHA-256 {digest}, not the pinned {CATALOG_SHA256}")
    idx = control_index(json.loads(catalog_path.read_text(encoding="utf-8")))
    mapping = json.loads((DATA / "ai_rmf_to_sp800_53.json").read_text(encoding="utf-8"))
    problems, titles = [], {}
    for m in mapping["mappings"]:
        for label in m["controls"]:
            cid = oscal_id(label)
            if cid not in idx:
                problems.append(f"{m['subcategory']}: {label} is not in the SP 800-53 Rev. 5 catalog")
            elif idx[cid][1]:
                problems.append(f"{m['subcategory']}: {label} is withdrawn")
            else:
                titles[label] = idx[cid][0]
    if problems:
        raise SystemExit("mapping check failed:\n  " + "\n  ".join(problems))
    return {
        "source": {
            "title": "NIST SP 800-53 Rev. 5 catalog (OSCAL), release 5.2.0",
            "repository": "https://github.com/usnistgov/oscal-content",
            "commit": OSCAL_CONTENT_COMMIT,
            "file": "nist.gov/SP800-53/rev5/json/NIST_SP-800-53_rev5_catalog-min.json",
            "sha256": CATALOG_SHA256,
        },
        "titles": dict(
            sorted(
                titles.items(), key=lambda kv: (kv[0].split("-")[0], [int(x) for x in kv[0].split("-")[1].split(".")])
            )
        ),
    }


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("catalog", type=Path, help="NIST_SP-800-53_rev5_catalog-min.json")
    ap.add_argument("--check", action="store_true", help="fail if the committed titles file is out of date")
    args = ap.parse_args(argv)
    data = build(args.catalog)
    text = json.dumps(data, indent=2, ensure_ascii=False) + "\n"
    out = DATA / "sp800_53_titles.json"
    if args.check:
        if not out.is_file() or out.read_text(encoding="utf-8") != text:
            print(f"{out.relative_to(ROOT)} is out of date; run without --check", file=sys.stderr)
            return 1
        print(f"ok: {len(data['titles'])} mapped controls are in the catalog and not withdrawn")
        return 0
    out.write_text(text, encoding="utf-8")
    print(f"wrote {out.relative_to(ROOT)} ({len(data['titles'])} controls)")
    return 0


if __name__ == "__main__":
    sys.exit(main())

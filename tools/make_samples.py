"""Regenerate the committed sample outputs, or check they're current.

    python tools/make_samples.py           # rewrite samples/*/output/
    python tools/make_samples.py --check   # fail if any committed output differs (CI runs this)

Outputs are deterministic: timestamps and the POA&M's UUIDs come from the profile's assessment
date and system ID, never from the clock.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from ai_impact_assessor.assess import assess  # noqa: E402
from ai_impact_assessor.catalog import load_catalog  # noqa: E402
from ai_impact_assessor.export import to_findings_json  # noqa: E402
from ai_impact_assessor.oscal import to_poam_json  # noqa: E402
from ai_impact_assessor.profile import load_profile  # noqa: E402
from ai_impact_assessor.report import to_json, to_markdown  # noqa: E402


def outputs(profile: Path) -> dict[str, str]:
    catalog = load_catalog()
    a = assess(load_profile(profile, known_ids=set(catalog.subcategories)), catalog)
    files = {
        "impact-assessment.md": to_markdown(a),
        "results.json": to_json(a),
        "gaps-poam-generator.json": to_findings_json(a),
    }
    if a.gaps:
        files["poam.oscal.json"] = to_poam_json(a)
    return files


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--check", action="store_true")
    args = ap.parse_args(argv)
    stale = []
    for profile in sorted((ROOT / "samples").glob("*/profile.yaml")):
        out = profile.parent / "output"
        for name, text in outputs(profile).items():
            path = out / name
            if args.check:
                if not path.is_file() or path.read_text(encoding="utf-8") != text:
                    stale.append(str(path.relative_to(ROOT)))
            else:
                out.mkdir(exist_ok=True)
                path.write_text(text, encoding="utf-8")
    if stale:
        print("out of date (run python tools/make_samples.py):\n  " + "\n  ".join(stale), file=sys.stderr)
        return 1
    print("sample outputs are current" if args.check else "sample outputs written")
    return 0


if __name__ == "__main__":
    sys.exit(main())

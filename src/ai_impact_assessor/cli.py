"""Command line: ai-impact-assessor assess | validate | impact | catalog | schema.

Exit codes: 0 success, 1 a gate failed (--fail-on-missing, --fail-under), 2 the profile or
catalog is invalid.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import click

from . import __version__
from .assess import assess
from .catalog import CatalogError, load_catalog
from .export import to_findings_json
from .impact import assess_impact
from .oscal import to_poam_json
from .profile import ProfileError, load_profile, schema
from .report import to_json, to_markdown


class InputError(click.ClickException):
    exit_code = 2


_CATALOG_OPT = click.option(
    "--catalog",
    "catalog_path",
    type=click.Path(dir_okay=False),
    default=None,
    help="AI RMF catalog JSON (default: the bundled one extracted from NIST AI 100-1).",
)
_NON_STRICT_OPT = click.option(
    "--allow-partial-catalog",
    is_flag=True,
    help="Skip the 4 / 19 / 72 check (only for test or tailored catalogs).",
)


def _load(catalog_path, partial):
    try:
        return load_catalog(catalog_path, strict=not partial)
    except CatalogError as exc:
        raise InputError(str(exc)) from exc


def _profile(path, catalog):
    try:
        return load_profile(path, known_ids=set(catalog.subcategories))
    except ProfileError as exc:
        raise InputError(
            f"{path} has {len(exc.errors)} error(s):\n" + "\n".join(f"  - {e}" for e in exc.errors)
        ) from exc


@click.group()
@click.version_option(__version__, prog_name="ai-impact-assessor")
def cli():
    """AI impact assessment against the NIST AI RMF 1.0 Core."""


@cli.command("assess")
@click.argument("profile", type=click.Path(dir_okay=False))
@click.option("-o", "--out", "out_dir", type=click.Path(file_okay=False), default="assessment", show_default=True)
@_CATALOG_OPT
@_NON_STRICT_OPT
@click.option("--fail-on-missing", is_flag=True, help="Exit 1 if the impact level is High and any outcome is missing.")
@click.option("--fail-under", type=float, default=None, help="Exit 1 if overall coverage is below this percent.")
def assess_cmd(profile, out_dir, catalog_path, allow_partial_catalog, fail_on_missing, fail_under):
    """Assess PROFILE and write the report (Markdown, JSON), gap findings and OSCAL POA&M."""
    catalog = _load(catalog_path, allow_partial_catalog)
    prof = _profile(profile, catalog)
    result = assess(prof, catalog)

    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    files = {
        "impact-assessment.md": to_markdown(result),
        "results.json": to_json(result),
        "gaps-poam-generator.json": to_findings_json(result),
    }
    if result.gaps:
        files["poam.oscal.json"] = to_poam_json(result)
    for name, text in files.items():
        (out / name).write_text(text, encoding="utf-8")

    counts = result.gap_counts()
    click.echo(f"{prof.name} ({prof.system_id})")
    click.echo(
        f"  Impact level: {result.impact.level} (rules {', '.join(sorted({m.rule for m in result.impact.matches}))})"
    )
    if prof.is_generative:
        click.echo(f"  GenAI risks:  {len(result.genai_risks)} of 12 flagged (NIST AI 600-1)")
    for f in result.functions:
        tally = f"met {f.met}, partial {f.partial}, missing {f.missing}, n/a {f.not_applicable}"
        click.echo(f"  {f.function:<8}      {f.percent:>5}%  ({tally})")
    click.echo(f"  Overall:      {result.overall}%")
    by_risk = f"{counts['high']} high, {counts['moderate']} moderate, {counts['low']} low"
    click.echo(f"  Gaps:         {len(result.gaps)} ({by_risk})")
    if result.warnings:
        click.echo(f"  Warnings:     {len(result.warnings)} (see impact-assessment.md)")
    if not result.gaps:
        click.echo("  No gaps, so no POA&M written (OSCAL needs at least one item).")
    click.echo(f"Wrote {', '.join(files)} to {out}/")

    failed = []
    if fail_on_missing and result.gate_failures:
        failed.append(
            f"{len(result.gate_failures)} outcome(s) missing on a High impact system: "
            + ", ".join(g.subcategory.id for g in result.gate_failures)
        )
    if fail_under is not None and result.overall < fail_under:
        failed.append(f"coverage {result.overall}% is below {fail_under}%")
    if failed:
        click.echo("FAIL: " + "; ".join(failed), err=True)
        sys.exit(1)


@cli.command("validate")
@click.argument("profiles", nargs=-1, required=True, type=click.Path(dir_okay=False))
@_CATALOG_OPT
@_NON_STRICT_OPT
def validate_cmd(profiles, catalog_path, allow_partial_catalog):
    """Check PROFILES against the JSON Schema and the catalog; list every error."""
    catalog = _load(catalog_path, allow_partial_catalog)
    bad = 0
    for path in profiles:
        try:
            load_profile(path, known_ids=set(catalog.subcategories))
            click.echo(f"ok: {path}")
        except ProfileError as exc:
            bad += 1
            click.echo(f"{path}: {len(exc.errors)} error(s)", err=True)
            for e in exc.errors:
                click.echo(f"  - {e}", err=True)
    if bad:
        sys.exit(2)


@cli.command("impact")
@click.argument("profile", type=click.Path(dir_okay=False))
def impact_cmd(profile):
    """Show only the impact level and the rules that set it."""
    prof = _profile(profile, _load(None, False))
    res = assess_impact(prof)
    click.echo(f"{prof.name}: {res.level}")
    for m in res.matches:
        click.echo(f"  {m.rule} ({m.level}): {m.because}")


@cli.command("catalog")
@_CATALOG_OPT
@_NON_STRICT_OPT
def catalog_cmd(catalog_path, allow_partial_catalog):
    """Show the AI RMF catalog's source and counts."""
    catalog = _load(catalog_path, allow_partial_catalog)
    src = catalog.source
    click.echo(f"{src.get('title', 'AI RMF catalog')} ({src.get('identifier', '?')} {src.get('version', '')})")
    if src.get("text_type"):
        click.echo(f"  outcome text: {src['text_type']}")
    if src.get("sha256"):
        click.echo(f"  source PDF SHA-256: {src['sha256']}")
    for fid, cats in catalog.functions.items():
        n_sub = sum(len(c["subcategories"]) for c in cats)
        click.echo(f"  {fid:<8} {len(cats)} categories, {n_sub} subcategories")
    totals = f"{len(catalog.functions)} functions, {catalog.category_count} categories"
    click.echo(f"  total    {totals}, {len(catalog.subcategories)} subcategories")


@cli.command("schema")
def schema_cmd():
    """Print the profile JSON Schema."""
    click.echo(json.dumps(schema(), indent=2))


if __name__ == "__main__":  # pragma: no cover
    cli()

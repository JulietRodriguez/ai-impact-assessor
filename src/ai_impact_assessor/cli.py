"""Command line: ai-impact-assessor assess | tier | catalog."""

from __future__ import annotations

import sys
from pathlib import Path

import click

from . import __version__
from .assess import assess
from .catalog import CatalogError, load_catalog
from .impact import assess_impact
from .oscal import to_poam_json
from .profile import ProfileError, load_profile
from .report import to_json, to_markdown

_CATALOG_OPT = click.option(
    "--catalog",
    "catalog_path",
    type=click.Path(dir_okay=False),
    default=None,
    help="AI RMF catalog JSON (default: the bundled one built from NIST AI 100-1).",
)
_NON_STRICT_OPT = click.option(
    "--allow-partial-catalog",
    is_flag=True,
    help="Skip the 19-category / 72-subcategory check (for test or tailored catalogs).",
)


def _load(catalog_path, partial):
    try:
        return load_catalog(catalog_path, strict=not partial)
    except CatalogError as exc:
        raise click.ClickException(str(exc)) from exc


def _profile(path, catalog=None):
    try:
        return load_profile(path, known_ids=set(catalog.subcategories) if catalog else None)
    except ProfileError as exc:
        msg = "profile has errors:\n" + "\n".join(f"  - {e}" for e in exc.errors)
        raise click.ClickException(msg) from exc


@click.group()
@click.version_option(__version__, prog_name="ai-impact-assessor")
def cli():
    """Assess an AI system against the NIST AI RMF 1.0 Core."""


@cli.command("assess")
@click.argument("profile", type=click.Path(dir_okay=False))
@click.option("-o", "--out", "out_dir", type=click.Path(file_okay=False), default="assessment", show_default=True)
@_CATALOG_OPT
@_NON_STRICT_OPT
@click.option("--fail-under", type=float, default=None, help="Exit 1 if overall coverage is below this percent.")
@click.option("--fail-on-high", is_flag=True, help="Exit 1 if any gap is rated high risk.")
def assess_cmd(profile, out_dir, catalog_path, allow_partial_catalog, fail_under, fail_on_high):
    """Write the impact assessment (Markdown), results (JSON) and OSCAL POA&M for PROFILE."""
    catalog = _load(catalog_path, allow_partial_catalog)
    prof = _profile(profile, catalog)
    result = assess(prof, catalog)

    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    (out / "impact-assessment.md").write_text(to_markdown(result), encoding="utf-8")
    (out / "results.json").write_text(to_json(result), encoding="utf-8")
    written = ["impact-assessment.md", "results.json"]
    if result.gaps:
        (out / "poam.json").write_text(to_poam_json(result), encoding="utf-8")
        written.append("poam.json")

    counts = result.gap_counts()
    click.echo(f"{prof.name} ({prof.system_id})")
    click.echo(f"  Impact tier:  {result.impact.tier} ({result.impact.points} points)")
    for s in result.scores:
        click.echo(f"  {s.function:<8}      {s.percent:>5}%  ({s.implemented}/{s.applicable} implemented)")
    click.echo(f"  Overall:      {result.overall}%")
    gap_line = f"{counts['high']} high, {counts['moderate']} moderate, {counts['low']} low"
    click.echo(f"  Gaps:         {len(result.gaps)} ({gap_line})")
    if result.warnings:
        click.echo(f"  Warnings:     {len(result.warnings)} (see impact-assessment.md)")
    if not result.gaps:
        click.echo("  No gaps, so no POA&M written (OSCAL needs at least one item).")
    click.echo(f"Wrote {', '.join(written)} to {out}/")

    failed = []
    if fail_under is not None and result.overall < fail_under:
        failed.append(f"coverage {result.overall}% is below {fail_under}%")
    if fail_on_high and counts["high"]:
        failed.append(f"{counts['high']} high-risk gap(s)")
    if failed:
        click.echo("FAIL: " + "; ".join(failed), err=True)
        sys.exit(1)


@cli.command("tier")
@click.argument("profile", type=click.Path(dir_okay=False))
def tier_cmd(profile):
    """Show only the impact tier and the points behind it."""
    prof = _profile(profile)
    res = assess_impact(prof.factors)
    click.echo(f"{prof.name}: {res.tier} ({res.points} points)")
    for name, value, pts in res.factors:
        click.echo(f"  {name:<26} {value:<14} {pts}")
    if res.override:
        click.echo(f"  {res.override}")


@cli.command("catalog")
@_CATALOG_OPT
@_NON_STRICT_OPT
def catalog_cmd(catalog_path, allow_partial_catalog):
    """Show the loaded AI RMF catalog's source and counts."""
    catalog = _load(catalog_path, allow_partial_catalog)
    src = catalog.source
    click.echo(f"{src.get('title', 'AI RMF catalog')} ({src.get('identifier', '?')} {src.get('version', '')})")
    if src.get("text_type"):
        click.echo(f"  outcome text: {src['text_type']}")
    if src.get("sha256"):
        click.echo(f"  source PDF sha256: {src['sha256']}")
    for fid, cats in catalog.functions.items():
        n_sub = sum(len(c["subcategories"]) for c in cats)
        click.echo(f"  {fid:<8} {len(cats)} categories, {n_sub} subcategories")
    click.echo(f"  total    {catalog.category_count} categories, {len(catalog.subcategories)} subcategories")


if __name__ == "__main__":  # pragma: no cover
    cli()

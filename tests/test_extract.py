"""Extractor tests against a generated PDF laid out like NIST AI 100-1 Tables 1-4.

The PDF is built at test time with reportlab from the synthetic catalog: two-column
tables with a repeated header row, wrapped cells, tables that break across pages,
running headers/footers and full-width body text around the tables.
"""

import json
import sys

import pytest

from .conftest import ROOT, SYNTHETIC_CATALOG

pytest.importorskip("pdfplumber")
pytest.importorskip("reportlab")

sys.path.insert(0, str(ROOT / "scripts"))
import extract_ai_rmf as ex  # noqa: E402

LONG = " It also carries extra words so the cell wraps over several lines inside the table column."


def _build_pdf(path, catalog):
    from reportlab.lib import colors
    from reportlab.lib.pagesizes import letter
    from reportlab.lib.styles import getSampleStyleSheet
    from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

    styles = getSampleStyleSheet()
    body = styles["BodyText"]

    def header_footer(canvas, doc):
        canvas.setFont("Helvetica", 8)
        canvas.drawString(72, 760, "NIST AI 100-1")
        canvas.drawRightString(540, 760, "AI RMF 1.0")
        canvas.drawCentredString(306, 30, str(doc.page))

    story = [
        Paragraph(
            "Body text before the tables runs across the full width of the page so it "
            "crosses the column boundary and must be dropped by the extractor.",
            body,
        )
    ]
    for n, func in enumerate(catalog["functions"], 1):
        story.append(Paragraph(f"Table {n}: Categories and subcategories for the {func['id']} function.", body))
        rows = [[Paragraph("<b>Categories</b>", body), Paragraph("<b>Subcategories</b>", body)]]
        for cat in func["categories"]:
            subs = [Paragraph(f"<b>{s['id']}:</b> {s['text']}{LONG}", body) for s in cat["subcategories"]]
            rows.append([Paragraph(f"<b>{cat['id']}:</b> {cat['text']}", body), subs])
        t = Table(rows, colWidths=[170, 300], repeatRows=1)
        t.setStyle(TableStyle([("GRID", (0, 0), (-1, -1), 0.5, colors.grey), ("VALIGN", (0, 0), (-1, -1), "TOP")]))
        story += [
            t,
            Spacer(1, 12),
            Paragraph(
                "Body text after the table, again spanning the whole page width and crossing the column split.", body
            ),
        ]
    SimpleDocTemplate(str(path), pagesize=letter).build(story, onFirstPage=header_footer, onLaterPages=header_footer)


@pytest.fixture(scope="module")
def extracted(tmp_path_factory):
    src = json.loads(SYNTHETIC_CATALOG.read_text())
    pdf = tmp_path_factory.mktemp("pdf") / "synthetic-ai-rmf.pdf"
    _build_pdf(pdf, src)
    return src, ex.extract(pdf), pdf


def test_structure_matches(extracted):
    src, got, _ = extracted
    assert [f["id"] for f in got["functions"]] == ["GOVERN", "MAP", "MEASURE", "MANAGE"]
    for want_f, got_f in zip(src["functions"], got["functions"], strict=True):
        assert [c["id"] for c in got_f["categories"]] == [c["id"] for c in want_f["categories"]]
        for want_c, got_c in zip(want_f["categories"], got_f["categories"], strict=True):
            assert [s["id"] for s in got_c["subcategories"]] == [s["id"] for s in want_c["subcategories"]]


def test_text_matches_exactly(extracted):
    src, got, _ = extracted
    want = {s["id"]: s["text"] + LONG for f in src["functions"] for c in f["categories"] for s in c["subcategories"]}
    have = {s["id"]: s["text"] for f in got["functions"] for c in f["categories"] for s in c["subcategories"]}
    assert have == want
    want_cats = {c["id"]: c["text"] for f in src["functions"] for c in f["categories"]}
    have_cats = {c["id"]: c["text"] for f in got["functions"] for c in f["categories"]}
    assert have_cats == want_cats


def test_source_records_pdf_hash(extracted):
    import hashlib

    _, got, pdf = extracted
    assert got["source"]["identifier"] == "NIST AI 100-1"
    assert got["source"]["sha256"] == hashlib.sha256(pdf.read_bytes()).hexdigest()


def test_main_writes_strict_catalog(extracted, tmp_path, capsys):
    _, _, pdf = extracted
    out = tmp_path / "core.json"
    assert ex.main([str(pdf), "-o", str(out)]) == 0
    assert "72 subcategories" in capsys.readouterr().out
    assert len(json.loads(out.read_text())["functions"]) == 4


def test_join_lines_uses_the_pdfs_own_words_to_decide():
    vocab = {"trustworthy", "socio-technical"}
    assert ex.join_lines(["AI systems are trust-", "worthy and well"], vocab) == "AI systems are trustworthy and well"
    assert ex.join_lines(["socio-", "technical risks"], vocab) == "socio-technical risks"


def test_join_lines_records_listed_decisions_and_refuses_to_guess():
    decisions = []
    assert ex.join_lines(["roles and du-", "ties are clear"], set(), decisions) == "roles and duties are clear"
    assert decisions == [{"break": "du-ties", "result": "duties"}]
    assert (
        ex.join_lines(["field data about context-", "relevant risks"], set())
        == "field data about context-relevant risks"
    )
    with pytest.raises(ex.LineBreakError, match="'unk-nown'"):
        ex.join_lines(["an unk-", "nown word"], set())


def test_table_band_uses_the_tables_horizontal_rules():
    rules = [{"top": t, "bottom": t, "x0": 90.0, "x1": 201.0} for t in (89.0, 108.0, 171.0)]
    rules.append({"top": 51.0, "bottom": 51.0, "x0": 300.0, "x1": 522.0})  # header rule outside the category column
    rules.append({"top": 300.0, "bottom": 340.0, "x0": 90.0, "x1": 201.0})  # vertical rule
    assert ex.table_band(rules, 203.0) == (89.0, 171.0)
    assert ex.table_band(rules[:1], 203.0) is None


def test_noise_lines_are_dropped():
    for line in ("Continued on next page", "Page 22", "5.2 Map", "NIST AI 100-1", "Table 3: Categories and more"):
        assert ex.NOISE.match(line), line
    assert not ex.NOISE.match("MAP 5.2: Practices and personnel")


def test_normalize_ligatures_and_quotes():
    assert ex.normalize("ﬁrst “AI” system’s") == 'first "AI" system\'s'


def test_orphan_subcategory_is_an_error():
    with pytest.raises(SystemExit, match="no category MAP 2"):
        ex.parse_columns("MAP 1: Context.", "MAP 1.1: One. MAP 2.1: Orphan.")

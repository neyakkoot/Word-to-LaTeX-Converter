import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import base64
import io
from docx import Document
from converter import convert_docx, convert_docx_bundle, latex_escape

# A valid 1x1 PNG used to test image extraction without external fixtures.
PNG_1X1 = base64.b64decode(
    "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mP8/x8AAwMCAO+/"
    "l2cAAAAASUVORK5CYII="
)


def make_docx(with_image=False):
    doc = Document()
    doc.add_heading("1. அறிமுகம்", level=1)
    p = doc.add_paragraph()
    p.add_run("தமிழ் ஆய்வு [1] ")
    bold = p.add_run("முக்கியமானது")
    bold.bold = True
    if with_image:
        image_para = doc.add_paragraph()
        image_para.add_run().add_picture(io.BytesIO(PNG_1X1))
    doc.add_heading("துணைநின்றவை", level=1)
    doc.add_paragraph("1. தொல்காப்பியர். (2003). தொல்காப்பியம்.")
    stream = io.BytesIO()
    doc.save(stream)
    stream.seek(0)
    return stream


def test_latex_escape_special_characters():
    assert latex_escape("A&B_50%") == r"A\&B\_50\%"


def test_convert_docx_preserves_tamil_and_basic_emphasis():
    source, warnings = convert_docx(make_docx(), title="தமிழ் ஆய்வுக் கட்டுரை")
    assert "தமிழ் ஆய்வு" in source
    assert r"\textbf{முக்கியமானது}" in source
    assert r"\documentclass[12pt]{article}" in source
    assert r"\begin{thebibliography}{99}" in source
    assert r"\bibitem{ref1}" in source
    assert r"\cite{ref1}" in source
    assert warnings


def test_double_blind_omits_author_field():
    source, _ = convert_docx(make_docx(), title="Tamil paper", author="Author Name", anonymize=True)
    assert r"\author{" not in source
    assert "Author Name" not in source


def test_image_extraction_and_in_place_figure():
    source, assets, warnings, bibtex = convert_docx_bundle(make_docx(with_image=True))
    assert len(assets) == 1
    assert "images/image_01.png" in source
    assert r"\begin{figure}[htbp]" in source
    assert any("Inline images" in warning for warning in warnings)
    assert "@misc{ref1," in bibtex
    assert "title = {தொல்காப்பியர். (2003). தொல்காப்பியம்.}" in bibtex

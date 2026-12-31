import io
from docx import Document
from converter import convert_docx, convert_docx_bundle, latex_escape


def make_docx():
    doc = Document()
    p = doc.add_paragraph()
    p.add_run("தமிழ் ஆய்வு ")
    bold = p.add_run("முக்கியமானது")
    bold.bold = True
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
    assert warnings


def test_convert_docx_bundle_returns_source_and_assets():
    source, assets, warnings = convert_docx_bundle(
        make_docx(), title="தமிழ் ஆய்வுக் கட்டுரை"
    )
    assert "தமிழ் ஆய்வு" in source
    assert isinstance(assets, dict)
    assert "No embedded inline images were detected." in warnings

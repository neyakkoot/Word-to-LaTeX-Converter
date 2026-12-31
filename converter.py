"""DOCX to Unicode-aware LaTeX conversion utilities."""
from __future__ import annotations

from pathlib import Path

from docx import Document
from docx.table import Table
from docx.text.paragraph import Paragraph
from docx.oxml.table import CT_Tbl
from docx.oxml.text.paragraph import CT_P


def latex_escape(text: str) -> str:
    """Escape ordinary text for safe insertion into LaTeX."""
    replacements = {
        "\\": r"\textbackslash{}",
        "&": r"\&",
        "%": r"\%",
        "$": r"\$",
        "#": r"\#",
        "_": r"\_",
        "{": r"\{",
        "}": r"\}",
        "~": r"\textasciitilde{}",
        "^": r"\textasciicircum{}",
    }
    return "".join(replacements.get(char, char) for char in text)


def iter_block_items(document):
    """Yield paragraphs and tables in their original document order."""
    body = document.element.body
    for child in body.iterchildren():
        if isinstance(child, CT_P):
            yield Paragraph(child, document)
        elif isinstance(child, CT_Tbl):
            yield Table(child, document)


def format_run(run) -> str:
    """Preserve common character emphasis while escaping user text."""
    text = latex_escape(run.text)
    if not text:
        return ""
    if run.bold:
        text = r"\textbf{" + text + "}"
    if run.italic:
        text = r"\textit{" + text + "}"
    if run.underline:
        text = r"\underline{" + text + "}"
    return text


def paragraph_to_latex(paragraph: Paragraph) -> str:
    text = paragraph.text.strip()
    if not text:
        return ""

    style = (paragraph.style.name or "").lower()
    escaped = "".join(format_run(run) for run in paragraph.runs).strip()
    if not escaped:
        escaped = latex_escape(text)

    if style.startswith("title"):
        return r"\section*{" + escaped + "}"
    if style.startswith("subtitle"):
        return r"\textit{" + escaped + "}" + "\n\n"
    if "heading 1" in style:
        return r"\section{" + escaped + "}" + "\n"
    if "heading 2" in style:
        return r"\subsection{" + escaped + "}" + "\n"
    if "heading 3" in style:
        return r"\subsubsection{" + escaped + "}" + "\n"
    if "list bullet" in style or "list number" in style:
        return r"\item " + escaped
    return escaped + "\n\n"


def table_to_latex(table: Table) -> str:
    rows = []
    column_count = max((len(row.cells) for row in table.rows), default=0)
    if not column_count:
        return ""
    alignment = " | ".join(["l"] * column_count)
    for row in table.rows:
        cells = [latex_escape(cell.text.replace("\n", " ").strip()) for cell in row.cells]
        cells += [""] * (column_count - len(cells))
        rows.append(" & ".join(cells[:column_count]) + r" \\")
    return (
        "\n\\begin{table}[ht]\n\\centering\n"
        + "\\begin{tabular}{|" + alignment + "|}\n\\hline\n"
        + "\n\\hline\n".join(rows)
        + "\n\\hline\n\\end{tabular}\n\\end{table}\n"
    )


def convert_docx(file_obj, title: str = "", author: str = "", document_class: str = "article") -> tuple[str, list[str]]:
    """Convert basic DOCX paragraphs and tables to a XeLaTeX source file."""
    doc = Document(file_obj)
    warnings: list[str] = []
    body_parts: list[str] = []
    pending_items: list[str] = []

    for block in iter_block_items(doc):
        if isinstance(block, Paragraph):
            rendered = paragraph_to_latex(block)
            if rendered.startswith(r"\item "):
                pending_items.append(rendered)
                continue
            if pending_items:
                body_parts.append("\\begin{itemize}\n" + "\n".join(pending_items) + "\n\\end{itemize}\n")
                pending_items = []
            if rendered:
                body_parts.append(rendered)
        else:
            if pending_items:
                body_parts.append("\\begin{itemize}\n" + "\n".join(pending_items) + "\n\\end{itemize}\n")
                pending_items = []
            body_parts.append(table_to_latex(block))

    if pending_items:
        body_parts.append("\\begin{itemize}\n" + "\n".join(pending_items) + "\n\\end{itemize}\n")

    if any(shape for shape in doc.inline_shapes):
        warnings.append("The DOCX contains inline images. Image extraction and placement are not included in this first version.")
    if any("equation" in p.text.lower() for p in doc.paragraphs):
        warnings.append("Equation objects may not be converted. Review mathematical content manually.")
    warnings.append("Review the generated LaTeX before submission. Complex Word layouts, citations, footnotes, equations, and image placement may need manual editing.")

    safe_title = latex_escape(title.strip()) if title.strip() else ""
    safe_author = latex_escape(author.strip()) if author.strip() else ""
    if document_class == "Springer CCIS (llncs)":
        preamble = r"""\documentclass[runningheads]{llncs}
\usepackage{fontspec}
\usepackage{polyglossia}
\setdefaultlanguage{english}
\setotherlanguage{tamil}
\setmainfont{TeX Gyre Termes}
\newfontfamily\tamilfont[Script=Tamil]{Noto Serif Tamil}
\usepackage{graphicx}
\usepackage{booktabs}
\usepackage{url}
\begin{document}
"""
        ending = "\n\\end{document}\n"
    else:
        preamble = r"""\documentclass[12pt]{article}
\usepackage{fontspec}
\usepackage{polyglossia}
\setdefaultlanguage{english}
\setotherlanguage{tamil}
\newfontfamily\tamilfont[Script=Tamil]{Noto Serif Tamil}
\usepackage{geometry}
\geometry{margin=1in}
\usepackage{graphicx}
\usepackage{array}
\usepackage{longtable}
\begin{document}
"""
        ending = "\n\\end{document}\n"

    metadata = ""
    if safe_title:
        metadata += "\\title{" + safe_title + "}\n"
    if safe_author:
        metadata += "\\author{" + safe_author + "}\n"
    if safe_title or safe_author:
        metadata += "\\maketitle\n"

    source = preamble + metadata + "\n".join(body_parts) + ending
    return source, warnings


def convert_docx_bundle(file_obj, title: str = "", author: str = "", document_class: str = "article"):
    """Convert DOCX and extract embedded images into a companion asset bundle.

    Images are extracted in document order and appended as figure environments.
    Their original inline positions are not yet reconstructed.
    """
    import io
    doc_bytes = file_obj.read()
    if hasattr(file_obj, "seek"):
        file_obj.seek(0)
    source, warnings = convert_docx(io.BytesIO(doc_bytes), title, author, document_class)
    doc = Document(io.BytesIO(doc_bytes))
    assets = {}
    figure_blocks = []
    image_index = 0

    for shape in doc.inline_shapes:
        inline = shape._inline
        blips = inline.xpath(".//a:blip")
        if not blips:
            continue
        relationship_id = blips[0].get("{http://schemas.openxmlformats.org/officeDocument/2006/relationships}embed")
        if not relationship_id:
            continue
        image_part = doc.part.related_parts.get(relationship_id)
        if image_part is None:
            continue
        image_index += 1
        content_type = getattr(image_part, "content_type", "image/png")
        extension = content_type.split("/")[-1].replace("jpeg", "jpg")
        if extension not in {"png", "jpg", "gif", "tiff", "bmp", "emf", "wmf"}:
            extension = "png"
        filename = f"image_{image_index:02d}.{extension}"
        assets[f"images/{filename}"] = image_part.blob
        figure_blocks.append(
            "\\n\\\\begin{figure}[ht]\\n\\\\centering\\n"
            + f"\\\\includegraphics[width=0.85\\\\linewidth]{{images/{filename}}}\\n"
            + "\\\\end{figure}\\n"
        )

    if figure_blocks:
        marker = "\\n\\\\end{document}"
        source = source.replace(marker, "\\n".join(figure_blocks) + marker)
        warnings.append(
            "Embedded images were extracted and appended as figures. Their exact original positions, captions, and sizes may need manual adjustment."
        )
    else:
        warnings.append("No embedded inline images were detected.")

    return source, assets, warnings

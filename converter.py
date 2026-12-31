"""DOCX to multilingual LaTeX conversion utilities."""
from __future__ import annotations

import io
import re
from docx import Document
from docx.table import Table
from docx.text.paragraph import Paragraph
from docx.oxml.table import CT_Tbl
from docx.oxml.text.paragraph import CT_P

REFERENCE_HEADINGS = {"references", "bibliography", "works cited", "துணைநின்றவை", "மேற்கோள் நூல்கள்", "நூற்பட்டியல்"}


def latex_escape(text: str) -> str:
    replacements = {
        "\\": r"\textbackslash{}", "&": r"\&", "%": r"\%", "$": r"\$",
        "#": r"\#", "_": r"\_", "{": r"\{", "}": r"\}",
        "~": r"\textasciitilde{}", "^": r"\textasciicircum{}",
    }
    return "".join(replacements.get(ch, ch) for ch in text)


def iter_block_items(document):
    """Yield top-level paragraphs and tables in document order."""
    for child in document.element.body.iterchildren():
        if isinstance(child, CT_P):
            yield Paragraph(child, document)
        elif isinstance(child, CT_Tbl):
            yield Table(child, document)


def format_run(run) -> str:
    value = latex_escape(run.text)
    if run.bold:
        value = r"\textbf{" + value + "}"
    if run.italic:
        value = r"\textit{" + value + "}"
    if run.underline:
        value = r"\underline{" + value + "}"
    return value


def paragraph_text(paragraph: Paragraph) -> str:
    rendered = "".join(format_run(run) for run in paragraph.runs).strip()
    return rendered or latex_escape(paragraph.text.strip())


def paragraph_images(paragraph: Paragraph):
    """Yield image bytes and a safe extension for inline images in this paragraph."""
    for blip in paragraph._p.xpath(".//a:blip"):
        rel_id = blip.get("{http://schemas.openxmlformats.org/officeDocument/2006/relationships}embed")
        if not rel_id:
            continue
        part = paragraph.part.related_parts.get(rel_id)
        if part is None:
            continue
        ext = getattr(part, "content_type", "image/png").split("/")[-1].lower()
        ext = {"jpeg": "jpg", "svg+xml": "png"}.get(ext, ext)
        if ext not in {"png", "jpg", "gif", "tiff", "bmp"}:
            ext = "png"
        yield part.blob, ext


def table_to_latex(table: Table) -> str:
    rows = []
    count = max((len(row.cells) for row in table.rows), default=0)
    if not count:
        return ""
    for row in table.rows:
        cells = [latex_escape(cell.text.replace("\n", " ").strip()) for cell in row.cells]
        cells += [""] * (count - len(cells))
        rows.append(" & ".join(cells[:count]) + r" \\")
    columns = " ".join(["l"] * count)
    return (
        "\n\\begin{table}[htbp]\n\\centering\n"
        + "\\begin{tabular}{" + columns + "}\n\\hline\n"
        + "\n\\hline\n".join(rows)
        + "\n\\hline\n\\end{tabular}\n\\end{table}\n"
    )


def is_heading(paragraph: Paragraph, text: str) -> int:
    style = (paragraph.style.name or "").lower()
    if "heading 1" in style:
        return 1
    if "heading 2" in style:
        return 2
    if "heading 3" in style:
        return 3
    if "heading 4" in style:
        return 4
    match = re.match(r"^\s*\d+(?:\.\d+)*\.?\s+\S", text)
    if match:
        return min(text.split()[0].count(".") + 1, 4)
    return 0


def make_preamble(document_class: str) -> str:
    if document_class == "Springer CCIS (llncs)":
        return r"""\documentclass[runningheads]{llncs}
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
    return r"""\documentclass[12pt]{article}
\usepackage{fontspec}
\usepackage{polyglossia}
\setdefaultlanguage{english}
\setotherlanguage{tamil}
\setmainfont{TeX Gyre Termes}
\newfontfamily\tamilfont[Script=Tamil]{Noto Serif Tamil}
\usepackage{geometry}
\geometry{margin=1in}
\usepackage{graphicx}
\usepackage{array}
\usepackage{longtable}
\begin{document}
"""


def convert_docx(file_obj, title: str = "", author: str = "", document_class: str = "article",
                 anonymize: bool = False) -> tuple[str, list[str]]:
    doc = Document(file_obj)
    warnings = []
    body = []
    assets = {}
    image_counter = 0
    in_references = False
    bibliography = []
    list_items = []

    for block in iter_block_items(doc):
        if isinstance(block, Table):
            if list_items:
                body.append("\\begin{itemize}\n" + "\n".join(list_items) + "\n\\end{itemize}\n")
                list_items = []
            body.append(table_to_latex(block))
            continue

        raw = block.text.strip()
        inline_images = list(paragraph_images(block))
        heading = is_heading(block, raw) if raw else 0
        normalized = raw.lower().strip(" :")
        if normalized in REFERENCE_HEADINGS:
            if list_items:
                body.append("\\begin{itemize}\n" + "\n".join(list_items) + "\n\\end{itemize}\n")
                list_items = []
            in_references = True
            body.append("\\begin{thebibliography}{99}\n")
            continue

        if in_references and raw:
            match = re.match(r"^\s*(\d+)[.)]\s*(.*)$", raw, flags=re.S)
            if match:
                key = f"ref{match.group(1)}"
                bibliography.append(key)
                body.append("\\bibitem{" + key + "}" + latex_escape(match.group(2)) + "\n")
            else:
                body.append(latex_escape(raw) + "\n")
            continue

        if not raw and not inline_images:
            continue

        rendered = paragraph_text(block) if raw else ""
        if heading:
            if list_items:
                body.append("\\begin{itemize}\n" + "\n".join(list_items) + "\n\\end{itemize}\n")
                list_items = []
            command = {1: "section", 2: "subsection", 3: "subsubsection", 4: "paragraph"}[heading]
            body.append("\\" + command + "{" + rendered + "}\n")
        elif raw and "list bullet" in (block.style.name or "").lower():
            list_items.append("\\item " + rendered)
        else:
            if list_items:
                body.append("\\begin{itemize}\n" + "\n".join(list_items) + "\n\\end{itemize}\n")
                list_items = []
            body.append(rendered + "\n\n")

        for image_bytes, extension in paragraph_images(block):
            image_counter += 1
            filename = f"image_{image_counter:02d}.{extension}"
            assets[f"images/{filename}"] = image_bytes
            body.append(
                "\\begin{figure}[htbp]\n\\centering\n"
                + f"\\includegraphics[width=0.85\\linewidth]{{images/{filename}}}\n"
                + "\\end{figure}\n"
            )

    if list_items:
        body.append("\\begin{itemize}\n" + "\n".join(list_items) + "\n\\end{itemize}\n")
    if in_references:
        body.append("\\end{thebibliography}\n")

    reference_entries = extract_reference_entries(io.BytesIO(file_obj.getvalue())) if hasattr(file_obj, "getvalue") else []
    valid_keys = {key for key, _ in reference_entries}
    if valid_keys:
        body = [convert_numeric_citations(part, valid_keys) for part in body]

    safe_title = latex_escape(title.strip()) if title.strip() else ""
    safe_author = "" if anonymize else (latex_escape(author.strip()) if author.strip() else "")
    metadata = ""
    if safe_title:
        metadata += "\\title{" + safe_title + "}\n"
    if safe_author:
        metadata += "\\author{" + safe_author + "}\n"
    if safe_title or safe_author:
        metadata += "\\maketitle\n"

    if assets:
        warnings.append("Inline images were extracted at their paragraph locations. Complex wrapping, floating positions, and captions may need manual adjustment.")
    if not in_references:
        warnings.append("No recognized References/Bibliography heading was found; reference entries may remain ordinary paragraphs.")
    warnings.append("Review equations, footnotes, headers/footers, cross-references, citation commands, and all formatting before submission.")
    if anonymize:
        warnings.append("Author name was omitted. Check the document body, acknowledgements, file metadata, and self-citations for remaining identity clues.")

    source = make_preamble(document_class) + metadata + "\n".join(body) + "\n\\end{document}\n"
    return source, warnings


def convert_docx_bundle(file_obj, title: str = "", author: str = "", document_class: str = "article",
                        anonymize: bool = False):
    """Return LaTeX source, extracted assets, and conversion warnings."""
    if hasattr(file_obj, "seek"):
        file_obj.seek(0)
    source, warnings = convert_docx(file_obj, title, author, document_class, anonymize)
    if hasattr(file_obj, "seek"):
        file_obj.seek(0)
    doc = Document(file_obj)
    assets = {}
    # Images are extracted in convert_docx's source generation; rebuild assets in the same order.
    image_counter = 0
    for block in iter_block_items(doc):
        if isinstance(block, Paragraph):
            for image_bytes, extension in paragraph_images(block):
                image_counter += 1
                assets[f"images/image_{image_counter:02d}.{extension}"] = image_bytes
    reference_entries = extract_reference_entries(io.BytesIO(file_obj.getvalue())) if hasattr(file_obj, "getvalue") else []
    bibtex = build_bibtex(reference_entries)
    return source, assets, warnings, bibtex


def bibtex_escape(value: str) -> str:
    """Escape text for a BibTeX field while retaining Unicode."""
    return (value.replace("\\", r"\textbackslash ")
                 .replace("{", r"\{").replace("}", r"\}")
                 .replace("&", r"\&").replace("%", r"\%")
                 .replace("_", r"\_").replace("#", r"\#"))


def extract_reference_entries(file_obj):
    """Extract numbered reference paragraphs into conservative BibTeX @misc entries."""
    if hasattr(file_obj, "seek"):
        file_obj.seek(0)
    doc = Document(file_obj)
    in_references = False
    entries = []
    for block in iter_block_items(doc):
        if not isinstance(block, Paragraph):
            continue
        raw = block.text.strip()
        normalized = raw.lower().strip(" :")
        if normalized in REFERENCE_HEADINGS:
            in_references = True
            continue
        if not in_references or not raw:
            continue
        match = re.match(r"^\s*(\d+)[.)]\s*(.+)$", raw, flags=re.S)
        if not match:
            continue
        number, text = match.group(1), match.group(2).strip()
        key = f"ref{number}"
        year_match = re.search(r"\b(18|19|20)\d{2}[a-z]?\b", text)
        year = year_match.group(0) if year_match else ""
        author = text.split("(", 1)[0].strip(" .") if year else ""
        fields = [f"  title = {{{bibtex_escape(text)}}}"]
        if author:
            fields.append(f"  author = {{{bibtex_escape(author)}}}")
        if year:
            fields.append(f"  year = {{{year}}}")
        entries.append((key, "@misc{" + key + ",\n" + ",\n".join(fields) + "\n}"))
    if hasattr(file_obj, "seek"):
        file_obj.seek(0)
    return entries


def convert_numeric_citations(text: str, valid_keys: set[str]) -> str:
    """Convert bracketed numeric citations to LaTeX cite commands when keys exist."""
    pattern = re.compile(r"\[(\d+(?:\s*[,;]\s*\d+)*)\]")
    def replace(match):
        numbers = re.split(r"\s*[,;]\s*", match.group(1))
        keys = [f"ref{number}" for number in numbers]
        if not all(key in valid_keys for key in keys):
            return match.group(0)
        return r"\cite{" + ",".join(keys) + "}"
    return pattern.sub(replace, text)


def build_bibtex(entries) -> str:
    """Build a UTF-8 BibTeX database from parsed reference entries."""
    return "\n\n".join(entry for _, entry in entries) + ("\n" if entries else "")

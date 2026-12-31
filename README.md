# Word-to-LaTeX-Converter

A multilingual Microsoft Word (.docx) to LaTeX converter with Tamil Unicode support and an initial Springer CCIS (LLNCS) document option.

## Current features

- Upload a .docx document in a Streamlit interface.
- Convert paragraphs, Word heading styles, and numbered section headings.
- Preserve basic bold, italic, and underline formatting.
- Convert basic bullet lists and tables.
- Preserve Tamil Unicode using XeLaTeX font configuration.
- Extract inline images in paragraph order and add figure environments.
- Convert recognized numbered reference sections into LaTeX bibliography entries.
- Convert numeric in-text citations such as [1] and [1, 2] into LaTeX cite commands when matching numbered references are found.
- Export a UTF-8 BibTeX references.bib file with conservative @misc entries.
- Optional double-blind mode omits the author field supplied in the app.
- Preview and download generated .tex source, BibTeX, and a ZIP bundle with images.
- Run automated tests with GitHub Actions.

## Run locally

Python 3.10 or later is recommended.

~~~bash
python -m venv .venv
# Windows PowerShell:
.venv\Scripts\Activate.ps1
# macOS/Linux:
source .venv/bin/activate

pip install -r requirements.txt
streamlit run app.py
~~~

## Compile output

Compile with XeLaTeX. Install TeX Gyre Termes and Noto Serif Tamil, or change the font names in the generated preamble to fonts available on your system. For Springer CCIS output, obtain the official LLNCS class and associated files from the Springer author package and place them beside the generated .tex file.

The generated .tex currently uses a thebibliography environment so its numeric cite commands work directly. The exported references.bib is a separate editable BibTeX database for users who wish to switch their project to a BibTeX workflow.

## Citation and BibTeX limitations

The current citation matcher supports bracketed numeric forms such as [1] and [1, 2] only, and only when the corresponding numbered entries are found under a recognized bibliography heading. BibTeX records are conservatively exported as @misc entries using the original reference string as the title; metadata classification into books, articles, publishers, DOI, volume, and pages is not yet automatic. Author-date citations (APA/Harvard), MLA, footnotes, and complex citation styles require manual review.

## Double-blind review

The app's double-blind option omits the author field entered in the sidebar. It cannot guarantee full anonymization: inspect acknowledgements, self-citations, document properties, image contents, and other identifying material before submission.

## Known limitations

This is an early conversion tool, not a complete reproduction of Word formatting or a certified Springer submission validator. Inline images are inserted at paragraph level, but exact Word anchoring, text wrapping, captions, and floating placement may differ. Images inside table cells may not be extracted. Headers and footers, footnotes, equations, cross-references, advanced numbering, and complex page layouts may need manual correction. Always compare the output with the original Word document and current Springer CCIS instructions.

## Project structure

- app.py — Streamlit user interface
- converter.py — DOCX parsing, LaTeX generation, citation conversion, and BibTeX export
- requirements.txt — Python dependencies
- tests/ — automated conversion tests
- .github/workflows/tests.yml — GitHub Actions test workflow

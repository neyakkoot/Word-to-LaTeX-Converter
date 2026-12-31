# Word-to-LaTeX-Converter

A multilingual Microsoft Word (.docx) to LaTeX converter with Tamil Unicode support and an initial Springer CCIS (LLNCS) document option.

## Current features

- Upload a .docx document in a Streamlit interface.
- Convert paragraphs and common Word heading styles.
- Preserve basic bold, italic, and underline run formatting.
- Convert basic bullet/numbered list paragraphs and tables.
- Preserve Tamil Unicode text for XeLaTeX workflows.
- Extract embedded inline images into an images folder and add figure commands to LaTeX.
- Preview and download generated .tex source.
- Download a ZIP bundle containing the .tex file and extracted images.
- Select a standard article or Springer CCIS (llncs) document preamble.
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

Compile with XeLaTeX. Install a Tamil Unicode font such as Noto Serif Tamil. For Springer CCIS output, obtain the official LLNCS class and associated files from the Springer author package and place them beside the generated .tex file. Springer class files are not redistributed by this project.

## Known limitations

This is an early conversion tool, not a complete reproduction of Word formatting or a certified Springer submission validator. Extracted images are currently appended as figure environments rather than restored to their exact original inline positions; captions and sizes may need manual adjustment. Images inside table cells may not be extracted. Headers and footers, footnotes, tracked changes, equations, citations, cross-references, advanced numbering, and complex page layouts may need manual correction. Always compare the output with the original Word document and the current Springer CCIS author instructions.

## Project structure

- app.py — Streamlit user interface
- converter.py — DOCX parsing, LaTeX generation, and image extraction
- requirements.txt — Python dependencies
- tests/ — automated conversion tests
- .github/workflows/tests.yml — GitHub Actions test workflow

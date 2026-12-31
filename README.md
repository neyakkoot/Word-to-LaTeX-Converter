# Word-to-LaTeX-Converter

A multilingual Microsoft Word (.docx) to LaTeX converter with Tamil Unicode support and an initial Springer CCIS (LLNCS) document option.

## Features in this first MVP

- Upload a .docx file in a simple Streamlit interface.
- Convert paragraphs, common heading styles, basic lists, and tables.
- Preserve Tamil Unicode text for XeLaTeX workflows.
- Preview and download the generated .tex source.
- Select a standard article or Springer CCIS (llncs) document preamble.

## Run locally

1. Install Python 3.10 or later.
2. Create and activate a virtual environment.
3. Install dependencies:

   pip install -r requirements.txt

4. Start the application:

   streamlit run app.py

## Tamil and XeLaTeX

Compile the standard output with XeLaTeX and install a Tamil Unicode font such as Noto Serif Tamil. For the Springer CCIS option, obtain the official LLNCS class and associated files from the Springer author package and place them beside the generated .tex file. The converter does not redistribute Springer class files.

## Current limitations

This is an early converter, not a complete reproduction of Word formatting or a certified Springer submission validator. Complex page layouts, headers and footers, footnotes, tracked changes, equations, citations, embedded images, captions, cross-references, and advanced numbering may require manual correction. Always compare the output with the original Word document and the current Springer CCIS author instructions.

## Project structure

- app.py — Streamlit user interface
- converter.py — DOCX parsing and LaTeX generation
- requirements.txt — Python dependencies

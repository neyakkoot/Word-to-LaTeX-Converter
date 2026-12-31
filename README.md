# Word-to-LaTeX-Converter

A multilingual Microsoft Word (.docx) to LaTeX converter with Tamil Unicode support. The project includes a Python/Streamlit prototype and a browser-only GitHub Pages converter.

## Live browser converter

Open: https://neyakkoot.github.io/Word-to-LaTeX-Converter/converter.html

https://neyakkoot.github.io/Word-to-LaTeX-Converter/

The GitHub Pages version processes the selected DOCX locally in the browser. It does not upload the document to a project server. Mammoth.js reads DOCX content and JSZip creates the downloadable project archive; these libraries are loaded from a CDN, so an internet connection is required.

### Browser converter features

- Upload Microsoft Word .docx.
- Convert paragraphs, headings, basic bold/italic/underline, lists and tables.
- Preserve Tamil Unicode using a XeLaTeX/polyglossia preamble and Tamil font configuration.
- Extract supported inline images into an images/ folder.
- Generate a LaTeX .tex file and a ZIP project.
- Detect a simple numbered References section and create basic @misc BibTeX entries.
- Convert matching numeric citations such as [1] to \cite{ref1}.
- Optional double-blind mode omits the author field entered in the web form.

## Important limitations

This is an early browser-side converter, not a full-fidelity Word renderer or a certified Springer submission validator. Complex page layouts, headers/footers, footnotes, equations, captions, cross-references, nested lists, table cell images, and exact image anchoring may need manual correction. APA, MLA and Harvard author-date citation conversion are not fully implemented; those selections currently require manual review. BibTeX metadata classification is basic and exports conservative @misc entries.

The generated Springer CCIS document requires the official llncs.cls and related Springer author-kit files, which users must obtain from Springer. Compile with XeLaTeX and check all fonts and formatting before submission.

## Python prototype

Run locally:

~~~bash
pip install -r requirements.txt
streamlit run app.py
~~~

## Project structure

- docs/index.html — project homepage
- docs/converter.html — browser converter interface
- docs/js/converter.js — client-side DOCX-to-LaTeX conversion
- app.py — Python/Streamlit prototype
- converter.py — Python conversion engine
- tests/ — Python tests
- .github/workflows/static.yml — GitHub Pages deployment
- .github/workflows/tests.yml — Python test workflow

Always compare the generated LaTeX/PDF against the original Word document and the current Springer CCIS instructions before submission.

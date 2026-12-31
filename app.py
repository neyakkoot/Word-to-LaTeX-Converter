import io
import zipfile
import streamlit as st
from converter import convert_docx_bundle

st.set_page_config(page_title="Word to LaTeX Converter", page_icon="📝", layout="wide")
st.title("Word to LaTeX Converter")
st.caption("Multilingual DOCX conversion with Tamil Unicode support")

with st.sidebar:
    st.header("Document settings")
    title = st.text_input("Document title")
    author = st.text_input("Author name")
    document_class = st.selectbox(
        "LaTeX format",
        ["Standard XeLaTeX article", "Springer CCIS (llncs)"],
        help="The Springer option requires the official llncs class files supplied with your author kit.",
    )
    anonymize = st.checkbox(
        "Double-blind submission (omit author details)",
        value=(document_class == "Springer CCIS (llncs)"),
        help="Omits the author field entered above. You must also inspect acknowledgements, self-citations, and document metadata.",
    )

uploaded = st.file_uploader("Upload a Microsoft Word document (.docx)", type=["docx"])
if uploaded:
    st.success(f"Uploaded: {uploaded.name}")
    if st.button("Convert to LaTeX", type="primary"):
        try:
            source, assets, warnings, bibtex = convert_docx_bundle(
                io.BytesIO(uploaded.getvalue()),
                title=title,
                author=author,
                document_class=document_class,
                anonymize=anonymize,
            )
            bundle = io.BytesIO()
            with zipfile.ZipFile(bundle, "w", zipfile.ZIP_DEFLATED) as archive:
                archive.writestr("converted_document.tex", source.encode("utf-8"))
                if bibtex:
                    archive.writestr("references.bib", bibtex.encode("utf-8"))
                for asset_path, asset_bytes in assets.items():
                    archive.writestr(asset_path, asset_bytes)
                archive.writestr(
                    "README.txt",
                    "Compile converted_document.tex with XeLaTeX. "
                    "Keep the images folder beside the .tex file. "
                    "For Springer CCIS, add the official llncs.cls and related files from your author kit.\n",
                )
            st.session_state["latex_source"] = source
            st.session_state["latex_assets"] = assets
            st.session_state["bibtex_source"] = bibtex
            st.session_state["conversion_warnings"] = warnings
            st.session_state["latex_bundle"] = bundle.getvalue()
        except Exception as exc:
            st.error("The document could not be converted. Please check that it is a valid .docx file.")
            st.exception(exc)

if "latex_source" in st.session_state:
    st.subheader("LaTeX source preview")
    st.code(st.session_state["latex_source"], language="latex")
    st.download_button(
        "Download .tex file",
        data=st.session_state["latex_source"].encode("utf-8"),
        file_name="converted_document.tex",
        mime="text/x-tex",
    )
    st.download_button(
        "Download LaTeX project ZIP (with images)",
        data=st.session_state["latex_bundle"],
        file_name="latex_project_bundle.zip",
        mime="application/zip",
        type="primary",
    )
    st.caption(f"Extracted images: {len(st.session_state.get('latex_assets', {}))}")
    if st.session_state.get("bibtex_source"):
        st.subheader("BibTeX preview")
        st.code(st.session_state["bibtex_source"], language="bibtex")
        st.download_button(
            "Download references.bib",
            data=st.session_state["bibtex_source"].encode("utf-8"),
            file_name="references.bib",
            mime="application/x-bibtex",
        )
    st.subheader("Review notes")
    for warning in st.session_state.get("conversion_warnings", []):
        st.warning(warning)
else:
    st.info("Upload a .docx file and select Convert to LaTeX to see the generated source.")

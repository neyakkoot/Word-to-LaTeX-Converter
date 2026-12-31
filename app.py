import io
import streamlit as st
from converter import convert_docx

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

uploaded = st.file_uploader("Upload a Microsoft Word document (.docx)", type=["docx"])
if uploaded:
    st.success(f"Uploaded: {uploaded.name}")
    if st.button("Convert to LaTeX", type="primary"):
        try:
            source, warnings = convert_docx(
                io.BytesIO(uploaded.getvalue()),
                title=title,
                author=author,
                document_class=document_class,
            )
            st.session_state["latex_source"] = source
            st.session_state["conversion_warnings"] = warnings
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
    st.subheader("Review notes")
    for warning in st.session_state.get("conversion_warnings", []):
        st.warning(warning)
else:
    st.info("Upload a .docx file and select Convert to LaTeX to see the generated source.")

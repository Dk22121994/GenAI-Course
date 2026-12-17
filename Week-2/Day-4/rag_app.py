import os
import tempfile
from pathlib import Path
from dotenv import load_dotenv

import streamlit as st
from langchain_community.document_loaders import PyPDFLoader
from langchain_community.vectorstores import FAISS
from langchain_core.prompts import ChatPromptTemplate
from langchain_huggingface import HuggingFaceEmbeddings
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langsmith import traceable
from langsmith.wrappers import wrap_openai
from openai import OpenAI

load_dotenv()

st.set_page_config(
    page_title="Company Policy & FAQ RAG",
    page_icon="📄",
    layout="wide",
    initial_sidebar_state="expanded",
)


def inject_custom_css() -> None:
    """Inject lightweight custom CSS to polish cards, badges, and spacing."""
    st.markdown(
        """
        <style>
            .hero-banner {
                background: linear-gradient(135deg, #0f172a 0%, #1e3a8a 100%);
                color: #ffffff;
                padding: 1.5rem 1.75rem;
                border-radius: 14px;
                margin-bottom: 1.25rem;
                border: 1px solid rgba(255, 255, 255, 0.12);
            }
            .hero-banner h1 {
                margin: 0 0 0.35rem 0;
                font-size: 1.85rem;
                color: #ffffff;
            }
            .hero-banner p {
                margin: 0;
                color: #dbeafe;
                font-size: 0.98rem;
            }
            .answer-card {
                background-color: #f8fafc;
                border: 1px solid #e2e8f0;
                border-left: 5px solid #2563eb;
                border-radius: 12px;
                padding: 1.25rem 1.4rem;
                margin-top: 0.5rem;
                margin-bottom: 1rem;
                color: #0f172a;
                line-height: 1.6;
            }
            .source-pill {
                display: inline-block;
                background-color: #eff6ff;
                color: #1d4ed8;
                border: 1px solid #bfdbfe;
                padding: 0.3rem 0.7rem;
                border-radius: 999px;
                font-size: 0.85rem;
                font-weight: 600;
                margin: 0.2rem 0.35rem 0.2rem 0;
            }
        </style>
        """,
        unsafe_allow_html=True,
    )


def format_docs(docs: list) -> str:
    """Format retrieved LangChain Document chunks into a labeled context string for the LLM."""
    formatted = []
    for i, doc in enumerate(docs, start=1):
        # Prefer custom metadata added during ingestion, falling back to PyPDFLoader defaults.
        source_name = doc.metadata.get("source_file", doc.metadata.get("source", "unknown.pdf"))
        page_num = doc.metadata.get("page_number", doc.metadata.get("page", 0) + 1)
        formatted.append(
            f"[Excerpt {i} | File: {source_name} | Page: {page_num}]\n{doc.page_content}"
        )
    return "\n\n".join(formatted)


def build_faiss_store(uploaded_files: list) -> tuple[FAISS, int]:
    """Load uploaded PDFs, split into overlapping chunks, embed locally, and save a FAISS index."""
    # Split text into ~1000-character chunks with 200-character overlap so context isn't cut abruptly.
    splitter = RecursiveCharacterTextSplitter(
        chunk_size=1000,
        chunk_overlap=200,
        separators=["\n\n", "\n", ". ", " ", ""],
    )
    all_chunks = []

    # Create a temporary directory that cleans itself up automatically after processing files.
    with tempfile.TemporaryDirectory() as tmp_dir:
        for uploaded_file in uploaded_files:
            # Write uploaded bytes to disk because PyPDFLoader expects a file path.
            temp_path = Path(tmp_dir) / uploaded_file.name
            temp_path.write_bytes(uploaded_file.getvalue())

            loader = PyPDFLoader(str(temp_path))
            pages = loader.load()

            # Attach clean file name and 1-based page numbers before chunking so every chunk inherits them.
            for page_doc in pages:
                zero_based_page = page_doc.metadata.get("page", 0)
                page_doc.metadata["source_file"] = uploaded_file.name
                page_doc.metadata["page_number"] = zero_based_page + 1

            chunks = splitter.split_documents(pages)
            all_chunks.extend(chunks)

    # Generate embeddings locally with HuggingFace and persist the FAISS index to disk.
    embeddings = HuggingFaceEmbeddings(model_name="all-MiniLM-L6-v2")
    vector_store = FAISS.from_documents(all_chunks, embeddings)
    vector_store.save_local("faiss_store_company_policies")
    return vector_store, len(all_chunks)


@traceable(name="Company Policy RAG Answer")
def generate_answer_with_openai(question: str, context: str) -> str:
    """Build messages from the prompt template and call a LangSmith-wrapped OpenAI client."""
    prompt = ChatPromptTemplate.from_messages(
        [
            (
                "system",
                "You are a helpful internal workplace assistant answering questions "
                "from company policies, employee handbooks, and FAQs. Answer "
                "strictly using the provided excerpts. Do not guess or invent "
                "policies not present in the context. If different documents or "
                "pages state different rules or numbers, clearly point out the "
                "disagreement and cite which document says what.",
            ),
            (
                "human",
                "Question: {question}\n\nExcerpts:\n{context}",
            ),
        ]
    )

    # Convert the ChatPromptTemplate into OpenAI-compatible role/content message dicts.
    formatted_messages = prompt.format_messages(question=question, context=context)
    openai_messages = [
        {"role": "system" if msg.type == "system" else "user", "content": msg.content}
        for msg in formatted_messages
    ]

    # wrap_openai patches the OpenAI client so chat.completions calls are traced in LangSmith.
    client = wrap_openai(OpenAI())
    completion = client.chat.completions.create(
        model="gpt-4o-mini",
        temperature=0,
        messages=openai_messages,
    )
    return completion.choices[0].message.content or ""


def render_sidebar(uploaded_files: list | None) -> None:
    """Render status indicators, uploaded file summary, and quick sample prompts in the sidebar."""
    with st.sidebar:
        st.header("Knowledge Base Status")

        if "store" in st.session_state:
            st.metric("Indexed Chunks", st.session_state["chunk_count"])
            st.caption("Saved locally to `faiss_store_company_policies`")
        else:
            st.info("No documents indexed yet.")

        if uploaded_files:
            st.markdown("**Uploaded Files**")
            for f in uploaded_files:
                size_kb = f.size / 1024
                st.markdown(f"- `{f.name}` ({size_kb:.1f} KB)")

        st.divider()
        st.markdown("**Try Sample Questions**")
        sample_questions = [
            "How many leave days do new joiners get?",
            "What is the expense reimbursement process?",
            "Do any documents mention conflicting rules?",
        ]
        for q in sample_questions:
            # Clicking a sample button queues the question in session state.
            if st.button(q, use_container_width=True):
                st.session_state["active_question"] = q


def render_sources(retrieved_docs: list) -> None:
    """Display unique file/page source pills and expandable excerpts below the answer."""
    st.markdown("### Sources")

    seen_sources = set()
    unique_sources = []
    for doc in retrieved_docs:
        source_file = doc.metadata.get(
            "source_file", doc.metadata.get("source", "unknown.pdf")
        )
        page_num = doc.metadata.get("page_number", doc.metadata.get("page", 0) + 1)
        key = (source_file, page_num)
        if key not in seen_sources:
            seen_sources.add(key)
            unique_sources.append((source_file, page_num))

    # Render clean badge pills for each unique cited file and page.
    pills_html = "".join(
        f'<span class="source-pill">📄 {fname} · Page {pnum}</span>'
        for fname, pnum in unique_sources
    )
    st.markdown(pills_html, unsafe_allow_html=True)

    # Allow users to inspect the exact retrieved passages behind the answer.
    with st.expander("Inspect retrieved excerpts"):
        for idx, doc in enumerate(retrieved_docs, start=1):
            source_file = doc.metadata.get(
                "source_file", doc.metadata.get("source", "unknown.pdf")
            )
            page_num = doc.metadata.get("page_number", doc.metadata.get("page", 0) + 1)
            st.markdown(f"**Excerpt {idx} — `{source_file}` (Page {page_num})**")
            st.write(doc.page_content)
            if idx < len(retrieved_docs):
                st.divider()


def main() -> None:
    """Coordinate UI layout, document indexing, retrieval, and answer rendering."""
    inject_custom_css()

    st.markdown(
        """
        <div class="hero-banner">
            <h1>📄 Company Policy, Handbook &amp; FAQ Assistant</h1>
            <p>Upload multiple PDFs together (such as <code>policy.pdf</code>, <code>handbook.pdf</code>, and <code>faq.pdf</code>) into a single FAISS index with exact file &amp; page citations.</p>
        </div>
        """,
        unsafe_allow_html=True,
    )

    # Stop early with a clear message if the OpenAI API key isn't configured.
    if not os.getenv("OPENAI_API_KEY"):
        st.error(
            "OPENAI_API_KEY is not set in the environment. "
            "Export OPENAI_API_KEY (or add it to `.env`) before running `streamlit run rag_app.py`."
        )
        st.stop()

    upload_col, info_col = st.columns([2.2, 1], gap="large")

    with upload_col:
        uploaded_files = st.file_uploader(
            "Upload PDFs",
            type="pdf",
            accept_multiple_files=True,
            help="Select multiple PDFs together, e.g., policy.pdf, handbook.pdf, faq.pdf.",
        )

    with info_col:
        st.markdown("#### How it works")
        st.caption(
            "1. Select multiple PDFs at once.\n"
            "2. Chunks are embedded with `all-MiniLM-L6-v2` into one FAISS store.\n"
            "3. Ask questions to get answers with file & page sources."
        )

    # Build a signature of file names and sizes so changing uploads resets the old index.
    current_signature = (
        tuple((f.name, f.size) for f in uploaded_files) if uploaded_files else None
    )

    if current_signature != st.session_state.get("upload_signature"):
        st.session_state.pop("store", None)
        st.session_state.pop("chunk_count", None)
        st.session_state["upload_signature"] = current_signature

    # Index newly uploaded files once and store the FAISS index in st.session_state.
    if uploaded_files and "store" not in st.session_state:
        with st.spinner("Loading, chunking, and indexing PDFs into FAISS..."):
            store, chunk_count = build_faiss_store(uploaded_files)
            st.session_state["store"] = store
            st.session_state["chunk_count"] = chunk_count

    render_sidebar(uploaded_files)

    if "store" in st.session_state:
        st.success(f"Indexed {st.session_state['chunk_count']} chunks across your uploaded PDFs.")

    st.divider()

    # Apply any sample question clicked in the sidebar before rendering the text input.
    if "active_question" in st.session_state:
        st.session_state["question_input"] = st.session_state.pop("active_question")

    question = st.text_input(
        "Ask a question across your uploaded policy, handbook, and FAQ PDFs",
        key="question_input",
        placeholder="e.g., How many leave days do new joiners get?",
    )

    if question:
        if "store" not in st.session_state:
            st.warning("Please upload one or more PDFs first so they can be indexed.")
        else:
            # Retrieve top-4 most similar chunks across all indexed documents.
            retriever = st.session_state["store"].as_retriever(
                search_type="similarity",
                search_kwargs={"k": 4},
            )
            retrieved_docs = retriever.invoke(question)

            with st.spinner("Searching documents and generating answer..."):
                answer = generate_answer_with_openai(
                    question=question,
                    context=format_docs(retrieved_docs),
                )

            st.markdown("### Answer")
            st.markdown(
                f'<div class="answer-card">{answer}</div>',
                unsafe_allow_html=True,
            )
            render_sources(retrieved_docs)


if __name__ == "__main__":
    main()
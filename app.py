import os
import re
import uuid

import chromadb
import streamlit as st
from dotenv import load_dotenv
from groq import Groq
from pypdf import PdfReader
from chromadb.utils.embedding_functions import DefaultEmbeddingFunction

load_dotenv()

MODEL = "openai/gpt-oss-120b"
MAX_CHARS = 400
N_RESULTS = 3
RULES = ("You are Study Mate, a study assistant. Answer using ONLY the context given. "
         "Explain in simple English. "
         "If the answer is not in the context, reply exactly: I don't know.")

st.set_page_config(page_title="Study Mate", page_icon="📚")

api_key = os.getenv("GROQ_API_KEY")
if not api_key:
    st.error("GROQ_API_KEY missing. .env file check karo.")
    st.stop()


@st.cache_resource
def load_tools():
    return Groq(api_key=api_key), DefaultEmbeddingFunction(), chromadb.Client()


groq_client, embed, chroma = load_tools()


# ---------- 1. LOAD ----------
def read_file(uploaded):
    name = uploaded.name
    pages = []
    if name.lower().endswith(".pdf"):
        for number, page in enumerate(PdfReader(uploaded).pages, start=1):
            pages.append({"text": page.extract_text() or "", "source": name, "page": number})
    else:
        text = uploaded.getvalue().decode("utf-8", errors="ignore")
        pages.append({"text": text, "source": name, "page": 1})
    return pages


# ---------- 2. CHUNK ----------
def clean_text(text):
    return " ".join(text.split())


def chunk_sentences(text, max_chars=MAX_CHARS):
    sentences = re.split(r"(?<=[.!?])\s+", text)
    chunks, current = [], ""
    for s in sentences:
        if current and len(current) + 1 + len(s) > max_chars:
            chunks.append(current)
            current = s
        else:
            current = (current + " " + s).strip()
    if current:
        chunks.append(current)
    return chunks


def chunk_paragraphs(text, max_chars=MAX_CHARS):
    chunks = []
    for para in text.split("\n\n"):
        para = clean_text(para)
        if para:
            chunks += chunk_sentences(para, max_chars)
    return chunks


# ---------- 3. STORE ----------
def build_knowledge_base(files):
    chunks, skipped = [], []
    for uploaded in files:
        for page in read_file(uploaded):
            if not page["text"].strip():
                skipped.append(f'{page["source"]} page {page["page"]}')
                continue
            for piece in chunk_paragraphs(page["text"]):
                chunks.append({"text": piece, "source": page["source"], "page": page["page"]})

    name = st.session_state.kb_name
    try:
        chroma.delete_collection(name)
    except Exception:
        pass
    if chunks:
        col = chroma.create_collection(name=name, embedding_function=embed)
        col.upsert(
            documents=[c["text"] for c in chunks],
            metadatas=[{"source": c["source"], "page": c["page"]} for c in chunks],
            ids=[f"chunk{i}" for i in range(len(chunks))],
        )
    return {"chunks": len(chunks), "files": len(files), "skipped": skipped}


# ---------- 4. RETRIEVE ----------
def retrieve(question, n=N_RESULTS):
    col = chroma.get_collection(name=st.session_state.kb_name, embedding_function=embed)
    res = col.query(query_texts=[question], n_results=min(n, col.count()))
    return [
        {"text": t, "source": m["source"], "page": m["page"], "distance": d}
        for t, m, d in zip(res["documents"][0], res["metadatas"][0], res["distances"][0])
    ]


# ---------- 5. ANSWER ----------
def ask(question, found, history):
    context = "\n\n".join(f'[{c["source"]}, page {c["page"]}]\n{c["text"]}' for c in found)
    messages = [{"role": "system", "content": RULES}] + history
    messages.append({"role": "user", "content": f"Context:\n{context}\n\nQuestion: {question}"})
    r = groq_client.chat.completions.create(
        model=MODEL, messages=messages, temperature=0, max_tokens=500
    )
    return r.choices[0].message.content


def show_sources(sources):
    with st.expander("Sources"):
        for s in sources:
            st.markdown(f'**{s["source"]}**, page {s["page"]} (distance {s["distance"]:.2f})')
            st.caption(s["text"])


# ---------- 6. SCREEN ----------
st.session_state.setdefault("messages", [])
st.session_state.setdefault("kb_name", "kb_" + uuid.uuid4().hex[:12])
st.session_state.setdefault("kb_info", None)

with st.sidebar:
    st.header("1. Your documents")
    files = st.file_uploader("Upload .txt or .pdf", type=["txt", "pdf"], accept_multiple_files=True)
    if st.button("Build knowledge base", disabled=not files):
        with st.spinner("Indexing your files..."):
            st.session_state.kb_info = build_knowledge_base(files)
        st.session_state.messages = []
    info = st.session_state.kb_info
    if info:
        if info["chunks"]:
            st.success(f'Ready: {info["chunks"]} chunks from {info["files"]} file(s)')
        else:
            st.error("No text found. Scanned PDFs need OCR.")
        for p in info["skipped"]:
            st.warning(f"Skipped (no text): {p}")
    n_chunks = st.slider("Chunks per question", 1, 6, N_RESULTS)
    if st.button("Clear chat"):
        st.session_state.messages = []

st.title("📚 Study Mate")
st.caption("Upload your study materials, build your knowledge base, and get instant answers to your questions.")

ready = bool(st.session_state.kb_info and st.session_state.kb_info["chunks"])
if not ready:
    st.info("Start by uploading your PDF or TXT files, then click 'Build Knowledge Base' to begin.")

for m in st.session_state.messages:
    with st.chat_message(m["role"]):
        st.write(m["content"])
        if m.get("sources"):
            show_sources(m["sources"])

question = st.chat_input("Ask me question...", disabled=not ready)

if question:
    with st.chat_message("user"):
        st.write(question)
    with st.chat_message("assistant"):
        reply, found = None, []
        with st.spinner("Searching and thinking..."):
            try:
                found = retrieve(question, n_chunks)
                recent = st.session_state.messages[-6:]
                history = [{"role": m["role"], "content": m["content"]} for m in recent]
                reply = ask(question, found, history)
            except Exception as e:
                st.error(f"Error: {type(e).__name__}: {str(e)[:200]}")
        if reply is not None:
            st.write(reply)
            show_sources(found)
    if reply is not None:
        st.session_state.messages.append({"role": "user", "content": question})
        st.session_state.messages.append({"role": "assistant", "content": reply, "sources": found})
# Utility function for external import
def get_vectorstore():
    return get_or_build_vectorstore()
import time
import os
import json
import streamlit as st
from langchain_ollama import ChatOllama
from dotenv import load_dotenv
load_dotenv()

from langchain_community.vectorstores import FAISS
from langchain_community.embeddings import HuggingFaceEmbeddings
from langchain.text_splitter import RecursiveCharacterTextSplitter
from loader import load_confluence_docs



# ----------------- CONSTANTS ----------------- #
CHUNK_SIZE = 2500
CHUNK_OVERLAP = 100
TOP_K = 6
VECTORSTORE_PATH = "faiss_index"
EMBEDDING_MODEL_NAME = "sentence-transformers/all-MiniLM-L6-v2"
INDEXED_PAGES_FILE = "indexed_pages.json"

st.set_page_config(page_title="DevBot", page_icon="", layout="wide")
st.title("DevBot")


# ----------------- EMBEDDINGS ----------------- #
embeddings = HuggingFaceEmbeddings(model_name=EMBEDDING_MODEL_NAME)



# ----------------- LOAD OR BUILD FAISS INDEX ----------------- #
@st.cache_resource
def get_or_build_vectorstore():
    # Load existing FAISS index if it exists
    if os.path.exists(VECTORSTORE_PATH):
        st.write("📄 Loading existing FAISS index...")
        try:
            vectorstore = FAISS.load_local(VECTORSTORE_PATH, embeddings, allow_dangerous_deserialization=True)
            st.write("✅ Index loaded")
        except Exception as e:
            st.write(f"❌ Failed to load existing index: {e}")
            vectorstore = None
    else:
        vectorstore = None

    # Load previously indexed page URLs
    if os.path.exists(INDEXED_PAGES_FILE):
        with open(INDEXED_PAGES_FILE, "r") as f:
            indexed_urls = set(json.load(f))
    else:
        indexed_urls = set()

    # Load all docs from loader (hardcoded pages)
    docs = load_confluence_docs()
    if not docs:
        st.warning("No documents loaded from loader.")
        return vectorstore

    # Filter only new docs
    new_docs = [doc for doc in docs if doc.metadata["source"] not in indexed_urls]
    if not new_docs:
        st.write("No new pages to add to FAISS index.")
    else:
        st.write(f"Adding {len(new_docs)} new page(s) to FAISS index...")

    # Split new docs into chunks
    splitter = RecursiveCharacterTextSplitter(chunk_size=CHUNK_SIZE, chunk_overlap=CHUNK_OVERLAP)
    texts, metadatas = [], []

    for doc in new_docs:
        chunks = splitter.split_text(doc.page_content)
        for i, chunk in enumerate(chunks, start=1):
            texts.append(f"Title: {doc.metadata['title']}\nSource: {doc.metadata['source']}\n\n{chunk}")
            metadatas.append({"title": doc.metadata["title"], "source": doc.metadata["source"], "chunk": i})
        # Mark this doc as indexed
        indexed_urls.add(doc.metadata["source"])

    # Create or update FAISS index
    if vectorstore is None and texts:
        vectorstore = FAISS.from_texts(texts, embeddings, metadatas=metadatas)
        st.write(" Created new FAISS index.")
    elif texts:
        vectorstore.add_texts(texts, metadatas=metadatas)
        st.write(f" Added {len(texts)} new chunks to existing FAISS index.")

    # Save updated FAISS index and indexed URLs
    if vectorstore is not None:
        vectorstore.save_local(VECTORSTORE_PATH)
        with open(INDEXED_PAGES_FILE, "w") as f:
            json.dump(list(indexed_urls), f)
        st.write(f" Vectorstore saved/updated at '{VECTORSTORE_PATH}'")

    return vectorstore

vs = get_or_build_vectorstore()


# ----------------- DEBUG SECTION ----------------- #
with st.expander("🔍 Debug Info", expanded=False):
    st.write(f"Vectorstore type: {type(vs)}")
    if hasattr(vs, 'index'):
        st.write(f"Number of vectors in index: {vs.index.ntotal}")

    if st.button("Test Search"):
        test_query = "configuration"
        test_results = vs.similarity_search(test_query, k=2)
        st.write(f"Test search for '{test_query}' returned {len(test_results)} results:")
        for i, result in enumerate(test_results):
            st.write(f"Result {i+1}: {result.page_content[:100]}...")

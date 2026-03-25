"""
Vector Store — FAISS
Justification for FAISS over ChromaDB:
  • Entirely local, no server process needed.
  • Faster similarity search for our small-to-medium document set.
  • Serialises to two files (index.faiss + index.pkl) — easy to version-control.
  • ChromaDB adds network overhead and requires a running daemon.
"""

import os
from langchain_community.vectorstores import FAISS
from langchain_community.document_loaders import TextLoader
from langchain_text_splitters import RecursiveCharacterTextSplitter
from backend.rag.embedder import get_embeddings
from backend.config import DATA_PATHS, FAISS_PATH


def ingest_data():
    """Parse all data docs → chunk → embed → save FAISS index."""
    documents = []
    for path in DATA_PATHS:
        if os.path.exists(path):
            loader = TextLoader(path, encoding="utf-8")
            documents.extend(loader.load())
        else:
            print(f"[WARN] Data file not found: {path}")

    splitter = RecursiveCharacterTextSplitter(chunk_size=500, chunk_overlap=50)
    chunks = splitter.split_documents(documents)

    embeddings = get_embeddings()
    db = FAISS.from_documents(chunks, embeddings)
    db.save_local(FAISS_PATH)
    print(f"[INFO] FAISS index saved to {FAISS_PATH} ({len(chunks)} chunks)")


def load_vector_store():
    """Load FAISS index from disk. Runs ingest_data first if index is missing."""
    if not os.path.exists(os.path.join(FAISS_PATH, "index.faiss")):
        print("[INFO] FAISS index not found — running ingestion...")
        ingest_data()
    embeddings = get_embeddings()
    return FAISS.load_local(FAISS_PATH, embeddings, allow_dangerous_deserialization=True)

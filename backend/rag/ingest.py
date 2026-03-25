"""Run this script once to build (or rebuild) the FAISS vector index.

Usage:
    python -m backend.rag.ingest
"""

from backend.rag.vector_store import ingest_data

if __name__ == "__main__":
    ingest_data()

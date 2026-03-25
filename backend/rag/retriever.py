from backend.rag.vector_store import load_vector_store

# Load once at module import
_db = load_vector_store()
_retriever = _db.as_retriever(search_kwargs={"k": 5})


def query_rag(query: str) -> str:
    """Retrieve top-3 relevant chunks for a query and return them joined."""
    docs = _retriever.invoke(query)
    return "\n\n".join(d.page_content for d in docs)

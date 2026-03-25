from langchain_huggingface import HuggingFaceEmbeddings


def get_embeddings():
    """Return HuggingFace sentence-transformer embeddings (all-MiniLM-L6-v2)."""
    return HuggingFaceEmbeddings(model_name="all-MiniLM-L6-v2")

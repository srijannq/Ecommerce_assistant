import os
from dotenv import load_dotenv

load_dotenv()

GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "")
FAISS_PATH = "data/faiss_index"
DATA_PATHS = [
    "data/product_catalog/catalog.md",
    "data/product_manuals/ecommerce_manuals.md",
    "data/product_faqs/faqs.md",
    "data/troubleshooting_guides/guides.md",
    "data/policies/policies.md",
]

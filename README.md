# E-commerce Customer Support & Troubleshooting Assistant

> Project 4 — Amazon-style AI support powered by LLMs, RAG, tools, and memory.

---

## Architecture

```
Streamlit UI  (frontend/app.py)
      │
      ▼
FastAPI Backend  (backend/main.py)
  ┌───┼─────────────────────────┐
  ▼   ▼                         ▼
LLM    RAG Retriever         Tools
(Gemini) (FAISS/ChromaDB)  (Orders, Returns, Warranty, Shipping, Troubleshoot)
            │
            ▼
       Vector Store
       (data/faiss_index/)
```

---

## Folder Structure

```
ecommerce-assistant/
├── backend/
│   ├── main.py                  ← FastAPI app, routing, inline guardrails
│   ├── config.py
│   ├── tools/
│   │   ├── order_lookup.py
│   │   ├── return_check.py
│   │   ├── shipping_tracker.py
│   │   ├── warranty_check.py
│   │   └── troubleshooting.py
│   ├── rag/
│   │   ├── retriever.py
│   │   ├── vector_store.py
│   │   ├── embedder.py
│   │   └── ingest.py
│   ├── memory/
│   │   ├── entity_memory.py
│   │   ├── summary_memory.py
│   │   └── vector_memory.py
│   └── models/
│       └── schemas.py
├── frontend/
│   └── app.py                   ← Streamlit UI
├── evaluation/
│   ├── rag_eval.ipynb
│   ├── bleu_rouge.ipynb
│   ├── troubleshooting_eval.ipynb
│   └── latency_tests.ipynb
├── data/
│   ├── product_manuals/
│   ├── product_faqs/
│   ├── product_catalog/
│   ├── policies/
│   ├── troubleshooting_guides/
│   └── faiss_index/
├── .env
└── requirements.txt
```

---

## Setup

### 1. Install dependencies
```bash
pip install -r requirements.txt
```

### 2. Add your Gemini API key
Edit `.env`:
```
GEMINI_API_KEY=your_key_here
```

### 3. Build the FAISS vector index (first time only)
```bash
python -m backend.rag.ingest
```

### 4. Start the FastAPI backend
```bash
uvicorn backend.main:app --reload --host 0.0.0.0 --port 8000
```

### 5. Start the Streamlit frontend (new terminal)
```bash
streamlit run frontend/app.py
```

Open http://localhost:8501

---

## API Endpoints

| Method | Endpoint              | Description                        |
|--------|-----------------------|------------------------------------|
| POST   | `/chat`               | Main multi-turn chat               |
| POST   | `/order_status`       | Order lookup by order ID           |
| POST   | `/return_eligibility` | Check return eligibility           |
| POST   | `/shipping_status`    | Shipment tracking                  |
| POST   | `/rag`                | RAG retrieval only (no LLM)        |
| POST   | `/troubleshoot`       | Step-by-step troubleshooting       |
| GET    | `/health`             | Health check                       |

---

## Memory Design

| Module           | What it stores                                               | Why                                     |
|------------------|--------------------------------------------------------------|-----------------------------------------|
| **EntityMemory** | User ID, order IDs, product category/model, troubleshoot steps | Structured facts — avoids repeating questions |
| **SummaryMemory**| Recent turns verbatim + compressed summary of older turns   | Prevents LLM context overflow           |
| **VectorMemory** | Brand preferences, feedback sentiment patterns              | Long-term personalisation (optional)    |

---

## RAG Design

**Choice: FAISS over ChromaDB**
- Entirely local, no server process required.
- Faster similarity search for small-to-medium document sets.
- Serialises to two files — easy to version-control.
- ChromaDB introduces a running daemon and network overhead that is unnecessary here.

**RAG Steps:**
1. Load all docs from `data/` (catalog, manuals, FAQs, policies, guides).
2. Split into 500-token chunks with 50-token overlap.
3. Embed with `all-MiniLM-L6-v2` (HuggingFace).
4. Store in FAISS index (`data/faiss_index/`).
5. At query time, retrieve top-3 most similar chunks.
6. Pass chunks as context to Gemini for a grounded answer.

---

## Return Policy (per project spec)

| Category    | Return Window |
|-------------|---------------|
| Electronics | 10 days       |
| Clothing    | 30 days       |
| Jewelry     | 30 days       |

Opened electronics: reduced to 5-day window.

---

## Caching Strategy

- **Order lookups** — cached for 60 seconds (short TTL, status changes).
- **RAG context** — cached for 5 minutes (policy/manual content is static).
- Implemented with a lightweight in-memory dict in `backend/main.py`.
- Benefits: reduces LLM calls, lowers latency, handles repeated FAQ queries.

---

## Guardrails (simplified)

Inline in `backend/main.py`:
- Block empty or oversized inputs (> 2000 chars).
- Regex-based SQL injection and XSS detection.
- Output sanitisation: redacts credit card numbers and SSNs.
- Auto-escalation after 3 consecutive failed responses.

---

## Sample Conversations

**Order tracking**
> User: Where is my order ORD-20260318-002?
> Bot: 📦 Shipped — In Transit, Chicago IL. Estimated delivery 2026-03-28.

**Troubleshooting**
> User: My monitor has no signal
> Bot: 1. Check HDMI/DisplayPort cable… 2. Try a different cable… 3. Cycle inputs…

**Return eligibility**
> User: Can I return order ORD-20260320-001?
> Bot: ✅ Eligible — electronics order placed 5 days ago. 5 days remaining in your 10-day window.

**Policy RAG**
> User: What is your shipping cost?
> Bot: Standard shipping is free on orders over $50. Express is $9.99. Overnight is $19.99.

---

## Evaluation

Run notebooks in `evaluation/` while both servers are running:
- `rag_eval.ipynb` — Precision@k, Recall@k, Hit Rate
- `bleu_rouge.ipynb` — BLEU (troubleshooting), ROUGE-L (policy)
- `troubleshooting_eval.ipynb` — Diagnosis correctness, relevance, hallucination check
- `latency_tests.ipynb` — Latency per endpoint + sequential load test

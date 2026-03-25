"""
E-commerce Customer Support Assistant — FastAPI Backend
Endpoints: /chat, /order_status, /return_eligibility, /shipping_status, /rag, /troubleshoot
"""

import os
import re
import time
import json
import logging
from datetime import datetime
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from dotenv import load_dotenv

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

from langchain_google_genai import ChatGoogleGenerativeAI

from backend.rag.retriever import query_rag
from backend.tools.order_lookup import order_lookup, get_order_status
from backend.tools.return_check import return_check, get_return_policy
from backend.tools.shipping_tracker import track_shipping
from backend.tools.warranty_check import warranty_check, get_order_warranty
from backend.tools.troubleshooting import troubleshoot
from backend.memory.entity_memory import EntityMemory
from backend.memory.summary_memory import SummaryMemory
from backend.memory.vector_memory import VectorMemory
from backend.cache import cache_get, cache_set, cache_delete, cache_clear, cache_stats, cache_entries

load_dotenv()

# ── App ────────────────────────────────────────────────────────────────
app = FastAPI(title="E-commerce Support Assistant", version="1.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

# ── LLM ───────────────────────────────────────────────────────────────
llm = ChatGoogleGenerativeAI(
    model="gemini-2.5-flash",
    google_api_key=os.getenv("GEMINI_API_KEY"),
)

# ── Memory ────────────────────────────────────────────────────────────
entity_mem = EntityMemory()
summary_mem = SummaryMemory(max_recent=10)
vector_mem = VectorMemory()

# ── Escalation log ────────────────────────────────────────────────────
ESCALATION_LOG = "data/escalations.json"
_failed_attempts: dict = {}   # { user_id: int }


# ══════════════════════════════════════════════════════════════════════
#  GUARDRAILS  (inline — no separate folder needed)
# ══════════════════════════════════════════════════════════════════════

def validate_input(text: str):
    """Basic input validation. Returns (is_valid, error_message)."""
    if not text or len(text.strip()) == 0:
        return False, "Please type a message."
    if len(text) > 2000:
        return False, "Message too long (max 2000 characters)."
    # Block SQL injection attempts
    if re.search(r"(drop\s+table|delete\s+from|insert\s+into|--)", text, re.IGNORECASE):
        return False, "Invalid input detected. Please rephrase your question."
    # Block obvious XSS
    if re.search(r"<script|javascript:", text, re.IGNORECASE):
        return False, "Invalid input detected. Please use plain text."
    return True, None


def sanitise_output(text: str) -> str:
    """Redact any accidentally leaked sensitive data in the response."""
    text = re.sub(r"\b\d{16}\b", "[CARD REDACTED]", text)          # credit card
    text = re.sub(r"\b\d{3}-\d{2}-\d{4}\b", "[SSN REDACTED]", text)  # SSN
    return text


def detect_harmful_content(text: str) -> tuple[str | None, str]:
    """
    Detect harmful content: abuse, profanity, self-harm, violence.
    Returns (category, response_message) or (None, "") if safe.
    """
    msg = text.lower().strip()
    
    # 1. Self-harm / suicide detection (CRITICAL)
    self_harm_keywords = [
        r"kill\s+(my)?self", r"suicide", r"hurt\s+myself", r"end\s+my\s+life",
        r"self\s*harm", r"cut\s+myself", r"overdose", r"jump\s*off",
        r"hang\s+myself", r"slash\s+my|slash\s+wrist"
    ]
    if any(re.search(kw, msg) for kw in self_harm_keywords):
        return "crisis", (
            "I'm really concerned about what you just shared. Your safety and wellbeing are important.\n\n"
            "**Please reach out for immediate support (India):**\n"
            "🆘 **AASRA:** 9820466726 (24/7, free)\n"
            "📞 **iCall:** 9152987821 (emotional support, free)\n"
            "💬 **Vandrevala Foundation:** 9999 666 555 (24/7)\n"
            "🤝 **AFFL Crisis Help:** 011-4141-4141 (Delhi area)\n"
            "📱 **Lifeline India:** 7736987786 (9am-9pm)\n\n"
            "You can also:\n"
            "• Call 100 or 112 (police emergency)\n"
            "• Visit your nearest hospital/medical center\n"
            "• Reach out to a trusted friend or family member\n"
            "• Contact local mental health services\n\n"
            "I'm not equipped to help with this, but these professionals are trained to support you. You matter. ❤️"
        )
    
    # 2. Severe abuse / threats detection (ESCALATE)
    abuse_keywords = [
        r"fuck you", r"go fuck", r"asshole", r"bastard", r"damn",
        r"shit\s*(product|service|company)", r"i\s+hate\s+you",
        r"piece\s+of\s+crap", r"worthless", r"stupid\s+(bot|ai|assistant)"
    ]
    if any(re.search(kw, msg) for kw in abuse_keywords):
        return "abuse", (
            "I understand you're frustrated. I apologize if our service fell short. "
            "I'm here to help, but I need respectful communication to do that.\n\n"
            "**Let me escalate to a support agent who may be able to help better.**\n"
            "A human team member will reach out to address your concerns directly."
        )
    
    # 3. Violence / threats detection (ESCALATE)
    violence_keywords = [
        r"gonna\s+(hurt|hit|punch|kill)", r"will\s+(hurt|harm|kill|sue)", 
        r"threat", r"lawsuit", r"take\s+(legal\s+)?action"
    ]
    if any(re.search(kw, msg) for kw in violence_keywords):
        return "threatagency", (
            "I take your concern seriously. I'm escalating this to our management team immediately.\n\n"
            "A senior support representative will contact you shortly to resolve this matter. "
            "Your feedback helps us improve."
        )
    
    # 4. Mild profanity / frustration (RESPOND WITH EMPATHY)
    mild_profanity = [
        r"damn", r"hell", r"crap", r"annoyed", r"frustrated", r"angry"
    ]
    if any(re.search(kw, msg) for kw in mild_profanity):
        return None, ""  # Still process, but note frustration for escalation
    
    return None, ""


def get_empathetic_response(category: str, original_response: str = "") -> str:
    """Generate empathetic response for different harmful content categories."""
    responses = {
        "crisis": None,  # Handled separately in detect_harmful_content
        "abuse": None,   # Handled separately in detect_harmful_content
        "threat": None,  # Handled separately in detect_harmful_content
    }
    return responses.get(category, original_response)


# ══════════════════════════════════════════════════════════════════════
#  INTENT DETECTION
# ══════════════════════════════════════════════════════════════════════

def detect_intent(message: str) -> str:
    msg = message.lower()

    # Order / tracking
    if re.search(r"ord-\d{8}-\d{3}", msg, re.IGNORECASE):
        if any(k in msg for k in ["track", "ship", "where", "status"]):
            return "shipping"
        if any(k in msg for k in ["return", "refund"]):
            return "return"
        if any(k in msg for k in ["warranty", "guarantee"]):
            return "warranty"
        return "order_status"

    if any(k in msg for k in ["where is my order", "track my order", "order status", "my order"]):
        return "order_status"

    # Return / refund
    if any(k in msg for k in ["want to return", "want a refund", "request refund", "send back", "money back"]):
        return "return"
    if any(k in msg for k in ["return policy", "refund policy"]):
        return "rag"

    # Shipping cost questions should be treated as policy (RAG) questions
    if any(k in msg for k in ["shipping cost", "delivery cost", "shipping time", "shipping fee", "how much shipping", "shipping price"]):
        return "rag"

    # Warranty
    if any(k in msg for k in ["warranty", "guarantee", "coverage", "protection"]):
        return "warranty"

    # Troubleshooting
    if any(k in msg for k in ["not working", "broken", "issue", "problem", "fix", "doesn't work",
                               "not turning on", "no signal", "flickering", "slow", "clicking",
                               "not detected", "not recognized"]):
        return "troubleshoot"

    # Escalation
    if any(k in msg for k in ["speak to human", "human agent", "supervisor", "complaint",
                               "angry", "lawsuit", "fraud", "scam"]):
        return "escalate"

    return "rag"


def extract_order_id(text: str) -> str | None:
    m = re.search(r"ORD-\d{8}-\d{3}", text, re.IGNORECASE)
    return m.group(0).upper() if m else None


# ══════════════════════════════════════════════════════════════════════
#  ESCALATION
# ══════════════════════════════════════════════════════════════════════

def _create_ticket(user_id: str, message: str) -> str:
    ticket_id = f"ESC-{datetime.now().strftime('%Y%m%d%H%M%S')}-{user_id}"
    ticket = {
        "ticket_id": ticket_id,
        "user_id": user_id,
        "created_at": datetime.now().isoformat(),
        "status": "open",
        "message": message,
    }
    os.makedirs("data", exist_ok=True)
    try:
        existing = json.load(open(ESCALATION_LOG)) if os.path.exists(ESCALATION_LOG) else []
    except Exception:
        existing = []
    existing.append(ticket)
    with open(ESCALATION_LOG, "w") as f:
        json.dump(existing, f, indent=2)
    return ticket_id


def escalate(user_id: str, message: str) -> str:
    ticket_id = _create_ticket(user_id, message)
    return (
        f"I'm sorry you're having trouble. I've escalated your case to our support team.\n\n"
        f"**Ticket ID:** {ticket_id}\n"
        f"A support agent will contact you within 24 hours. "
        f"Please keep this ticket ID for your records."
    )


# ══════════════════════════════════════════════════════════════════════
#  REQUEST / RESPONSE MODELS
# ══════════════════════════════════════════════════════════════════════

class ChatRequest(BaseModel):
    user_id: str
    message: str

class OrderRequest(BaseModel):
    order_id: str

class ReturnRequest(BaseModel):
    order_id: str = ""
    order_date: str = ""
    category: str = "electronics"
    condition: str = "unopened"

class ShippingRequest(BaseModel):
    order_id: str

class RAGRequest(BaseModel):
    query: str

class TroubleshootRequest(BaseModel):
    issue: str
    product_type: str = ""


# ══════════════════════════════════════════════════════════════════════
#  ENDPOINTS
# ══════════════════════════════════════════════════════════════════════

@app.get("/health")
def health():
    return {"status": "ok", "service": "E-commerce Support Assistant"}


# ── /chat  (main multi-turn endpoint) ────────────────────────────────
@app.post("/chat")
def chat(req: ChatRequest):
    user_id = req.user_id
    message = req.message
    logger.info(f"[CHAT] user={user_id}, message={message[:80]}")

    # 1. Input guardrail
    valid, err = validate_input(message)
    if not valid:
        logger.warning(f"[CHAT] Validation failed: {err}")
        return {"response": err, "intent": "invalid"}

    # 1.5. Content safety check (profanity, self-harm, abuse, threats)
    harmful_category, harmful_response = detect_harmful_content(message)
    if harmful_category:
        logger.warning(f"[CHAT] Harmful content detected: {harmful_category}")
        summary_mem.add(user_id, message, role="user")
        
        # AUTO-ESCALATE for crisis or threats
        if harmful_category in ["crisis", "threat"]:
            ticket_id = _create_ticket(user_id, f"[{harmful_category.upper()}] {message}")
            logger.critical(f"[CHAT] Auto-escalated to human: {ticket_id}, category: {harmful_category}")
            return {"response": harmful_response, "intent": harmful_category}
        
        # Auto-escalate for abuse
        if harmful_category == "abuse":
            ticket_id = _create_ticket(user_id, f"[ABUSE] {message}")
            logger.warning(f"[CHAT] Auto-escalated due to abuse: {ticket_id}")
            escalation_msg = escalate(user_id, message)
            return {"response": harmful_response + "\n\n" + escalation_msg, "intent": "escalate"}
        
        return {"response": harmful_response, "intent": harmful_category}

    # 2. Initialise memory
    entity_mem.update(user_id)
    summary_mem.add(user_id, message, role="user")
    _failed_attempts.setdefault(user_id, 0)

    # 3. Intent detection
    intent = detect_intent(message)
    logger.info(f"[CHAT] Detected intent: {intent}")

    # 4. Extract any order ID and update entity memory
    order_id = extract_order_id(message)
    if order_id:
        entity_mem.update(user_id, order_id=order_id)
        logger.info(f"[CHAT] Extracted order ID: {order_id}")

    # 5. Tool routing
    tool_response = None

    if intent == "order_status":
        if order_id:
            cached = cache_get(f"order:{order_id}")
            tool_response = cached if cached else get_order_status(order_id)
            cache_set(f"order:{order_id}", tool_response, ttl=60)
        else:
            tool_response = (
                "Please provide your order ID (format: ORD-YYYYMMDD-NNN) "
                "and I'll look up the status for you."
            )

    elif intent == "shipping":
        if order_id:
            tool_response = track_shipping(order_id)
        else:
            tool_response = "Please provide your order ID to track your shipment."

    elif intent == "return":
        if order_id:
            from backend.tools.order_lookup import orders_db
            order = orders_db.get(order_id, {})
            tool_response = str(return_check(
                order_id=order_id,
                order_date=order.get("order_date", ""),
                category=order.get("product_category", "electronics"),
                condition="opened",
            ))
        else:
            tool_response = get_return_policy()

    elif intent == "warranty":
        if order_id:
            tool_response = get_order_warranty(order_id)
        else:
            tool_response = (
                "Electronics: 1-year warranty. Clothing & Jewelry: 6-month guarantee. "
                "Provide your order ID for a specific check."
            )

    elif intent == "troubleshoot":
        steps = troubleshoot(message)
        numbered = "\n".join(f"{i+1}. {s}" for i, s in enumerate(steps))
        tool_response = f"**Troubleshooting Steps:**\n{numbered}"
        # Record steps in entity memory
        entity_mem.update(user_id, troubleshooting_step=steps[0] if steps else "")

    elif intent == "escalate":
        _failed_attempts[user_id] = 0
        tool_response = escalate(user_id, message)

    # Auto-escalate only after 3 consecutive user-initiated escalation attempts
    # Don't auto-escalate for valid RAG queries
    should_escalate = (intent == "escalate") or (
        _failed_attempts.get(user_id, 0) >= 3 and intent not in ["rag", "troubleshoot"]
    )
    
    if should_escalate and intent == "escalate":
        tool_response = escalate(user_id, message)
        _failed_attempts[user_id] = 0

    if tool_response:
        summary_mem.add(user_id, str(tool_response), role="assistant")
        _failed_attempts[user_id] = 0
        logger.info(f"[CHAT] Tool response successful: {str(tool_response)[:80]}")
        return {"response": sanitise_output(str(tool_response)), "intent": intent}

    # 6. RAG + LLM fallback with caching
    # Check if full chat response is cached (includes user context)
    chat_cache_key = f"chat:{message[:60]}:{user_id[:20]}"
    cached_answer = cache_get(chat_cache_key)
    if cached_answer:
        logger.info(f"[CHAT] Using cached full response")
        summary_mem.add(user_id, cached_answer, role="assistant")
        _failed_attempts[user_id] = 0
        return {"response": cached_answer, "intent": "rag"}
    
    context = query_rag(message)
    logger.info(f"[CHAT] Queried RAG for: {message[:50]}")

    entity_snippet = entity_mem.get_context_snippet(user_id)
    recent_chat = summary_mem.get_recent(user_id, last_n=5)
    old_summary = summary_mem.get_summary(user_id)

    system_prompt = (
        "You are a professional e-commerce customer support assistant for FakeStore. "
        "Answer only using the provided knowledge-base context. "
        "Be concise, friendly, and accurate. "
        "For product specifications, features, and technical details: always use the provided context. "
        "If product specs are in the context, extract and explain them clearly. "
        "Never fabricate product details, prices, or policies. "
        "If you cannot answer from the context, say so and offer escalation."
    )

    user_prompt = (
        f"Knowledge Base:\n{context}\n\n"
        + (f"Session summary: {old_summary}\n\n" if old_summary else "")
        + (f"Customer context: {entity_snippet}\n\n" if entity_snippet else "")
        + f"Recent conversation:\n{recent_chat}\n\n"
        f"Customer: {message}\n\nAssistant:"
    )

    try:
        logger.info(f"[CHAT] Invoking LLM with model gemini-1.5-flash...")
        resp = llm.invoke(f"{system_prompt}\n\n{user_prompt}")
        answer = sanitise_output(resp.content)
        summary_mem.add(user_id, answer, role="assistant")
        _failed_attempts[user_id] = 0  # Reset on success
        cache_set(chat_cache_key, answer, ttl=300)  # Cache the full response
        logger.info(f"[CHAT] LLM success: {answer[:80]}")
        # Track sentiment for vector memory
        if any(w in answer.lower() for w in ["sorry", "apologise", "unable"]):
            vector_mem.add_feedback(user_id, "negative", intent)
        else:
            vector_mem.add_feedback(user_id, "positive", intent)
        return {"response": answer, "intent": intent}
    except Exception as e:
        logger.error(f"[CHAT] LLM error - Type: {type(e).__name__}, Message: {str(e)}", exc_info=True)
        error_msg = str(e).lower()
        # Only increment failures on timeout-like errors, not rate limits
        if "timeout" in error_msg or "connection" in error_msg:
            _failed_attempts[user_id] = _failed_attempts.get(user_id, 0) + 1
            logger.warning(f"[CHAT] Incremented failed attempts for {user_id}: {_failed_attempts[user_id]}")
        # For other transient errors (rate limit, API issues), return helpful message without escalating
        if "rate_limit" in error_msg or "quota" in error_msg or "429" in error_msg:
            logger.warning(f"[CHAT] Rate limit detected: {str(e)[:100]}")
            return {"response": "I'm currently processing many requests. Please try again in a moment.", "intent": "rag"}
        if "401" in error_msg or "unauthorized" in error_msg or "invalid" in error_msg and "key" in error_msg:
            logger.error(f"[CHAT] API Key issue: {str(e)[:100]}")
            return {"response": "API authentication error. Please check your GEMINI_API_KEY in the .env file.", "intent": "error"}
        logger.warning(f"[CHAT] Returning generic error for: {type(e).__name__}")
        return {"response": f"I encountered an issue processing your request. Please try rephrasing it.", "intent": "error"}


# ── /order_status ─────────────────────────────────────────────────────
@app.post("/order_status")
def order_status_endpoint(req: OrderRequest):
    cached = cache_get(f"order:{req.order_id}")
    if cached:
        return {"result": cached, "cached": True}
    result = get_order_status(req.order_id)
    cache_set(f"order:{req.order_id}", result, ttl=60)
    return {"result": result, "cached": False}


# ── /return_eligibility ───────────────────────────────────────────────
@app.post("/return_eligibility")
def return_eligibility_endpoint(req: ReturnRequest):
    result = return_check(
        order_id=req.order_id,
        order_date=req.order_date,
        category=req.category,
        condition=req.condition,
    )
    return {"result": result}


# ── /shipping_status ──────────────────────────────────────────────────
@app.post("/shipping_status")
def shipping_status_endpoint(req: ShippingRequest):
    cache_key = f"shipping:{req.order_id}"
    cached = cache_get(cache_key)
    if cached:
        return {"result": cached, "cached": True}
    result = track_shipping(req.order_id)
    cache_set(cache_key, result, ttl=120)
    return {"result": result, "cached": False}


# ── /rag ──────────────────────────────────────────────────────────────
@app.post("/rag")
def rag_endpoint(req: RAGRequest):
    cache_key = f"rag:{req.query[:80]}"
    cached = cache_get(cache_key)
    if cached:
        return {"result": cached, "cached": True}
    result = query_rag(req.query)
    cache_set(cache_key, result, ttl=300)
    return {"result": result, "cached": False}


# ── /troubleshoot ─────────────────────────────────────────────────────
@app.post("/troubleshoot")
def troubleshoot_endpoint(req: TroubleshootRequest):
    cache_key = f"troubleshoot:{req.issue}:{req.product_type}"
    cached = cache_get(cache_key)
    if cached:
        return {"steps": cached, "cached": True}
    steps = troubleshoot(req.issue, req.product_type)
    cache_set(cache_key, steps, ttl=300)
    return {"steps": steps, "cached": False}


# ── /cache/stats (monitoring) ─────────────────────────────────────────
@app.get("/cache/stats")
def cache_stats_endpoint():
    """Returns cache statistics for monitoring."""
    return cache_stats()


# ── /cache/entries (monitoring) ───────────────────────────────────────
@app.get("/cache/entries")
def cache_entries_endpoint():
    """Returns list of cached entries (useful for debugging)."""
    return {"entries": cache_entries()}


# ── /cache/clear (admin) ──────────────────────────────────────────────
@app.post("/cache/clear")
def cache_clear_endpoint():
    """Clear entire cache (admin endpoint)."""
    cache_clear()
    return {"status": "cache cleared"}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("backend.main:app", host="0.0.0.0", port=8000, reload=True)

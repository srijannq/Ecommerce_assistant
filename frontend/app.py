"""
E-commerce Support Assistant — Streamlit Frontend
Includes: chat interface, order tracking UI, return/refund eligibility display,
          warranty info panel, and troubleshooting suggestions.
"""

import streamlit as st
import requests
from datetime import datetime
from typing import Optional
import logging

# Configure logging
logging.basicConfig(level=logging.DEBUG)
logger = logging.getLogger(__name__)

BACKEND = "http://127.0.0.1:8000"

st.set_page_config(
    page_title="FakeStore Support",
    page_icon="🛒",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ── Custom CSS ────────────────────────────────────────────────────────
st.markdown("""
<style>
.user-msg   { background:#E3F2FD; padding:12px 16px; border-radius:12px;
              margin:6px 0 6px 8%; }
.bot-msg    { background:#F5F5F5; padding:12px 16px; border-radius:12px;
              margin:6px 8% 6px 0; }
.error-msg  { background:#FFEBEE; padding:12px 16px; border-radius:12px;
              margin:6px 0; }
.meta       { font-size:0.72rem; color:#888; margin-top:4px; }
.section-box{ background:#FAFAFA; border:1px solid #E0E0E0;
              border-radius:10px; padding:16px; margin-bottom:12px; }
</style>
""", unsafe_allow_html=True)

# ── Session state ─────────────────────────────────────────────────────
if "messages" not in st.session_state:
    st.session_state.messages = []
if "user_id" not in st.session_state:
    st.session_state.user_id = "user1"
if "pending_send" not in st.session_state:
    st.session_state.pending_send = None
if "last_product" not in st.session_state:
    st.session_state.last_product = None


# ══════════════════════════════════════════════════════════════════════
#  SIDEBAR
# ══════════════════════════════════════════════════════════════════════
with st.sidebar:
    st.title("🛒 FakeStore Support")
    st.markdown("---")

    st.subheader("👤 User Settings")
    st.session_state.user_id = st.text_input(
        "User ID", value=st.session_state.user_id, max_chars=30
    )

    st.markdown("---")

    # ── Order Tracking ────────────────────────────────────────────────
    st.subheader("📦 Order Tracking")
    with st.expander("Track an order", expanded=False):
        oid = st.text_input("Order ID (e.g. ORD-20260320-001)", key="track_oid")
        if st.button("Track", key="btn_track"):
            if oid:
                try:
                    r = requests.post(f"{BACKEND}/shipping_status", json={"order_id": oid}, timeout=8)
                    st.markdown(r.json().get("result", "Not found"))
                except Exception as e:
                    st.error(f"Backend error: {e}")
            else:
                st.warning("Enter an order ID.")

    # ── Return Eligibility ────────────────────────────────────────────
    st.subheader("↩️ Return Eligibility")
    with st.expander("Check return eligibility", expanded=False):
        ret_oid   = st.text_input("Order ID", key="ret_oid")
        ret_date  = st.text_input("Order Date (YYYY-MM-DD)", key="ret_date")
        ret_cat   = st.selectbox("Category", ["electronics", "clothing", "jewelry"], key="ret_cat")
        ret_cond  = st.selectbox("Condition", ["unopened", "opened"], key="ret_cond")
        if st.button("Check Eligibility", key="btn_ret"):
            try:
                payload = {"order_id": ret_oid, "order_date": ret_date,
                           "category": ret_cat, "condition": ret_cond}
                r = requests.post(f"{BACKEND}/return_eligibility", json=payload, timeout=8)
                data = r.json().get("result", {})
                if isinstance(data, dict):
                    st.markdown(f"**{data.get('status', '')}**")
                    st.write(data.get("reason", ""))
                    if data.get("days_remaining"):
                        st.info(f"Days remaining: {data['days_remaining']}")
                    st.write(data.get("next_steps", ""))
                else:
                    st.write(data)
            except Exception as e:
                st.error(f"Backend error: {e}")

    # ── Warranty Panel ────────────────────────────────────────────────
    st.subheader("🛡️ Warranty Info")
    with st.expander("Check warranty", expanded=False):
        war_oid = st.text_input("Order ID", key="war_oid")
        if st.button("Check Warranty", key="btn_war"):
            if war_oid:
                try:
                    msg = f"Check warranty for {war_oid}"
                    r = requests.post(
                        f"{BACKEND}/chat",
                        json={"user_id": st.session_state.user_id, "message": msg},
                        timeout=15,
                    )
                    st.markdown(r.json().get("response", ""))
                except Exception as e:
                    st.error(f"Error: {e}")
            else:
                st.warning("Enter an order ID.")

    st.markdown("---")

    # ── Troubleshooting Suggestions ───────────────────────────────────
    st.subheader("🔧 Troubleshooting")
    with st.expander("Get fix steps", expanded=False):
        ts_issue = st.text_input("Describe the issue", key="ts_issue")
        ts_prod  = st.text_input("Product type (optional)", key="ts_prod")
        if st.button("Get Steps", key="btn_ts"):
            if ts_issue:
                try:
                    r = requests.post(
                        f"{BACKEND}/troubleshoot",
                        json={"issue": ts_issue, "product_type": ts_prod},
                        timeout=8,
                    )
                    steps = r.json().get("steps", [])
                    for i, s in enumerate(steps, 1):
                        st.write(f"{i}. {s}")
                except Exception as e:
                    st.error(f"Error: {e}")
            else:
                st.warning("Describe the issue first.")

    st.markdown("---")
    st.caption("Chat stats")
    total = len(st.session_state.messages)
    user_count = sum(1 for m in st.session_state.messages if m["role"] == "user")
    c1, c2 = st.columns(2)
    c1.metric("Total", total)
    c2.metric("Yours", user_count)

    if st.button("🗑️ Clear Chat", use_container_width=True):
        st.session_state.messages = []
        st.rerun()


# ══════════════════════════════════════════════════════════════════════
#  MAIN CHAT AREA
# ══════════════════════════════════════════════════════════════════════
st.title("💬 FakeStore Customer Support")
st.caption("Ask about products, orders, policies, returns, or get troubleshooting help.")

# Display chat history
for msg in st.session_state.messages:
    if msg["role"] == "user":
        st.markdown(
            f'<div class="user-msg">👤 <b>You:</b><br>{msg["content"]}'
            f'<div class="meta">{msg["timestamp"]}</div></div>',
            unsafe_allow_html=True,
        )
    else:
        css_class = "error-msg" if msg.get("intent") == "error" else "bot-msg"
        st.markdown(
            f'<div class="{css_class}">🤖 <b>Assistant:</b><br>{msg["content"]}'
            f'<div class="meta">{msg["timestamp"]} &nbsp;|&nbsp; intent: {msg.get("intent","—")}</div></div>',
            unsafe_allow_html=True,
        )

st.markdown("---")

# ── Quick-start buttons (shown only when chat is empty) ───────────────
if not st.session_state.messages:
    st.subheader("💡 Try asking:")
    qcols = st.columns(4)
    quick = [
        "What products do you sell?",
        "What is your return policy?",
        "Track order ORD-20260318-002",
        "My monitor is not turning on",
    ]
    for col, q in zip(qcols, quick):
        if col.button(q, use_container_width=True, key=f"quick_{q[:20]}"):
            # Set both pending message and trigger send
            st.session_state.pending_send = q
            st.rerun()

# ── Input ─────────────────────────────────────────────────────────────
col_input, col_send = st.columns([6, 1])

# Determine message source: from quick-start button or user typing
message_to_send = None
if st.session_state.pending_send:
    # Use pending message from quick-start button
    message_to_send = st.session_state.pending_send
    send_triggered = True
    st.session_state.pending_send = None  # Clear pending
    logger.info(f"Processing pending message from button: {message_to_send}")
else:
    # Use typed message from input field
    with col_input:
        message_to_send = st.text_input(
            "Your message",
            placeholder="Type here… e.g. 'Where is my order ORD-20260318-002?'",
            label_visibility="collapsed",
            key=f"chat_input_{len(st.session_state.messages)}",
        )
    with col_send:
        send_triggered = st.button("Send ➤", type="primary", use_container_width=True)

# Helper function to extract product names from user message
def extract_product_from_message(msg: str) -> Optional[str]:
    """Extract product name if present in message."""
    product_keywords = ["samsung", "monitor", "gaming monitor", "keyboard", "mouse", 
                       "headphones", "laptop", "camera", "phone", "tv", "speaker", "t-shirt",
                       "clothing", "shirt", "pants", "shoes", "jacket", "dress"]
    for keyword in product_keywords:
        if keyword.lower() in msg.lower():
            return keyword
    return None

# Process message if send was triggered
if send_triggered and message_to_send and message_to_send.strip():
    ts = datetime.now().strftime("%H:%M:%S")
    
    # Track product mentioned in this message
    product = extract_product_from_message(message_to_send)
    if product:
        st.session_state.last_product = product
    
    # Check if this is a vague follow-up without product context
    vague_keywords = ["what is its", "its specifications", "its features", "its price",
                      "what are its", "tell me about it", "how much is it"]
    is_vague = any(vague in message_to_send.lower() for vague in vague_keywords)
    
    # Prepare message to send to backend (unchanged)
    backend_message = message_to_send
    
    st.session_state.messages.append({"role": "user", "content": backend_message, "timestamp": ts})

    with st.spinner("Thinking…"):
        try:
            logger.info(f"Sending to backend: {backend_message[:100]}")
            r = requests.post(
                f"{BACKEND}/chat",
                json={"user_id": st.session_state.user_id, "message": backend_message},
                timeout=60,  # Increased from 30 to 60 seconds for Gemini API
            )
            logger.info(f"Backend response: status={r.status_code}")
            if r.status_code == 200:
                data = r.json()
                st.session_state.messages.append({
                    "role": "assistant",
                    "content": data.get("response", "Sorry, I couldn't process that."),
                    "intent": data.get("intent", "rag"),
                    "timestamp": datetime.now().strftime("%H:%M:%S"),
                })
            else:
                error_msg = f"Backend returned status {r.status_code}: {r.text[:100]}"
                logger.error(error_msg)
                st.session_state.messages.append({
                    "role": "assistant",
                    "content": f"❌ Backend error {r.status_code}. Please try again.",
                    "intent": "error",
                    "timestamp": datetime.now().strftime("%H:%M:%S"),
                })
        except requests.exceptions.Timeout:
            error_msg = "Backend request timed out (60 seconds). It might be overloaded."
            logger.error(f"Timeout: {error_msg}")
            st.session_state.messages.append({
                "role": "assistant",
                "content": f"⏱️ {error_msg} Please try again.",
                "intent": "error",
                "timestamp": datetime.now().strftime("%H:%M:%S"),
            })
        except requests.exceptions.ConnectionError as e:
            error_msg = f"Cannot connect to backend: {str(e)}"
            logger.error(error_msg)
            st.session_state.messages.append({
                "role": "assistant",
                "content": "❌ Cannot reach backend. Make sure it's running:\nuvicorn backend.main:app --reload",
                "intent": "error",
                "timestamp": datetime.now().strftime("%H:%M:%S"),
            })
        except Exception as ex:
            error_msg = f"Unexpected error: {str(ex)}"
            logger.error(error_msg)
            st.session_state.messages.append({
                "role": "assistant",
                "content": f"❌ Error: {str(ex)[:100]}",
                "intent": "error",
                "timestamp": datetime.now().strftime("%H:%M:%S"),
            })

    st.rerun()

# ── Footer ────────────────────────────────────────────────────────────
st.markdown("---")
st.caption("FakeStore Support Assistant · Powered by Gemini + LangChain + FAISS · Built with FastAPI & Streamlit")

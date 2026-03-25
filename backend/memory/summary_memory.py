"""
Summary Memory
Stores the raw conversation history per user and auto-compresses
older turns into a plain-text summary so the LLM context window
does not overflow during long sessions.

Justification: Keeping every message verbatim gets expensive fast.
Summary Memory lets us retain the gist of older turns cheaply while
still sending recent turns verbatim for high-fidelity context.
"""

from datetime import datetime
from typing import Dict, List


class SummaryMemory:
    def __init__(self, max_recent: int = 10):
        """
        max_recent: number of most-recent messages to keep verbatim.
        Older messages are compressed into a short summary string.
        """
        self.max_recent = max_recent
        self.history: Dict[str, List[dict]] = {}   # { user_id: [msg, ...] }
        self.summaries: Dict[str, str] = {}         # { user_id: summary_text }

    # ── write ────────────────────────────────────────────────────────
    def add(self, user_id: str, content: str, role: str = "user"):
        if user_id not in self.history:
            self.history[user_id] = []
        self.history[user_id].append({
            "role": role,
            "content": content,
            "timestamp": datetime.now().isoformat(),
        })
        self._maybe_compress(user_id)

    def _maybe_compress(self, user_id: str):
        msgs = self.history[user_id]
        if len(msgs) > self.max_recent * 2:
            old = msgs[: -self.max_recent]
            self.history[user_id] = msgs[-self.max_recent:]
            self.summaries[user_id] = self._summarise(old)

    @staticmethod
    def _summarise(messages: List[dict]) -> str:
        topics = set()
        for m in messages:
            c = m["content"].lower()
            if any(k in c for k in ["order", "purchase"]):          topics.add("orders")
            if any(k in c for k in ["return", "refund"]):            topics.add("returns/refunds")
            if any(k in c for k in ["ship", "deliver", "track"]):    topics.add("shipping")
            if any(k in c for k in ["issue", "problem", "broken"]):  topics.add("troubleshooting")
            if any(k in c for k in ["warranty", "guarantee"]):       topics.add("warranty")
            if any(k in c for k in ["product", "price", "spec"]):    topics.add("product info")
        return f"Earlier conversation covered: {', '.join(topics) or 'general support'}. ({len(messages)} messages)"

    # ── read ─────────────────────────────────────────────────────────
    def get_recent(self, user_id: str, last_n: int = 5) -> str:
        msgs = self.history.get(user_id, [])[-last_n:]
        lines = []
        for m in msgs:
            speaker = "Customer" if m["role"] == "user" else "Assistant"
            lines.append(f"{speaker}: {m['content']}")
        return "\n".join(lines)

    def get_summary(self, user_id: str) -> str:
        return self.summaries.get(user_id, "")

    def get_full_history(self, user_id: str) -> List[dict]:
        return self.history.get(user_id, [])

    def length(self, user_id: str) -> int:
        return len(self.history.get(user_id, []))

    def clear(self, user_id: str):
        self.history.pop(user_id, None)
        self.summaries.pop(user_id, None)

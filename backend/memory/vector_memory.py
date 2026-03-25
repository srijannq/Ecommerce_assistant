"""
Vector Memory  (Optional — long-term customer preference memory)
Stores brand preferences and feedback patterns per user.
Kept intentionally lightweight; no external vector DB needed.

Justification for all three memory types combined:
  • Entity Memory  → structured facts (orders, product, troubleshooting steps).
  • Summary Memory → compressed conversation history for LLM context.
  • Vector Memory  → long-term preferences & feedback for personalisation.
Together they balance precision (entity), recency (summary), and
personalisation (vector) without overloading any single store.
"""

from typing import Dict, List


class VectorMemory:
    def __init__(self):
        self.brand_prefs: Dict[str, Dict[str, float]] = {}   # {user_id: {brand: score}}
        self.feedback: Dict[str, List[dict]] = {}             # {user_id: [{sentiment, topic, ...}]}

    # ── brand preferences ────────────────────────────────────────────
    def add_brand_preference(self, user_id: str, brand: str, score: float = 1.0):
        if user_id not in self.brand_prefs:
            self.brand_prefs[user_id] = {}
        self.brand_prefs[user_id][brand] = self.brand_prefs[user_id].get(brand, 0) + score

    def get_preferred_brands(self, user_id: str, top_n: int = 3) -> List[str]:
        prefs = self.brand_prefs.get(user_id, {})
        sorted_brands = sorted(prefs.items(), key=lambda x: x[1], reverse=True)
        return [b for b, _ in sorted_brands[:top_n]]

    # ── feedback patterns ────────────────────────────────────────────
    def add_feedback(self, user_id: str, sentiment: str, topic: str):
        if user_id not in self.feedback:
            self.feedback[user_id] = []
        self.feedback[user_id].append({"sentiment": sentiment, "topic": topic})

    def get_feedback_summary(self, user_id: str) -> dict:
        records = self.feedback.get(user_id, [])
        counts = {"positive": 0, "neutral": 0, "negative": 0}
        for r in records:
            counts[r["sentiment"]] = counts.get(r["sentiment"], 0) + 1
        return counts

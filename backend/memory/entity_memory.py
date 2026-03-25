"""
Entity Memory
Stores per-user facts: user_id, order numbers, product category,
product model, and previous troubleshooting steps attempted.

Justification: Entity Memory lets the assistant remember *what* a user
has discussed without repeating questions. It keeps structured facts
separate from the raw conversation transcript (handled by SummaryMemory).
"""

from datetime import datetime
from typing import Dict, List


class EntityMemory:
    def __init__(self):
        # { user_id: { ... } }
        self.store: Dict[str, dict] = {}

    def _init_user(self, user_id: str):
        if user_id not in self.store:
            self.store[user_id] = {
                "user_id": user_id,
                "orders": [],               # list of order_id strings seen this session
                "product_category": None,   # last mentioned category
                "product_model": None,      # last mentioned product model
                "troubleshooting_steps": [],# steps already suggested this session
                "interaction_count": 0,
                "last_updated": datetime.now().isoformat(),
            }

    def update(self, user_id: str, **kwargs):
        """Update one or more entity fields for a user."""
        self._init_user(user_id)
        user = self.store[user_id]
        user["interaction_count"] += 1
        user["last_updated"] = datetime.now().isoformat()

        if "order_id" in kwargs and kwargs["order_id"] not in user["orders"]:
            user["orders"].append(kwargs["order_id"])
        if "product_category" in kwargs:
            user["product_category"] = kwargs["product_category"]
        if "product_model" in kwargs:
            user["product_model"] = kwargs["product_model"]
        if "troubleshooting_step" in kwargs:
            step = kwargs["troubleshooting_step"]
            if step not in user["troubleshooting_steps"]:
                user["troubleshooting_steps"].append(step)

    def get(self, user_id: str) -> dict:
        self._init_user(user_id)
        return self.store[user_id]

    def get_context_snippet(self, user_id: str) -> str:
        """Return a short string to inject into the LLM prompt."""
        self._init_user(user_id)
        u = self.store[user_id]
        parts = []
        if u["orders"]:
            parts.append(f"Orders discussed: {', '.join(u['orders'])}")
        if u["product_category"]:
            parts.append(f"Product category: {u['product_category']}")
        if u["product_model"]:
            parts.append(f"Product model: {u['product_model']}")
        if u["troubleshooting_steps"]:
            parts.append(f"Troubleshooting already tried: {'; '.join(u['troubleshooting_steps'][-3:])}")
        return " | ".join(parts) if parts else ""

"""
Return Eligibility Checker
Rules per PDF spec:
  - Electronics  → 10-day return window
  - Clothing      → 30-day return window
  - Jewelry       → 30-day return window
  - Opened items  → limited eligibility note
"""

from datetime import datetime


RETURN_WINDOWS = {
    "electronics": 10,
    "clothing": 30,
    "jewelry": 30,
}


def return_check(order_id: str, order_date: str = None, category: str = "electronics", condition: str = "unopened") -> dict:
    """
    Check return eligibility.
    Inputs: order_date (YYYY-MM-DD), category, condition ('opened'/'unopened')
    """
    try:
        if order_date:
            purchase_date = datetime.strptime(order_date, "%Y-%m-%d")
        else:
            purchase_date = datetime.now()

        days_elapsed = (datetime.now() - purchase_date).days
        window = RETURN_WINDOWS.get(category.lower(), 30)

        # Opened electronics have limited eligibility
        if category.lower() == "electronics" and "opened" in condition.lower():
            window = 5
            note = "Opened electronics have a reduced 5-day return window."
        else:
            note = ""

        if days_elapsed <= window:
            return {
                "eligible": True,
                "status": "✅ Eligible for return",
                "days_remaining": window - days_elapsed,
                "reason": f"{category.capitalize()} return window is {window} days.",
                "next_steps": "Contact support to initiate the return. Pack item in original packaging.",
                "note": note,
            }
        else:
            return {
                "eligible": False,
                "status": "❌ Not eligible for return",
                "days_remaining": 0,
                "reason": f"Return window of {window} days has expired ({days_elapsed} days since purchase).",
                "next_steps": "You may still file a warranty claim if the product is defective.",
                "note": note,
            }
    except Exception as e:
        return {"eligible": False, "status": "Error", "reason": str(e)}


def get_return_policy() -> str:
    return """
**FakeStore Return Policy**

| Category    | Return Window | Condition Required         |
|-------------|---------------|----------------------------|
| Electronics | 10 days       | Unopened preferred; opened items limited to 5 days |
| Clothing    | 30 days       | Original tags attached     |
| Jewelry     | 30 days       | Unworn, original packaging |

- Refund processing: 5-7 business days after item is received.
- Free return shipping for defective items.
- Customer pays return shipping for change-of-mind returns.
"""

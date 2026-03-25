"""
Warranty Checker Tool
FakeStore Warranty Policy:
  - Electronics : 1 year  (365 days)
  - Clothing    : 6 months (180 days)
  - Jewelry     : 6 months (180 days)
"""

from datetime import datetime, timedelta

WARRANTY_PERIODS = {
    "electronics": 365,
    "clothing": 180,
    "jewelry": 180,
}

# Per-order warranty records (mirrors orders_db)
warranty_db = {
    "ORD-20260320-001": {"product": "Samsung 49-Inch Monitor",    "purchase_date": "2026-03-20", "category": "electronics"},
    "ORD-20260318-002": {"product": "SanDisk 1TB SSD",            "purchase_date": "2026-03-18", "category": "electronics"},
    "ORD-20260315-003": {"product": "Fjallraven Backpack",        "purchase_date": "2026-03-15", "category": "clothing"},
    "ORD-20260310-004": {"product": "John Hardy Necklace",        "purchase_date": "2026-03-10", "category": "jewelry"},
    "ORD-20260305-005": {"product": "WD Elements 2TB Hard Drive", "purchase_date": "2026-03-05", "category": "electronics"},
}


def warranty_check(purchase_date: str, category: str = "electronics") -> dict:
    """
    Check warranty status.
    Inputs: purchase_date (YYYY-MM-DD), category
    Returns: status dict
    """
    try:
        pdate = datetime.strptime(purchase_date, "%Y-%m-%d")
        days_elapsed = (datetime.now() - pdate).days
        period = WARRANTY_PERIODS.get(category.lower(), 365)
        expiry = pdate + timedelta(days=period)

        if days_elapsed <= period:
            return {
                "status": "✅ Under Warranty",
                "category": category,
                "purchase_date": purchase_date,
                "warranty_expiry": expiry.strftime("%Y-%m-%d"),
                "days_remaining": period - days_elapsed,
                "coverage": "Manufacturing defects covered. Contact support with proof of purchase.",
                "service_center": "support@fakestore.com | 1-800-FAKE-STORE",
            }
        else:
            return {
                "status": "❌ Warranty Expired",
                "category": category,
                "purchase_date": purchase_date,
                "warranty_expiry": expiry.strftime("%Y-%m-%d"),
                "days_expired": days_elapsed - period,
                "coverage": "Warranty has lapsed. Consider a paid repair or replacement.",
                "service_center": "support@fakestore.com | 1-800-FAKE-STORE",
            }
    except Exception as e:
        return {"status": "Error", "error": str(e)}


def get_order_warranty(order_id: str) -> str:
    """Return formatted warranty status for a specific order."""
    record = warranty_db.get(order_id.upper())
    if not record:
        return f"❌ Order {order_id} not found in warranty records."

    result = warranty_check(record["purchase_date"], record["category"])
    lines = [
        f"**Warranty Status — {order_id}**",
        f"**Product:** {record['product']}",
        f"**Category:** {record['category'].capitalize()}",
        f"**Status:** {result['status']}",
        f"**Purchase Date:** {result['purchase_date']}",
        f"**Warranty Expiry:** {result['warranty_expiry']}",
        f"**Days Remaining:** {result.get('days_remaining', 0)}",
        f"**Coverage:** {result['coverage']}",
        f"**Service Center:** {result['service_center']}",
    ]
    return "\n".join(lines)

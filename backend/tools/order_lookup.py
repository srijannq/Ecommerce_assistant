"""
Order Lookup Tool
Mock database of FakeStore orders
"""

orders_db = {
    "ORD-20260320-001": {
        "order_id": "ORD-20260320-001",
        "status": "delivered",
        "product": "Samsung 49-Inch CHG90 144Hz Curved Gaming Monitor",
        "product_category": "electronics",
        "price": "$999.99",
        "order_date": "2026-03-20",
        "delivery_date": "2026-03-25",
        "payment": "Paid",
        "quantity": 1,
    },
    "ORD-20260318-002": {
        "order_id": "ORD-20260318-002",
        "status": "shipped",
        "product": "SanDisk SSD Plus 1TB",
        "product_category": "electronics",
        "price": "$109.99",
        "order_date": "2026-03-18",
        "delivery_date": "2026-03-28",
        "payment": "Paid",
        "quantity": 1,
    },
    "ORD-20260315-003": {
        "order_id": "ORD-20260315-003",
        "status": "processing",
        "product": "Fjallraven Kanken Backpack",
        "product_category": "clothing",
        "price": "$109.95",
        "order_date": "2026-03-15",
        "delivery_date": "2026-03-24",
        "payment": "Paid",
        "quantity": 1,
    },
    "ORD-20260310-004": {
        "order_id": "ORD-20260310-004",
        "status": "out_for_delivery",
        "product": "John Hardy Legends Necklace",
        "product_category": "jewelry",
        "price": "$695.00",
        "order_date": "2026-03-10",
        "delivery_date": "2026-03-24",
        "payment": "Paid",
        "quantity": 1,
    },
    "ORD-20260305-005": {
        "order_id": "ORD-20260305-005",
        "status": "pending",
        "product": "WD Elements 2TB External Hard Drive",
        "product_category": "electronics",
        "price": "$64.99",
        "order_date": "2026-03-05",
        "delivery_date": "2026-03-20",
        "payment": "Pending",
        "quantity": 2,
    },
}


def order_lookup(order_id: str) -> dict:
    order = orders_db.get(order_id.upper())
    if not order:
        return {"error": f"Order {order_id} not found."}
    return order


def get_order_status(order_id: str) -> str:
    order = orders_db.get(order_id.upper())
    if not order:
        return f"Order {order_id} not found."

    status_labels = {
        "pending": "⏳ Pending — payment not yet confirmed",
        "processing": "⚙️ Processing — being prepared for shipment",
        "shipped": "📦 Shipped — on the way to you",
        "out_for_delivery": "🚚 Out for delivery — arriving today",
        "delivered": "✅ Delivered",
        "cancelled": "❌ Cancelled",
    }
    label = status_labels.get(order["status"], order["status"])

    return (
        f"**Order ID:** {order_id}\n"
        f"**Product:** {order['product']}\n"
        f"**Status:** {label}\n"
        f"**Order Date:** {order['order_date']}\n"
        f"**Expected Delivery:** {order['delivery_date']}\n"
        f"**Amount:** {order['price']}\n"
        f"**Payment:** {order['payment']}"
    )

"""
Shipping Tracker Tool
Mock shipment database for FakeStore orders
"""

shipment_db = {
    "ORD-20260320-001": {
        "carrier": "UPS Ground",
        "tracking_number": "1Z999AA10123456784",
        "status": "delivered",
        "current_location": "New York, NY",
        "estimated_delivery": "2026-03-25",
        "events": [
            {"date": "2026-03-20", "status": "Order Placed", "location": "Warehouse, NJ"},
            {"date": "2026-03-20", "status": "Shipped", "location": "Fulfillment Center, NJ"},
            {"date": "2026-03-22", "status": "In Transit", "location": "Regional Hub, PA"},
            {"date": "2026-03-25", "status": "Out for Delivery", "location": "Local Facility, NY"},
            {"date": "2026-03-25", "status": "Delivered", "location": "123 Main St, NY"},
        ],
    },
    "ORD-20260318-002": {
        "carrier": "UPS 2-Day",
        "tracking_number": "1Z999AB20456789012",
        "status": "in_transit",
        "current_location": "Chicago, IL",
        "estimated_delivery": "2026-03-28",
        "events": [
            {"date": "2026-03-18", "status": "Order Placed", "location": "Warehouse, NJ"},
            {"date": "2026-03-18", "status": "Shipped", "location": "Fulfillment Center, NJ"},
            {"date": "2026-03-22", "status": "In Transit", "location": "Regional Hub, Chicago"},
        ],
    },
    "ORD-20260315-003": {
        "carrier": "USPS Priority",
        "tracking_number": "9400111899223456789012",
        "status": "processing",
        "current_location": "Fulfillment Center, NJ",
        "estimated_delivery": "2026-03-24",
        "events": [
            {"date": "2026-03-15", "status": "Order Placed", "location": "Warehouse"},
            {"date": "2026-03-16", "status": "Processing", "location": "Fulfillment Center, NJ"},
        ],
    },
    "ORD-20260310-004": {
        "carrier": "UPS Next Day",
        "tracking_number": "1Z999AC33789012345",
        "status": "out_for_delivery",
        "current_location": "Los Angeles, CA",
        "estimated_delivery": "2026-03-24",
        "events": [
            {"date": "2026-03-10", "status": "Order Placed", "location": "Warehouse"},
            {"date": "2026-03-10", "status": "Shipped", "location": "Fulfillment Center"},
            {"date": "2026-03-11", "status": "In Transit", "location": "Regional Hub"},
            {"date": "2026-03-24", "status": "Out for Delivery", "location": "Local Facility, CA"},
        ],
    },
    "ORD-20260305-005": {
        "carrier": "USPS Priority Mail",
        "tracking_number": "9400111812340123456789",
        "status": "pending",
        "current_location": "Warehouse",
        "estimated_delivery": "2026-03-20",
        "events": [
            {"date": "2026-03-05", "status": "Order Placed", "location": "Warehouse"},
        ],
    },
}

STATUS_EMOJI = {
    "pending": "⏳",
    "processing": "⚙️",
    "in_transit": "📦",
    "out_for_delivery": "🚚",
    "delivered": "✅",
}


def track_shipping(order_id: str) -> str:
    """Return formatted tracking info for an order."""
    shipment = shipment_db.get(order_id.upper())
    if not shipment:
        return f"❌ No shipment found for order {order_id}."

    emoji = STATUS_EMOJI.get(shipment["status"], "📍")
    lines = [
        f"{emoji} **Shipment Tracking — {order_id}**",
        f"**Carrier:** {shipment['carrier']}",
        f"**Tracking #:** {shipment['tracking_number']}",
        f"**Status:** {shipment['status'].replace('_', ' ').upper()}",
        f"**Current Location:** {shipment['current_location']}",
        f"**Estimated Delivery:** {shipment['estimated_delivery']}",
        "",
        "**Tracking History:**",
    ]
    for event in shipment["events"]:
        lines.append(f"  • {event['date']} — {event['status']} ({event['location']})")

    return "\n".join(lines)


def track_by_number(tracking_number: str) -> str:
    """Look up shipment by tracking number."""
    for order_id, shipment in shipment_db.items():
        if shipment.get("tracking_number") == tracking_number:
            return track_shipping(order_id)
    return f"❌ Tracking number {tracking_number} not found."

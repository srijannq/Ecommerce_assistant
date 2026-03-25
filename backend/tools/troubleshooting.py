"""
Product Troubleshooting Tool
Static rule-based lookup for FakeStore product issues.
Maps (product_type, symptom) → ordered fix steps.
"""

# Each key is a tuple (product_keyword, symptom_keyword)
TROUBLESHOOT_MAP = {
    # ── External Hard Drives ──────────────────────────────────────────
    ("hard drive", "not recognized"): [
        "Try a different USB port (use a USB 3.0 port — usually blue).",
        "Check that the cable is firmly seated on both ends.",
        "Restart your computer and reconnect the drive.",
        "Test the drive on a different computer to isolate the fault.",
        "Open Device Manager (Windows) and look for unknown devices.",
        "Update or reinstall USB and storage drivers.",
        "Contact support if the drive is still not detected.",
    ],
    ("hard drive", "slow"): [
        "Ensure you are connected to a USB 3.0 port directly (not via a hub).",
        "Close other applications that use disk I/O.",
        "Run a disk-check utility (chkdsk on Windows / Disk Utility on Mac).",
        "Replace the cable with the original or a high-quality alternative.",
    ],
    ("hard drive", "clicking"): [
        "⚠️ STOP using the drive immediately — clicking often means hardware failure.",
        "Disconnect the drive to prevent further damage.",
        "Do not attempt to recover data yourself.",
        "Contact support for RMA (return merchandise authorisation).",
    ],
    # ── SSDs ─────────────────────────────────────────────────────────
    ("ssd", "not detected"): [
        "Enter BIOS on startup (usually F2, F12, or Del) and check SATA/NVMe settings.",
        "Ensure the SSD is fully seated in its slot.",
        "Try a different SATA port or cable.",
        "Update your BIOS to the latest version.",
        "Check for physical damage on the SSD connectors.",
    ],
    ("ssd", "slow"): [
        "Ensure at least 10–20% of SSD capacity is free.",
        "Enable TRIM: run 'fsutil behavior set DisableDeleteNotify 0' in an admin command prompt.",
        "Update SSD firmware from the manufacturer's website.",
        "Run a full antivirus scan to rule out malware.",
        "Monitor temperature — SSDs should stay below 70 °C.",
    ],
    # ── Monitors ─────────────────────────────────────────────────────
    ("monitor", "not turning on"): [
        "Check the power cable at both the monitor and the wall outlet.",
        "Try a different power outlet.",
        "Hold the power button for 30 seconds to perform a hard reset.",
        "Check for a power LED indicator — if blinking, look up blink codes in the manual.",
        "Test with a different monitor on the same PC to isolate the fault.",
    ],
    ("monitor", "no signal"): [
        "Check that the video cable (HDMI/DisplayPort) is firmly connected.",
        "Try a different cable.",
        "Cycle through input sources using the monitor's Source or Input button.",
        "Update your graphics drivers.",
        "Test the monitor on a different computer.",
    ],
    ("monitor", "flickering"): [
        "Set the refresh rate to 60 Hz in Display Settings.",
        "Inspect the video cable for visible damage; replace if needed.",
        "Move the monitor away from other electronics (microwave, routers).",
        "Update graphics drivers.",
        "Try a different video cable type (e.g., switch from HDMI to DisplayPort).",
    ],
    # ── Clothing ─────────────────────────────────────────────────────
    ("clothing", "wrong size"): [
        "Compare your measurements against the size chart on the product page.",
        "Note that sizing varies by brand — check the brand-specific guide.",
        "If the item arrived in an incorrect size, contact support immediately.",
        "You can return the item within 30 days for an exchange (original tags required).",
    ],
    ("clothing", "fading"): [
        "Wash in cold water only.",
        "Use a colour-safe, gentle detergent.",
        "Turn the garment inside-out before washing.",
        "Air dry or tumble dry on low; avoid direct sunlight.",
        "If fading is premature (within 6 months), file a warranty claim.",
    ],
    ("clothing", "zipper"): [
        "Do not force the zipper — apply steady, gentle pressure.",
        "Rub a graphite pencil or a bar of soap along the zipper teeth.",
        "Check for fabric caught in the teeth and carefully clear it.",
        "Apply a small amount of silicone lubricant if still stuck.",
        "If the zipper breaks within 6 months, it may be covered under warranty.",
    ],
    # ── Jewelry ──────────────────────────────────────────────────────
    ("jewelry", "tarnish"): [
        "Store jewelry in an airtight pouch or box away from moisture.",
        "Polish gently with a jewellery cloth.",
        "Avoid contact with perfumes, lotions, and water.",
        "Use a soft-bristle toothbrush with mild soap for deeper cleaning.",
        "Take to a professional jeweller for re-plating if heavily tarnished.",
    ],
    ("jewelry", "loose stone"): [
        "⚠️ Stop wearing the item immediately to avoid losing the stone.",
        "Place the item safely in a small box or bag.",
        "Take photos and video for documentation.",
        "Contact support — loose stones within 6 months may be covered under warranty.",
    ],
}

# Product keyword aliases
PRODUCT_ALIASES = {
    "wd": "hard drive", "external": "hard drive", "hard disk": "hard drive", "hard drive": "hard drive",
    "sandisk": "ssd", "silicon power": "ssd", "solid state": "ssd", "ssd": "ssd",
    "samsung": "monitor", "acer": "monitor", "screen": "monitor", "display": "monitor", "monitor": "monitor",
    "backpack": "clothing", "jacket": "clothing", "shirt": "clothing", "kanken": "clothing", "clothing": "clothing",
    "necklace": "jewelry", "ring": "jewelry", "bracelet": "jewelry", "john hardy": "jewelry", "jewelry": "jewelry",
}

SYMPTOM_ALIASES = {
    "not working": "not recognized", "not detected": "not recognized", "won't detect": "not recognized",
    "black screen": "not turning on", "won't turn on": "not turning on", "dead": "not turning on",
    "no display": "no signal", "no picture": "no signal",
    "blinking": "flickering", "flashing": "flickering",
    "fit": "wrong size", "size": "wrong size",
    "color fading": "fading", "colour": "fading",
    "stuck zipper": "zipper", "zip": "zipper",
    "discoloured": "tarnish", "tarnishing": "tarnish",
    "stone fell": "loose stone", "stone missing": "loose stone",
    "clicking sound": "clicking", "beeping": "clicking",
    "performance": "slow", "sluggish": "slow",
}


def troubleshoot(issue: str, product_type: str = None) -> list:
    """
    Return troubleshooting steps for the given issue description.
    Falls back to general advice if no specific match found.
    """
    issue_lower = issue.lower()

    # Resolve product type
    product = product_type.lower() if product_type else ""
    for alias, canonical in PRODUCT_ALIASES.items():
        if alias in issue_lower:
            product = canonical
            break

    # Resolve symptom
    symptom = ""
    for alias, canonical in SYMPTOM_ALIASES.items():
        if alias in issue_lower:
            symptom = canonical
            break
    if not symptom:
        for key_symptom in ["not recognized", "slow", "clicking", "not detected", "no signal",
                             "not turning on", "flickering", "wrong size", "fading",
                             "zipper", "tarnish", "loose stone"]:
            if key_symptom in issue_lower:
                symptom = key_symptom
                break

    # Look up steps
    steps = TROUBLESHOOT_MAP.get((product, symptom))
    if steps:
        return steps

    # Partial match — try product only
    for (p, s), steps_list in TROUBLESHOOT_MAP.items():
        if product and p == product:
            return steps_list

    # General fallback
    return [
        "Document the issue with photos or a short video.",
        "Power cycle the device (turn off, unplug, wait 30 seconds, restart).",
        "Check all cables and connections are secure.",
        "Update drivers, firmware, or software to the latest version.",
        "Try the device on a different port, outlet, or computer.",
        "If the issue persists, contact support with your order ID and documentation.",
    ]

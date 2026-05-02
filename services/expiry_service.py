from rules.expiry_rules import CATEGORY_EXPIRY_RULES, ITEM_EXPIRY_OVERRIDES

def get_expiry_advice(item_name: str, category: str):
    """
    Returns:
    {
      can_store: bool,
      message: str,
      tips: list[str]
    }
    """

    item_key = item_name.lower().strip()

    # 1️⃣ Item-level override (highest priority)
    if item_key in ITEM_EXPIRY_OVERRIDES:
        rule = ITEM_EXPIRY_OVERRIDES[item_key]
        return {
            "can_store": rule["can_store"],
            "message": "Special storage guidance available :",
            "tips": rule["tips"]
        }

    # 2️⃣ Category-level rule
    rule = CATEGORY_EXPIRY_RULES.get(category)

    if not rule:
        return {
            "can_store": False,
            "message": "No safety data available",
            "tips": ["Please discard for safety"]
        }

    return {
        "can_store": rule["can_store"],
        "message": rule["message"],
        "tips": rule["tips"]
    }

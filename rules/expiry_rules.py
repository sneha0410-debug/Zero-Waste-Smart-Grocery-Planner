CATEGORY_EXPIRY_RULES = {
    "Vegetables": {
        "can_store": False,
        "message": "Most vegetables should not be consumed after expiry.",
        "tips": [
            "Risk of mold and bacterial growth",
            "May cause food poisoning"
        ]
    },
    "Fruits": {
        "can_store": False,
        "message": "Fruits are unsafe after expiry.",
        "tips": [
            "High moisture causes rapid spoilage",
            "Discard if smell or texture changes"
        ]
    },
    "Dairy": {
        "can_store": False,
        "message": "Dairy products must not be stored after expiry.",
        "tips": [
            "High bacterial growth risk",
            "Can cause serious illness"
        ]
    },
    "Protein": {
        "can_store": False,
        "message": "Protein foods are unsafe after expiry.",
        "tips": [
            "Risk of salmonella and bacteria",
            "Discard immediately"
        ]
    },
    "Grains": {
        "can_store": True,
        "message": "Grains may be stored longer if kept dry.",
        "tips": [
            "Store in airtight container",
            "Check for insects or moisture"
        ]
    },
    "Pulses": {
        "can_store": True,
        "message": "Pulses can often be stored beyond expiry.",
        "tips": [
            "Keep in airtight container",
            "Wash and inspect before use"
        ]
    },
    "Spices": {
        "can_store": True,
        "message": "Spices rarely spoil but may lose potency.",
        "tips": [
            "Safe to use if aroma remains",
            "Store away from moisture"
        ]
    },
    "Essentials": {
        "can_store": True,
        "message": "Most essentials remain safe after expiry.",
        "tips": [
            "Ensure no moisture contamination",
            "Check smell and appearance"
        ]
    },
    "Packaged": {
        "can_store": False,
        "message": "Packaged foods are unsafe after expiry.",
        "tips": [
            "Preservatives degrade over time",
            "Risk of spoilage"
        ]
    }
}

ITEM_EXPIRY_OVERRIDES = {
    "honey": {
        "can_store": True,
        "tips": [
            "Store in a clean, airtight container",
            "Keep at room temperature",
            "Use a dry spoon only",
            "Keep moisture-free"
        ]
    },
    "salt": {
        "can_store": True,
        "tips": [
            "Salt does not expire",
            "Store in dry place"
        ]
    },
    "sugar": {
        "can_store": True,
        "message": "Sugar does not spoil if kept dry.",
        "tips": [
            "Store airtight",
            "Prevent moisture"
        ]
    },
    "egg": {
        "can_store": True,
        "message": "Eggs may be safe beyond expiry if refrigerated.",
        "tips": [
            "Store in refrigerator",
            "Perform float test before use",
            "Discard if foul smell"
        ]
    },
    "cooking oil": {
        "can_store": True,
        "message": "Oils may be used after expiry if not rancid.",
        "tips": [
            "Store away from light",
            "Discard if bad smell"
        ]
    },
    "bread": {
        "can_store": False,
        "message": "Bread spoils quickly after expiry.",
        "tips": [
            "Check for mold",
            "Refrigeration extends life slightly"
        ]
    },
    "ghee": {
        "can_store": True,
        "tips": [
            "Can last months beyond expiry",
            "Keep refrigerated and airtight"
        ]
    }
}

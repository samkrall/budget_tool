CATEGORIES = [
    "Giving",
    "Saving",
    "Housing",
    "Utilities",
    "Food",
    "Eating Out",
    "Transportation",
    "Health",
    "Insurance",
    "Personal",
    "Education",
    "Recreation",
    "Debt Payments",
    "Income",
    "Transfer",
    "Other",
]

# Keywords mapped to categories for auto-categorization
AUTO_RULES: dict[str, list[str]] = {
    "Giving": ["tithe", "church", "charity", "donation", "donate"],
    "Housing": ["mortgage", "rent", "hoa", "property tax", "home depot", "lowes", "lowe's"],
    "Utilities": [
        "electric", "gas bill", "water bill", "internet", "comcast", "xfinity",
        "verizon", "t-mobile", "att", "at&t", "spectrum", "utility",
    ],
    "Food": [
        "grocery", "groceries", "aldi", "walmart", "target", "costco", "cub",
        "trader joe", "whole foods",
    ],
    "Eating Out": [
        "restaurant", "mcdonald", "chipotle", "starbucks", "dunkin", "pizza",
        "doordash", "grubhub", "uber eats", "taco bell", "wendy", "burger king",
        "subway", "panera", "chick-fil-a", "culvers", "dine", "bistro", "grill",
        "cafe", "sushi", "noodle",
    ],
    "Transportation": [
        "gas", "shell", "bp", "exxon", "kwik trip", "holiday",
        "uber", "lyft", "parking", "car wash", "auto", "tire",
        "oil change", "jiffy lube",
    ],
    "Health": [
        "pharmacy", "cvs", "walgreens", "doctor", "medical", "dental",
        "hospital", "clinic", "optom", "vision",
    ],
    "Insurance": ["insurance", "geico", "state farm", "allstate", "progressive"],
    "Personal": [
        "amazon", "clothing", "haircut", "salon", "barber",
        "subscription", "spotify", "netflix", "hulu", "disney",
    ],
    "Education": [
        "tuition", "school", "college", "university", "coursera", "udemy",
        "textbook", "bookstore", "khan academy", "skillshare",
    ],
    "Recreation": [
        "movie", "theater", "bowling", "golf", "gym", "fitness",
        "entertainment", "concert", "ticket", "amusement",
    ],
    "Debt Payments": ["loan payment", "student loan", "credit card payment", "debt"],
    "Income": ["payroll", "direct dep", "deposit", "salary", "wage", "paycheck"],
    "Transfer": ["transfer", "zelle", "venmo", "paypal"],
}


def auto_categorize(description: str) -> str | None:
    """Return a category based on keyword matching, or None if no match."""
    desc_lower = description.lower()
    for category, keywords in AUTO_RULES.items():
        for keyword in keywords:
            if keyword in desc_lower:
                return category
    return None

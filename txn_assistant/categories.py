"""Category vocabulary and natural-language synonyms details"""
import re

CATEGORIES = ["Groceries", "Dining", "Transport", "Utilities", "Entertainment",
              "Shopping", "Health", "Rent", "Travel", "Income", "Uncategorized"]
ASSIGNABLE = [c for c in CATEGORIES if c not in ("Income", "Uncategorized")]

SYNONYMS = {
    "food": "Dining", "eating out": "Dining", "restaurant": "Dining", "restaurants": "Dining",
    "takeout": "Dining", "grocery": "Groceries", "supermarket": "Groceries",
    "cab": "Transport", "cabs": "Transport", "taxi": "Transport", "commute": "Transport",
    "fuel": "Transport", "petrol": "Transport", "bills": "Utilities", "utility": "Utilities",
    "internet": "Utilities", "movies": "Entertainment", "streaming": "Entertainment",
    "clothes": "Shopping", "clothing": "Shopping", "medical": "Health", "pharmacy": "Health",
    "medicine": "Health", "flights": "Travel", "flight": "Travel", "salary": "Income",
}


def find_category(text):
    """Thi sfunction Returns the canonical category mentioned in text (longest phrase wins) or None."""
    low = text.lower()
    vocab = {c.lower(): c for c in CATEGORIES}
    vocab.update(SYNONYMS)
    for phrase in sorted(vocab, key=len, reverse=True):
        if re.search(rf"(?<![a-z]){re.escape(phrase)}(?![a-z])", low):
            return vocab[phrase]
    return None

"""Rule-based intent + slot extraction.

parse(text, has_pending) -> Intent(name, slots). Order of checks matters and is
documented inline: explicit commands first, then corrections, lists, summaries,
queries, and finally answers to a pending clarification question.
"""
import re
from dataclasses import dataclass, field
from .categories import find_category

MONTHS = {"january": 1, "jan": 1, "february": 2, "feb": 2, "march": 3, "april": 4, "may": 5,
          "june": 6, "july": 7, "august": 8, "aug": 8, "september": 9, "sep": 9, "sept": 9,
          "october": 10, "oct": 10, "november": 11, "nov": 11, "december": 12, "dec": 12}
MONTH_RE = r"\b(" + "|".join(sorted(MONTHS, key=len, reverse=True)) + r")\b"
PENDING_WORDS = r"(uncategori[sz]ed|unresolved|pending|unclear|ambiguous|unknown)"


@dataclass
class Intent:
    name: str
    slots: dict = field(default_factory=dict)


def find_month(low):
    m = re.search(MONTH_RE, low)
    if m:
        return {"month_num": MONTHS[m.group(1)]}
    if re.search(r"\bthis month\b", low):
        return {"relative": "this"}
    if re.search(r"\blast month\b", low):
        return {"relative": "last"}
    return None


def parse(text: str, has_pending: bool = False) -> Intent:
    low = text.strip().lower()
    if not low:
        return Intent("empty")
    if re.fullmatch(r"(undo|revert|undo that|take that back)[.!]?", low):
        return Intent("undo")
    if re.fullmatch(r"(reset|start over|restart)[.!]?", low):
        return Intent("reset")
    if re.fullmatch(r"(quit|exit|bye|goodbye)[.!]?", low):
        return Intent("quit")
    if re.fullmatch(r"(hi|hello|hey)[.!]?", low):
        return Intent("greet")
    if re.search(r"\bhelp\b|what can you do", low):
        return Intent("help")
    if has_pending and re.fullmatch(r"skip( it| this| that)?[.!]?", low):
        return Intent("skip")
    m = re.fullmatch(r"(?:option\s*)?#?(\d{1,2})[.)]?", low)
    if has_pending and m:
        return Intent("answer_option", {"index": int(m.group(1))})

    cat, month = find_category(low), find_month(low)

    # bulk correction: "change all uber eats to dining"
    m = re.search(r"(?:change|move|set|mark|recategori[sz]e|put|make)\s+(?:all|every)\s+(.+?)"
                  r"\s+(?:transactions?\s+)?(?:to|as|into|under)\s+(.+)$", low)
    if m:
        target = m.group(2).strip(" .!?")
        return Intent("correct_merchant", {"merchant": re.sub(r"\s*transactions?$", "", m.group(1)).strip(),
                                           "category": find_category(target), "target_raw": target})

    # single correction by id: "txn 5 should be shopping"
    m = re.search(r"(?:txn|transaction|trans|id|#)\s*#?(\d+)", low)
    if m and re.search(r"\b(change|move|set|mark|recategori[sz]e|should be|make|is a|is|to)\b", low) \
            and not re.search(r"\b(show|list|display)\b", low):
        tm = re.search(r"(?:to|as|into|should be|is a|is)\s+([a-z ]+?)[.!?]*$", low)
        return Intent("correct_txn", {"id": int(m.group(1)), "category": cat,
                                      "target_raw": tm.group(1).strip() if tm else ""})

    if re.search(r"\b(show|list|display|see)\b", low):
        if re.search(PENDING_WORDS, low):
            return Intent("list_pending")
        ids = re.findall(r"(?:txn|transaction|#)\s*#?(\d+)", low)
        mm = re.search(r"(?:from|at|for|of|with)\s+([a-z0-9 .&'-]+)", low)
        merchant = None
        if mm and not cat:
            merchant = re.sub(MONTH_RE, "", mm.group(1))
            merchant = re.sub(r"\b(transactions?|in|during|the)\b", "", merchant).strip() or None
        return Intent("list_txns", {"category": cat, "month": month, "merchant": merchant,
                                    "ids": [int(i) for i in ids]})

    if re.search(r"\b(summary|summari[sz]e|breakdown|overview|by category|all categories|spending report)\b", low):
        return Intent("summary", {"month": month})

    if re.search(r"^(what about|how about|and|same for|also)\b", low) and (cat or month):
        return Intent("query", {"category": cat, "month": month, "followup": True})
    if re.search(r"\b(how much|total|spend|spent|spending|expenses?|cost|earn|earned|income)\b", low):
        return Intent("query", {"category": cat, "month": month, "followup": False})

    if has_pending and cat:
        return Intent("answer_category", {"category": cat})
    if re.search(r"\b(should be|should have been|wrong|actually|it'?s|that'?s|that one)\b", low) and cat:
        return Intent("correct_last", {"category": cat})
    if cat and len(low.split()) <= 3:
        return Intent("query", {"category": cat, "month": month, "followup": True})
    if has_pending:
        return Intent("invalid_answer", {"raw": text.strip()})
    return Intent("unknown")

"""Rule-based merchant categoriser.

Pipeline: below is the pipeline flow

	raw bank string -> normalise -> longest-phrase rule match ->
  * definite rule  -> category
  * ambiguous rule -> candidate list (assistant must ask the user)
  * no rule        -> unknown (assistant must ask the user)
"""
import csv, json, re
from dataclasses import dataclass, field
from typing import List, Optional


def normalize(raw: str) -> str:
    """ Function for Uppercase, strip punctuation and numeric reference tokens."""
    s = re.sub(r"[^A-Z0-9 ]", " ", raw.upper())
    tokens = [t for t in s.split() if not t.isdigit()]
    return " ".join(tokens)


@dataclass
class Txn:
    id: int
    date: str
    merchant_raw: str
    amount: float
    kind: str                      # 'debit' | 'credit'
    gold: Optional[str] = None     # only used by evaluate.py, never used by the assistant
    key: str = ""                  # merchant key shared by all txns of one merchant
    rule_category: Optional[str] = None
    candidates: List[str] = field(default_factory=list)
    category: Optional[str] = None  # current resolved category (None = pending)
    source: str = "pending"        # auto | user | pending


class RuleBook:
    def __init__(self, rules):
        self.rules = sorted(
            [(normalize(r["match"]), r.get("category"), r.get("candidates", [])) for r in rules],
            key=lambda r: len(r[0]), reverse=True)

    @classmethod
    def load(cls, path):
        with open(path, encoding="utf-8") as f:
            return cls(json.load(f)["rules"])

    def classify(self, raw: str):
        """Return (merchant_key, definite_category_or_None, candidates)."""
        norm = normalize(raw)
        padded = f" {norm} "
        for kw, cat, cands in self.rules:
            if f" {kw} " in padded:
                return kw, cat, list(cands)
        return norm, None, []


def load_transactions(csv_path, rulebook: RuleBook):
    txns = []
    with open(csv_path, newline="", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            key, cat, cands = rulebook.classify(row["merchant"])
            txns.append(Txn(int(row["id"]), row["date"], row["merchant"], float(row["amount"]),
                            row["type"], row.get("gold_category"), key, cat, cands))
    return txns

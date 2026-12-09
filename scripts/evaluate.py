"""Metrics: This file covers auto-coverage, auto-precision, final accuracy after clarification, NLU intent accuracy."""
import os, sys, json
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from collections import Counter
from txn_assistant import Assistant
from txn_assistant.nlu import parse

b = Assistant(); debits = [t for t in b.txns if t.kind == "debit"]
auto = [t for t in debits if t.category]
cov = len(auto) / len(debits); prec = sum(t.category == t.gold for t in auto) / len(auto)
turns = 0
while b.pending_keys():                       # oracle user: answers with the merchant's gold category
    k = b.pending_keys()[0]
    gold = Counter(t.gold for t in b.txns if t.key == k).most_common(1)[0][0]
    b.handle(gold.lower()); turns += 1
final = sum(t.category == t.gold for t in b.txns) / len(b.txns)

NLU = [("how much did I spend on food", "query"), ("what about October", "query"), ("summary", "summary"),
 ("show uncategorized", "list_pending"), ("txn 3 should be dining", "correct_txn"), ("move transaction 8 to utilities", "correct_txn"),
 ("change all zomato to dining", "correct_merchant"), ("that should be health", "correct_last"), ("undo", "undo"),
 ("show shopping transactions", "list_txns"), ("list transactions from swiggy", "list_txns"), ("total spending in november", "query"),
 ("help", "help"), ("hello", "greet"), ("reset", "reset"), ("and transport?", "query"), ("breakdown by category", "summary"),
 ("display txn 12", "list_txns"), ("asdf", "unknown"), ("recategorize all myntra as shopping", "correct_merchant")]
acc = sum(parse(u).name == e for u, e in NLU) / len(NLU)
res = {"debit_txns": len(debits), "auto_coverage": round(cov, 3), "auto_precision": round(prec, 3),
       "clarification_turns": turns, "final_accuracy_after_clarification": round(final, 3), "nlu_intent_accuracy": round(acc, 3),
       "nlu_failures": [(u, e, parse(u).name) for u, e in NLU if parse(u).name != e]}
print(json.dumps(res, indent=1)); json.dump(res, open("docs/metrics.json", "w"), indent=1)

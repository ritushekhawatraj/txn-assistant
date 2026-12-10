"""Replays the five use-case conversations and writes docs/transcripts.txt to check in"""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from txn_assistant import Assistant

R = ["1", "groceries", "1", "utilities", "dining", "1"]   # answers to the 6 clarification questions
CONVOS = {
 "UC1 - Automatic categorization, clarification and summary": R + ["summary october"],
 "UC2 - Ambiguous merchant clarification (numeric answer)": ["2"],
 "UC3 - Unknown merchant, invalid answer, free-text answer": ["1", "no idea mate", "it's groceries"],
 "UC4 - User correction and 'that one' reference": R + ["show shopping transactions", "txn 17 should be Dining", "actually that should be Shopping"],
 "UC5 - Context carry-over across queries": R + ["how much did I spend on dining in October?", "what about November?", "and groceries?", "how much in March?"],
 "UC6 - Bulk correction, ambiguity guard, undo": R + ["change all uber to dining", "change all uber eats to shopping", "undo"],
}
out = []
for title, turns in CONVOS.items():
    b = Assistant()
    out.append("=" * 70 + f"\n{title}\n" + "=" * 70 + "\nBOT: " + b.start())
    for t in turns:
        out.append(f"\nYOU: {t}\nBOT: {b.handle(t)}")
    out.append("")
os.makedirs("docs", exist_ok=True)
open("docs/transcripts.txt", "w").write("\n".join(out))
print("\n".join(out))

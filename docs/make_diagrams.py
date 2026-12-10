import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch

def box(ax, x, y, w, h, text, fc="#e8f0fe", ec="#3b5bdb", fs=8.5):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.02,rounding_size=0.08", fc=fc, ec=ec, lw=1.4))
    ax.text(x + w / 2, y + h / 2, text, ha="center", va="center", fontsize=fs)

def arrow(ax, a, b, text="", dashed=False):
    ax.annotate("", xy=b, xytext=a, arrowprops=dict(arrowstyle="->", lw=1.3, color="#333", ls="--" if dashed else "-"))
    if text: ax.text((a[0]+b[0])/2, (a[1]+b[1])/2 + 0.12, text, fontsize=7, ha="center", color="#444")

# Figure 1 - component architecture diagram for Transaction categorization assistant
fig, ax = plt.subplots(figsize=(10, 5.6)); ax.set_xlim(0, 10); ax.set_ylim(0, 5.6); ax.axis("off")
box(ax, 0.2, 2.4, 1.4, 0.8, "User\n(chat)", "#fff3bf", "#e67700")
box(ax, 2.0, 2.4, 1.6, 0.8, "Interface\ncli.py / api.py\n(Member 4)", "#d3f9d8", "#2b8a3e")
box(ax, 4.0, 2.4, 1.7, 0.8, "NLU  nlu.py\nintent + slots\n(Member 1)")
box(ax, 6.1, 2.4, 1.9, 0.8, "Dialogue Manager\ndialogue.py\n(Member 1)", "#ffe3e3", "#c92a2a")
box(ax, 8.3, 2.4, 1.5, 0.8, "Response\ngeneration\n(Member 1)", "#ffe3e3", "#c92a2a")
box(ax, 6.1, 4.2, 1.9, 0.9, "Dialogue state\nlearned rules, overrides,\nlast_query, last_focus, undo", "#f3d9fa", "#862e9c", 7.5)
box(ax, 6.1, 0.4, 1.9, 0.9, "Tools: totals(), resolve_month(),\ncorrections, queries", "#e8f0fe", "#3b5bdb", 7.5)
box(ax, 3.4, 0.4, 2.2, 0.9, "Categorizer\ncategorizer.py, categories.py\n(Member 2)", "#e3fafc", "#0b7285", 7.5)
box(ax, 0.3, 0.4, 2.6, 0.9, "Data: transactions.csv,\nmerchant_rules.json", "#e3fafc", "#0b7285", 7.5)
box(ax, 8.3, 4.2, 1.5, 0.9, "session.json\n(persistence)", "#f3d9fa", "#862e9c", 7.5)
arrow(ax, (1.6, 2.8), (2.0, 2.8)); arrow(ax, (3.6, 2.8), (4.0, 2.8)); arrow(ax, (5.7, 2.8), (6.1, 2.8), "Intent")
arrow(ax, (8.0, 2.8), (8.3, 2.8))
ax.plot([9.05, 9.05, 2.8], [2.4, 1.95, 1.95], color="#333", lw=1.3)
ax.annotate("", xy=(2.8, 2.4), xytext=(2.8, 1.95), arrowprops=dict(arrowstyle="->", lw=1.3, color="#333"))
ax.text(4.9, 2.02, "reply text -> interface -> user", fontsize=7, color="#444", ha="center")
arrow(ax, (7.05, 3.2), (7.05, 4.2)); arrow(ax, (7.05, 4.2), (7.05, 3.2))
arrow(ax, (8.0, 4.65), (8.3, 4.65), "save/load", True)
arrow(ax, (7.05, 2.4), (7.05, 1.3)); arrow(ax, (6.1, 0.85), (5.6, 0.85)); arrow(ax, (3.4, 0.85), (2.9, 0.85))
ax.set_title("Figure 1 - Component architecture and data flow", fontsize=11, fontweight="bold")
plt.savefig("docs/fig_architecture.png", dpi=170, bbox_inches="tight"); plt.close()

# Figure 2 - clarification / correction workflow
fig, ax = plt.subplots(figsize=(10, 4.6)); ax.set_xlim(0, 10); ax.set_ylim(0, 4.6); ax.axis("off")
box(ax, 0.1, 3.3, 1.7, 0.8, "Load CSV +\nnormalise merchants", "#e3fafc", "#0b7285")
box(ax, 2.2, 3.3, 1.7, 0.8, "Rule match\n(longest phrase)")
box(ax, 4.4, 3.8, 1.9, 0.6, "definite -> auto category", "#d3f9d8", "#2b8a3e", 7.5)
box(ax, 4.4, 2.8, 1.9, 0.75, "ambiguous or unknown\n-> pending", "#fff3bf", "#e67700", 7.5)
box(ax, 6.9, 2.9, 2.9, 0.6, "Ask: options for first pending merchant", "#fff3bf", "#e67700", 7.5)
box(ax, 6.9, 1.8, 2.9, 0.6, "valid answer? number / name / skip", "#ffe3e3", "#c92a2a", 7.5)
box(ax, 6.9, 0.7, 1.4, 0.7, "No: re-ask\n(nothing changed)", "#ffe3e3", "#c92a2a", 7.5)
box(ax, 8.5, 0.7, 1.4, 0.7, "Yes: learn rule,\nsnapshot, recompute", "#d3f9d8", "#2b8a3e", 7.5)
box(ax, 2.2, 0.7, 3.8, 0.9, "Free-form turns at any time: query (context carry-over),\nsummary, list, correct txn / that one / merchant, undo", "#e8f0fe", "#3b5bdb", 7.5)
box(ax, 2.2, 1.9, 3.8, 0.55, "Updated totals shown (before -> after)", "#f3d9fa", "#862e9c", 7.5)
arrow(ax, (1.8, 3.7), (2.2, 3.7)); arrow(ax, (3.9, 3.7), (4.4, 4.1)); arrow(ax, (3.9, 3.6), (4.4, 3.2))
arrow(ax, (6.3, 3.2), (6.9, 3.2)); arrow(ax, (8.35, 2.9), (8.35, 2.4)); arrow(ax, (7.6, 1.8), (7.6, 1.4)); arrow(ax, (9.2, 1.8), (9.2, 1.4))
arrow(ax, (8.5, 1.05), (6.0, 2.1)); arrow(ax, (4.1, 1.6), (4.1, 1.9))
ax.set_title("Figure 2 - Clarification and correction workflow", fontsize=11, fontweight="bold")
plt.savefig("docs/fig_workflow.png", dpi=170, bbox_inches="tight"); plt.close()

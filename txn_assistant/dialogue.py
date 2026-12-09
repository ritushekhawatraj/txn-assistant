"""Dialogue manager, state, tools and response generation.

State = (learned merchant rules, per-transaction overrides, last_query, last_focus).
The category of every transaction is *derived* from that state by _recompute(),
which makes undo and session persistence trivial (snapshot / save two dicts).
"""
import calendar, json, os
from collections import OrderedDict
from .categories import ASSIGNABLE, CATEGORIES, find_category
from .categorizer import RuleBook, load_transactions
from .nlu import parse

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def money(x):
    return f"Rs {x:,.2f}"


class Assistant:
    def __init__(self, data_dir=None, store_path=None):
        data_dir = data_dir or os.path.join(HERE, "data")
        self.rules = RuleBook.load(os.path.join(data_dir, "merchant_rules.json"))
        self.txns = load_transactions(os.path.join(data_dir, "transactions.csv"), self.rules)
        self.store_path = store_path
        self.learned, self.overrides = {}, {}
        self.last_query = {"category": None, "month": None}
        self.last_focus = None
        self.options = []
        self.undo_stack = []
        self.history = []
        self.done = False
        self._load()
        self._recompute()

    # ---------- persistence ----------
    def _load(self):
        if self.store_path and os.path.exists(self.store_path):
            with open(self.store_path) as f:
                d = json.load(f)
            self.learned = d.get("learned", {})
            self.overrides = {int(k): v for k, v in d.get("overrides", {}).items()}

    def _save(self):
        if self.store_path:
            with open(self.store_path, "w") as f:
                json.dump({"learned": self.learned, "overrides": self.overrides}, f, indent=1)

    def _push_undo(self):
        self.undo_stack.append((dict(self.learned), dict(self.overrides)))

    # ---------- state derivation ----------
    def _recompute(self):
        for t in self.txns:
            if t.id in self.overrides:
                t.category, t.source = self.overrides[t.id], "user"
            elif t.kind == "credit":
                t.category, t.source = "Income", "auto"
            elif t.key in self.learned:
                t.category, t.source = self.learned[t.key], "user"
            elif t.rule_category:
                t.category, t.source = t.rule_category, "auto"
            else:
                t.category, t.source = None, "pending"

    def pending_keys(self):
        seen = []
        for t in self.txns:
            if t.category is None and t.key not in seen:
                seen.append(t.key)
        return seen

    # ---------- tools (backend logic) ----------
    def totals(self, month=None):
        out = OrderedDict()
        for t in self.txns:
            if t.kind != "debit" or (month and not t.date.startswith(month)):
                continue
            c = t.category or "Pending"
            out[c] = out.get(c, 0.0) + t.amount
        return out

    def income(self, month=None):
        return sum(t.amount for t in self.txns if t.kind == "credit" and (not month or t.date.startswith(month)))

    def resolve_month(self, spec):
        """Return (YYYY-MM or None, error or None)."""
        if not spec:
            return None, None
        months = sorted({t.date[:7] for t in self.txns})
        if "relative" in spec:
            return (months[-1] if spec["relative"] == "this" else months[-2]), None
        hits = [m for m in months if int(m[5:]) == spec["month_num"]]
        if not hits:
            avail = ", ".join(self.month_label(m) for m in months)
            return None, f"I have no transactions for {calendar.month_name[spec['month_num']]}. Available months: {avail}."
        return hits[0], None

    @staticmethod
    def month_label(m):
        return f"{calendar.month_name[int(m[5:])]} {m[:4]}"

    # ---------- public API ----------
    def start(self):
        n = len(self.txns)
        auto = sum(1 for t in self.txns if t.category is not None)
        msg = (f"Hi! I loaded {n} synthetic transactions and categorized {auto} of them automatically. "
               f"{n - auto} need your input.")
        return msg + ("\n\n" + self._question() if self.pending_keys() else "\n\nEverything is categorized. Ask for a summary any time.")

    def handle(self, text):
        intent = parse(text, has_pending=bool(self.pending_keys()))
        reply = getattr(self, f"_do_{intent.name}", self._do_unknown)(intent)
        keep = {"answer_option", "answer_category", "skip", "invalid_answer", "undo", "reset", "quit"}
        if intent.name not in keep and self.pending_keys():
            reply += "\n\n(Still waiting for:) " + self._question()
        self._save()
        self.history.append((text, reply))
        return reply

    # ---------- question generation ----------
    def _question(self):
        key = self.pending_keys()[0]
        grp = [t for t in self.txns if t.key == key and t.category is None]
        total = sum(t.amount for t in grp)
        ex = grp[0]
        self.last_focus = ex.id if len(grp) == 1 else self.last_focus
        cands = ex.candidates
        self.options = cands or ASSIGNABLE
        opts = "  ".join(f"{i}) {c}" for i, c in enumerate(self.options, 1))
        head = (f"'{key}' is ambiguous" if cands else f"I don't recognise '{key}'")
        return (f"{head} - {len(grp)} transaction(s), {money(total)} (e.g. #{ex.id} on {ex.date}, {money(ex.amount)}).\n"
                f"Which category? {opts}\nReply with a number or name, or 'skip'.")

    def _after_resolution(self, prefix):
        if self.pending_keys():
            return prefix + "\n\n" + self._question()
        return prefix + "\n\nAll transactions are now categorized. Try 'summary' or 'how much did I spend on dining?'"

    def _apply_merchant(self, key, cat):
        n = sum(1 for t in self.txns if t.key == key and t.category is None)
        self._push_undo()
        self.learned[key] = cat
        self._recompute()
        return n

    # ---------- intent handlers ----------
    def _do_answer_option(self, i):
        idx = i.slots["index"]
        if not 1 <= idx <= len(self.options):
            return f"Please choose a number between 1 and {len(self.options)}, or type a category name."
        return self._answer(self.options[idx - 1])

    def _do_answer_category(self, i):
        return self._answer(i.slots["category"])

    def _answer(self, cat):
        key = self.pending_keys()[0]
        before = self.totals()
        n = self._apply_merchant(key, cat)
        return self._after_resolution(f"Got it - {n} '{key}' transaction(s) -> {cat}. I'll remember this merchant.\n"
                                      + self._delta(before))

    def _do_skip(self, i):
        key = self.pending_keys()[0]
        n = self._apply_merchant(key, "Uncategorized")
        return self._after_resolution(f"Skipped '{key}' ({n} transaction(s) marked Uncategorized). You can fix them later, e.g. 'change all {key.lower()} to dining'.")

    def _do_invalid_answer(self, i):
        return f"I couldn't match '{i.slots['raw']}' to a category.\n" + self._question()

    def _delta(self, before):
        after = self.totals()
        parts = [f"{c}: {money(before.get(c, 0))} -> {money(after.get(c, 0))}"
                 for c in sorted(set(before) | set(after)) if abs(before.get(c, 0) - after.get(c, 0)) > 1e-9]
        return "Updated totals (all months): " + "; ".join(parts) if parts else ""

    def _do_correct_txn(self, i):
        tid, cat = i.slots["id"], i.slots["category"]
        t = next((x for x in self.txns if x.id == tid), None)
        if t is None:
            return f"I can't find transaction #{tid}. Valid ids are 1-{len(self.txns)}."
        if cat is None:
            return (f"I don't know the category '{i.slots['target_raw']}'. Choose one of: " + ", ".join(ASSIGNABLE) + ".")
        return self._set_txn(t, cat)

    def _set_txn(self, t, cat):
        if t.kind == "credit" and cat != "Income":
            return f"#{t.id} is a credit (money received), so it stays in Income."
        if t.kind == "debit" and cat == "Income":
            return f"#{t.id} is a debit (money spent), so it can't be Income."
        before = self.totals()
        old = t.category or "Pending"
        self._push_undo()
        self.overrides[t.id] = cat
        self._recompute()
        self.last_focus = t.id
        return (f"Done - #{t.id} ({t.merchant_raw}, {money(t.amount)}) moved from {old} to {cat}.\n" + self._delta(before))

    def _do_correct_last(self, i):
        if self.last_focus is None:
            return "Which transaction do you mean? Tell me an id, e.g. 'txn 5 should be Shopping'."
        t = next(x for x in self.txns if x.id == self.last_focus)
        return self._set_txn(t, i.slots["category"])

    def _do_correct_merchant(self, i):
        cat, text = i.slots["category"], i.slots["merchant"].upper()
        if cat is None:
            return f"I don't know the category '{i.slots['target_raw']}'. Choose one of: " + ", ".join(ASSIGNABLE) + "."
        keys = sorted({t.key for t in self.txns if t.kind == "debit" and (text in t.key or text in t.merchant_raw.upper())})
        if not keys:
            return f"No merchant matches '{i.slots['merchant']}'."
        if len(keys) > 1:   # safety guard: never bulk-edit several different merchants at once
            return (f"'{i.slots['merchant']}' matches {len(keys)} merchants: " + ", ".join(keys) + ". Please name one of them more specifically.")
        key = keys[0]
        before = self.totals()
        self._push_undo()
        ids = [t.id for t in self.txns if t.key == key]
        for tid in ids:
            self.overrides.pop(tid, None)
        self.learned[key] = cat
        self._recompute()
        return f"Done - all {len(ids)} '{key}' transactions are now {cat}.\n" + self._delta(before)

    def _do_query(self, i):
        s = i.slots
        cat, mspec = s.get("category"), s.get("month")
        if s.get("followup"):
            cat = cat or self.last_query["category"]
            month = None
            if mspec is None:
                month = self.last_query["month"]
        month, err = self.resolve_month(mspec) if mspec else (None, None)
        if err:
            return err
        if s.get("followup") and mspec is None:
            month = self.last_query["month"]
        self.last_query = {"category": cat, "month": month}
        label = f" in {self.month_label(month)}" if month else " (all months)"
        if cat == "Income":
            return f"Income{label}: {money(self.income(month))}."
        tot = self.totals(month)
        pend = [t for t in self.txns if t.category is None and t.kind == "debit" and (not month or t.date.startswith(month))]
        note = f"\nNote: {len(pend)} unresolved transaction(s) are not included." if pend else ""
        if cat:
            n = sum(1 for t in self.txns if t.category == cat and t.kind == "debit" and (not month or t.date.startswith(month)))
            return f"You spent {money(tot.get(cat, 0.0))} on {cat}{label} across {n} transaction(s)." + note
        known = sum(v for k, v in tot.items() if k != "Pending")
        return f"Total spending{label}: {money(known)}." + note

    def _do_summary(self, i):
        month, err = self.resolve_month(i.slots.get("month"))
        if err:
            return err
        self.last_query = {"category": None, "month": month}
        tot = self.totals(month)
        grand = sum(tot.values()) or 1
        rows = [f"{c:<14}{money(v):>16}  {v / grand * 100:5.1f}%" for c, v in sorted(tot.items(), key=lambda x: -x[1])]
        title = self.month_label(month) if month else "All months"
        return (f"Spending summary - {title}\n" + "\n".join(rows) +
                f"\n{'TOTAL':<14}{money(sum(tot.values())):>16}\nIncome: {money(self.income(month))}")

    def _fmt(self, rows):
        if not rows:
            return "No matching transactions."
        lines = [f"#{t.id:<3} {t.date}  {t.merchant_raw[:26]:<26} {money(t.amount):>14}  {t.category or 'PENDING'}"
                 for t in rows[:15]]
        if len(rows) > 15:
            lines.append(f"... and {len(rows) - 15} more")
        if len(rows) == 1:
            self.last_focus = rows[0].id
        return "\n".join(lines)

    def _do_list_txns(self, i):
        s = i.slots
        month, err = self.resolve_month(s.get("month"))
        if err:
            return err
        rows = [t for t in self.txns
                if (not s["ids"] or t.id in s["ids"])
                and (not s["category"] or t.category == s["category"])
                and (not month or t.date.startswith(month))
                and (not s["merchant"] or s["merchant"].upper() in t.merchant_raw.upper())]
        return self._fmt(rows)

    def _do_list_pending(self, i):
        return self._fmt([t for t in self.txns if t.category is None]) if self.pending_keys() else "Nothing is pending."

    def _do_undo(self, i):
        if not self.undo_stack:
            return "Nothing to undo."
        before = self.totals()
        self.learned, self.overrides = self.undo_stack.pop()
        self._recompute()
        msg = "Undid the last change.\n" + self._delta(before)
        return msg + ("\n\n" + self._question() if self.pending_keys() else "")

    def _do_reset(self, i):
        self._push_undo()
        self.learned, self.overrides = {}, {}
        self._recompute()
        return "All your corrections were cleared (you can still 'undo').\n\n" + self.start()

    def _do_quit(self, i):
        self.done = True
        return "Goodbye! Your corrections are saved for next time." if self.store_path else "Goodbye!"

    def _do_greet(self, i):
        return "Hello! Ask for a 'summary', 'how much did I spend on dining?', or correct a transaction, e.g. 'txn 5 should be Shopping'."

    def _do_help(self, i):
        return ("I can: answer clarification questions about merchants I'm unsure of; correct a category "
                "('txn 5 should be Shopping', 'change all uber eats to dining', 'that should be Health'); "
                "report spending ('how much on dining in October?', then 'what about November?'); "
                "'summary [month]'; 'show uncategorized'; 'show shopping transactions'; 'undo'; 'reset'.")

    def _do_empty(self, i):
        return "Please type a message (or 'help')."

    def _do_unknown(self, i):
        return "Sorry, I didn't understand that. Type 'help' to see what I can do."

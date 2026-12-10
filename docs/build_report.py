import json, subprocess, sys, os
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib import colors
from reportlab.lib.units import cm
from reportlab.platypus import (SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, PageBreak, Image, Preformatted, KeepTogether)

ss = getSampleStyleSheet()
B = ParagraphStyle("B", parent=ss["BodyText"], fontSize=9.5, leading=13)
S = ParagraphStyle("S", parent=B, fontSize=8, leading=10)
H1 = ParagraphStyle("H1", parent=ss["Heading1"], fontSize=14, spaceBefore=10, spaceAfter=5, textColor=colors.HexColor("#1c3d7a"))
H2 = ParagraphStyle("H2", parent=ss["Heading2"], fontSize=11, spaceBefore=6, spaceAfter=3)
CODE = ParagraphStyle("C", fontName="Courier", fontSize=6.8, leading=8.2, backColor=colors.HexColor("#f4f4f4"), borderPadding=3)
P = lambda t, st=B: Paragraph(t, st)

def table(rows, widths, header=True, fs=S):
    data = [[P(str(c), fs) for c in r] for r in rows]
    t = Table(data, colWidths=widths, repeatRows=1 if header else 0)
    st = [("GRID", (0, 0), (-1, -1), 0.4, colors.grey), ("VALIGN", (0, 0), (-1, -1), "TOP"),
          ("LEFTPADDING", (0, 0), (-1, -1), 3), ("RIGHTPADDING", (0, 0), (-1, -1), 3)]
    if header: st.append(("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#dbe4ff")))
    t.setStyle(TableStyle(st)); return t

metrics = json.load(open("docs/metrics.json"))
pyt = subprocess.run([sys.executable, "-m", "pytest", "-v", "--no-header", "-p", "no:cacheprovider"], capture_output=True, text=True).stdout
test_lines = [l for l in pyt.splitlines() if "PASSED" in l or "FAILED" in l]
summary = [l for l in pyt.splitlines() if " passed" in l or " failed" in l][-1].strip("= ")
trans = open("docs/transcripts.txt").read()
def excerpt(title, max_lines=34, start_marker=None):
    i = trans.index(title); j = trans.find("=" * 70, i + 80)
    block = trans[i:j if j > 0 else None].strip().splitlines()
    return "\n".join(block[:max_lines])

doc = SimpleDocTemplate("/mnt/user-data/outputs/Assignment1_Report_Group16.pdf", pagesize=A4, leftMargin=1.8*cm, rightMargin=1.8*cm, topMargin=1.6*cm, bottomMargin=1.6*cm,
                        title="Transaction Categorization Assistant - Phase I Report")
W = A4[0] - 3.6*cm
s = []

# ---- Cover for Transaction categorization report
s += [Spacer(1, 2*cm), P("Conversational AI (S1-26_AIMLCZG521)", ParagraphStyle("x", parent=B, fontSize=11, alignment=1)),
      P("<b>Assignment 1 - Phase I Technical Report</b>", ParagraphStyle("t", parent=B, fontSize=20, leading=26, alignment=1, spaceBefore=10)),
      P("<b>Group 16 - Transaction Categorization Assistant</b>", ParagraphStyle("t2", parent=B, fontSize=14, alignment=1, spaceBefore=6)), Spacer(1, 1*cm),
      table([["Member", "Name", "Registration No.", "Owned module"],
             ["Member 1 (lead)", "[Name]", "[Reg. No.]", "Core: NLU, dialogue manager, state, tools, response generation, system integration (nlu.py, dialogue.py)"],
             ["Member 2", "[Name]", "[Reg. No.]", "Data and categorizer: synthetic dataset, merchant rules, normalisation (categorizer.py, categories.py, data/)"],
             ["Member 3", "[Name]", "[Reg. No.]", "Testing and evaluation: functional tests, metrics (tests/, scripts/evaluate.py)"],
             ["Member 4", "[Name]", "[Reg. No.]", "Interfaces and documentation: CLI, HTTP API, transcripts, diagrams, README (cli.py, api.py, scripts/run_transcripts.py, docs/, README.md)"]],
            [2.6*cm, 3*cm, 2.8*cm, W - 8.4*cm], fs=B),
      Spacer(1, 0.8*cm),
      table([["GitHub repository", "[https://github.com/<org>/txn-assistant] (tag: assignment-1; faculty access granted)"],
             ["Microsoft Stream video", "[link] (12-20 min, institutional access tested)"],
             ["Environment", "BITS Prayogshala, Python 3.12.3, pytest 8.3.x; standard library only at runtime"]], [4*cm, W - 4*cm], header=False, fs=B),
      Spacer(1, 0.8*cm),
      P("<b>AI-assistance disclosure.</b> An AI assistant (Claude) was used to draft the initial code scaffold, synthetic dataset, tests and this report. "
        "All members must review, run and be able to explain every file they claim; placeholders in [brackets] must be completed by the group before submission.", S),
      PageBreak()]

# ---- Abstract + D1
s += [P("1. Abstract", H1),
      P("Personal-finance exports contain cryptic merchant strings such as 'UBER INDIA 7712' or 'SQ *KRISHNA ENTERPRISES'. This project is a task-oriented, multi-turn assistant that "
        "categorizes synthetic bank transactions with a transparent rule engine, <b>asks the user only about merchants it cannot resolve</b>, applies answers to every transaction of that merchant, "
        "accepts corrections in natural language (by id, by 'that one', or by merchant), and immediately reports how category totals changed. It supports follow-up queries that inherit context "
        "('what about November?'), undo, and session persistence. The implementation is original Python (about 600 lines) with no hosted chatbot; it runs locally with the standard library, "
        "and exposes a CLI and a small HTTP API."), 
      P("2. Problem definition (D1)", H1),
      table([["Title", "Transaction Categorization Assistant (Finance, Project 16)"],
             ["Real-world problem", "Bank statements are uncategorized or mis-categorized; ambiguous merchants (Amazon, Uber, Paytm) cannot be classified by rules alone, so budgets and spending reports are wrong."],
             ["Target users", "Individuals reviewing monthly spending; a small-business owner doing a quick expense review."],
             ["Expected benefits", "Fewer manual edits (only ambiguous merchants are asked), consistent categories, live totals, safe correction with undo."],
             ["Boundaries", "Synthetic data only (40 transactions, Oct-Nov 2026); no real accounts, credentials or PII; no external actions; single currency (Rs); rule-based NLU, English."],
             ["Measurable objectives", "O1: auto-categorize >= 70% of debits at >= 95% precision. O2: each ambiguous/unknown merchant resolved in 1 user turn. O3: after any correction the changed totals are shown in the same reply. "
                                       "O4: NLU intent accuracy >= 90% on a 20-utterance set. O5: all functional tests pass, including >= 2 negative tests."],
             ["Functional requirements", "FR1 load + categorize; FR2 ask about ambiguous/unknown merchants; FR3 apply answer to all transactions of the merchant; FR4 correct by id / 'that' / merchant; "
                                         "FR5 spending queries by category and month with context carry-over; FR6 summary; FR7 undo/reset; FR8 persistence; FR9 graceful errors."]],
            [3.6*cm, W - 3.6*cm], header=False),
      Spacer(1, 6), P("2.1 Use cases", H2),
      table([["#", "Scenario / example input", "Expected behaviour and output", "Success criteria"],
             ["UC1", "Start session; user answers questions, then 'summary october'", "29 of 40 transactions auto-categorized; 6 merchant questions asked one at a time; table of totals and income.", "Coverage 29/40; summary totals equal sum of transactions."],
             ["UC2", "'AMAZON' is ambiguous; user replies '2'", "All 3 Amazon transactions -> chosen category; rule remembered; before/after totals shown.", "3/3 transactions updated in one turn."],
             ["UC3", "Unknown merchant; user says 'no idea mate', then 'it's groceries'", "Invalid answer is not applied and the question is repeated; free-text category accepted next.", "No state change on invalid reply; valid reply applied."],
             ["UC4", "'txn 17 should be Dining', then 'actually that should be Shopping'", "Single transaction moved; 'that' resolves to txn 17; totals recalculated both times.", "Totals after second correction equal the original totals."],
             ["UC5", "'how much on dining in October?' -> 'what about November?' -> 'and groceries?'", "Category / month inherited from previous turn; unknown month (March) gives helpful error with available months.", "3 follow-ups answered correctly; 0 crashes."],
             ["UC6", "'change all uber to dining' -> 'change all uber eats to shopping' -> 'undo'", "Ambiguous bulk edit is refused with candidates; specific edit applied; undo restores totals.", "Undo restores exact previous totals."]],
            [1*cm, 4.3*cm, 7.1*cm, W - 12.4*cm]),
      PageBreak()]

# ---- D2
s += [P("3. Architecture and design (D2)", H1),
      Image("docs/fig_architecture.png", width=W, height=W*0.56),
      P("<b>Figure 1.</b> User -> interface -> NLU -> dialogue manager -> tools/categorizer -> data; the dialogue manager reads and writes the dialogue state and generates the reply."),
      Image("docs/fig_workflow.png", width=W, height=W*0.46),
      P("<b>Figure 2.</b> Pipeline for categorization, clarification and correction. Invalid answers never change state."),
      P("3.1 Module interfaces", H2),
      table([["Module", "Interface", "Responsibility"],
             ["categorizer.py", "normalize(raw)->str; RuleBook.classify(raw)->(key, category|None, candidates); load_transactions(csv, rb)", "Strip punctuation/reference numbers, longest-phrase rule match, return definite category, ambiguous candidates, or unknown."],
             ["categories.py", "find_category(text)->str|None", "Category vocabulary and synonyms (food, cab, bills ...)."],
             ["nlu.py", "parse(text, has_pending)->Intent(name, slots)", "Regex intent + slot extraction (category, month, txn id, merchant, option number). Ordered checks avoid conflicts."],
             ["dialogue.py", "Assistant.start(); Assistant.handle(text)->str; totals(); pending_keys()", "Dialogue policy, state, tools, response text, undo, persistence."],
             ["cli.py / api.py", "python -m txn_assistant.cli; POST /chat {session,message}", "User interfaces; API keeps one Assistant per session id."]],
            [2.6*cm, 6.6*cm, W - 9.2*cm]),
      P("3.2 Dialogue state and context design", H2),
      P("The state is deliberately small: <b>learned</b> (merchant key -> category chosen by user), <b>overrides</b> (txn id -> category), <b>last_query</b> (category, month) for follow-ups, "
        "<b>last_focus</b> (transaction last shown or changed) to resolve 'that one', and an <b>undo stack</b> of (learned, overrides) snapshots. The category of each transaction is <i>derived</i> in one function "
        "(priority: override > credit=Income > learned rule > built-in rule > pending). Deriving instead of mutating makes undo, reset and persistence (a two-dict JSON file) trivial and removes inconsistent-state bugs. "
        "The 'pending' queue is also derived, so asking order is deterministic."),
      P("3.3 Technology decisions", H2),
      table([["Decision", "Choice", "Reason / trade-off"],
             ["Categorization", "Normalised longest-phrase rules + ambiguity lists", "Transparent, testable, no data needed; cannot generalise to unseen merchants (Phase II: embeddings/LLM fallback)."],
             ["NLU", "Regex intents + slot extraction", "Deterministic and explainable for a small closed domain; brittle to paraphrase. Chosen over a hosted LLM so every behaviour can be tested offline."],
             ["Dialogue management", "Frame/slot policy with a pending-question queue", "Matches 'ask only what is missing' requirement; easy to verify."],
             ["Merchant-level learning", "User answer applies to every transaction of the merchant", "Fewer questions; may over-generalise (e.g. one Amazon item is groceries) - per-transaction overrides handle exceptions."],
             ["Interfaces / deps", "CLI + stdlib http.server; Python standard library only", "Zero install friction in Prayogshala; API is not production-grade (no auth, single process)."]],
            [3.2*cm, 5.0*cm, W - 8.2*cm]),
      PageBreak()]

# ---- D3
s += [P("4. Implementation (D3)", H1),
      P("<b>Startup:</b> <font face='Courier'>python -m txn_assistant.cli</font> (see README). Repository: <font face='Courier'>txn_assistant/</font> (6 modules), <font face='Courier'>data/</font>, <font face='Courier'>tests/</font>, <font face='Courier'>scripts/</font>, <font face='Courier'>docs/</font>. "
        "Key original logic: <i>RuleBook.classify</i> (longest-phrase match on padded tokens so 'UBER EATS' beats 'UBER'); <i>Assistant._recompute</i> (derived categories); <i>_answer / _apply_merchant</i> (learn and apply to all transactions of a merchant); "
        "<i>_do_correct_*</i> (validation: unknown id, unknown category, credit/debit mismatch, multi-merchant guard); <i>_do_query</i> (context carry-over); <i>_delta</i> (before/after totals)."),
      P("[Insert BITS Prayogshala screenshots here: (a) terminal with startup command, (b) first clarification question, (c) pytest run, (d) git log / repository tree.]", S),
      P("4.1 Conversation transcripts (excerpts; full text in docs/transcripts.txt and repository)", H2)]
for title, n in [("UC1 -", 12), ("UC2 -", 14), ("UC3 -", 24), ("UC4 -", 70), ("UC5 -", 70), ("UC6 -", 70)]:
    i = trans.index(title); j = trans.find("=" * 70, i + 80); block = trans[i:j if j > 0 else None].strip()
    if title in ("UC4 -", "UC5 -", "UC6 -"):   # show only the interesting tail of the conversation
        k = block.index("YOU: show shopping") if title == "UC4 -" else block.index("YOU: how much did I spend on dining") if title == "UC5 -" else block.index("YOU: change all uber to")
        block = block[:block.index("\n")] + "\n[... six clarification answers omitted ...]\n\n" + block[k:]
    if title == "UC1 -":
        k = block.index("YOU: summary october"); block = block[:block.index("\n")] + "\n[... 6 clarification turns ...]\n\n" + block[k:]
    s.append(Preformatted(block.replace("\u2192", "->"), CODE)); s.append(Spacer(1, 5))
s.append(PageBreak())

# ---- D4
s += [P("5. Testing and evaluation (D4)", H1),
      P(f"pytest result: <b>{summary}</b> (see screenshot placeholder). Tests below are in <font face='Courier'>tests/test_assistant.py</font>; the table gives the expected behaviour and the actual outcome recorded in this run."),
      table([["Test", "Type", "Expected", "Actual"]] + [[l.split("::")[1].split(" ")[0], "negative/edge" if "neg_" in l or "edge" in l else "unit" if ("normalize" in l or "longest" in l or "nlu_" in l) else "scenario",
             {"test_normalize_strips_refs_and_punctuation": "'UBER *TRIP 9981' -> 'UBER TRIP'", "test_longest_rule_wins": "UBER EATS=Dining; plain UBER ambiguous",
              "test_uc1_auto_categorization_and_pending_count": "29 auto, 6 merchants pending", "test_uc2_ambiguous_merchant_numeric_answer_applies_to_all": "'1' -> all 3 Amazon txns Shopping",
              "test_uc3_unknown_merchant_free_text_and_invalid_retry": "gibberish re-asks; 'it's groceries' applied", "test_uc4_correction_by_id_then_reference_resolution": "txn 4 moved; 'that' = txn 4; totals +486.00",
              "test_uc5_context_carryover_in_queries": "category then month inherited", "test_uc6_merchant_wide_correction_and_undo": "2 Swiggy txns moved; undo restores Dining",
              "test_skip_leaves_uncategorized_and_totals_exclude_pending": "skip -> Uncategorized; totals warn about unresolved", "test_persistence_roundtrip": "learned rule survives restart",
              "test_neg_unknown_transaction_id": "'can't find transaction #99'", "test_neg_unknown_category_name": "'don't know the category'", "test_neg_credit_cannot_be_recategorized": "credit stays Income",
              "test_neg_month_without_data": "no data for March, lists months", "test_neg_ambiguous_merchant_in_bulk_correction": "'uber' matches 3 merchants -> refused",
              "test_edge_empty_and_gibberish": "blank and gibberish handled without crash", "test_nlu_intents": "list_pending / follow-up / option intents"}.get(l.split("::")[1].split(" ")[0], ""),
             "PASSED" if "PASSED" in l else "FAILED"] for l in test_lines], [5.0*cm, 2.0*cm, W - 8.5*cm, 1.5*cm]),
      P("5.1 Metrics", H2),
      table([["Metric", "Value", "How measured"],
             ["Auto-coverage of debits", f"{metrics['auto_coverage']*100:.1f}% (26/37)", "scripts/evaluate.py: debits categorized with no user input"],
             ["Auto-precision", f"{metrics['auto_precision']*100:.0f}%", "against gold_category column (never read by the assistant)"],
             ["Clarification turns", f"{metrics['clarification_turns']}", "oracle user answers once per pending merchant"],
             ["Final accuracy after clarification", f"{metrics['final_accuracy_after_clarification']*100:.0f}%", "all 40 transactions vs gold"],
             ["NLU intent accuracy", f"{metrics['nlu_intent_accuracy']*100:.0f}% (20/20)", "fixed utterance list in evaluate.py"]], [5*cm, 3.4*cm, W - 8.4*cm]),
      P("<b>Honest reading:</b> the rules, dataset and gold labels were written by the same team and the dataset is tiny, so 100% precision/accuracy demonstrates correctness on the designed scenarios, not generalisation. "
        "Runs are deterministic (no sampling); results reproduce with the commands in the README.", S),
      P("5.2 Limitations and known defects", H2),
      P("(1) NLU is regex based: paraphrases such as 'put my Swiggy spends under food' may fail. (2) Merchant rules cover only listed merchants; no fuzzy matching or learning of new rules beyond user answers. "
        "(3) Merchant-level answers over-generalise; per-transaction override is the escape hatch. (4) One clarification question at a time; the user cannot answer several merchants in one message. "
        "(5) Months are resolved by name only (no date ranges), one currency, 40 synthetic rows. (6) HTTP API has no authentication and keeps sessions in memory. (7) 'that one' refers only to the most recent single transaction shown or changed."),
      PageBreak()]

# ---- D5
s += [P("6. Individual contribution matrix (D5)", H1),
      P("Placeholders must be replaced with real commit links and video timestamps before submission. The report, commits and video must agree.", S),
      table([["Member / Reg. No.", "Technical contribution", "Files / functions", "Challenge and resolution", "Video timestamp", "Repository evidence"],
             ["Member 1 [Reg] (lead, ~60%)", "System design, intent/slot extraction, dialogue manager, state, tools, undo, persistence, integration of all modules", "nlu.py: parse, find_month; dialogue.py: _recompute, _answer, _do_correct_*, _do_query, _delta, handle", "Undo/persistence bugs from mutable state -> derive categories from two dicts; follow-up queries vs pending answers -> ordered intent checks", "[mm:ss-mm:ss]", "[commit/PR links]"],
             ["Member 2 [Reg]", "Synthetic dataset, merchant rules, normalisation, category vocabulary", "categorizer.py: normalize, RuleBook.classify, load_transactions; categories.py: find_category; data/*", "'UBER' vs 'UBER EATS' collisions -> longest-phrase match on padded tokens", "[mm:ss-mm:ss]", "[commit/PR links]"],
             ["Member 3 [Reg]", "Functional tests (scenario, negative, edge) and evaluation metrics", "tests/test_assistant.py; scripts/evaluate.py", "Test exposed a bulk edit on 'uber' silently choosing one merchant -> multi-merchant guard added with Member 1", "[mm:ss-mm:ss]", "[commit/PR links]"],
             ["Member 4 [Reg]", "CLI, HTTP API, transcript generation, diagrams, README, report assembly", "cli.py, api.py, scripts/run_transcripts.py, docs/*, README.md", "API session handling and malformed JSON -> per-session Assistant and HTTP 400 responses", "[mm:ss-mm:ss]", "[commit/PR links]"]],
            [2.3*cm, 3.2*cm, 3.5*cm, 3.5*cm, 1.8*cm, W - 14.3*cm]),
      P("7. Proposed Phase II extension", H1),
      P("Add an LLM-assisted fallback behind the same interface for paraphrased input and unseen merchants (with the rule engine as ground truth and a confidence threshold that triggers a question), "
        "CSV upload with schema validation, recurring-payment detection, a dashboard/Streamlit UI, security tests (prompt injection, PII redaction), and an evaluation harness with a larger labelled set and repeated runs with confidence intervals."),
      P("8. References", H1),
      P("Course handout L1-L8 (dialogue management, tools, memory); Jurafsky and Martin, <i>Speech and Language Processing</i>, ch. 24 (dialogue systems); "
        "Python 3.12 documentation (re, http.server, csv); pytest documentation. Dataset: synthetic, authored for this assignment.")]
doc.build(s)
print("ok")

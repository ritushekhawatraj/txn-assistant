"""To cover Functional tests. Run: pytest -v"""
import pytest
from txn_assistant import Assistant
from txn_assistant.categorizer import normalize, RuleBook
from txn_assistant.nlu import parse
import os

DATA = os.path.join(os.path.dirname(__file__), "..", "data")


@pytest.fixture
def bot():
    b = Assistant(); b.start(); return b


def resolve_all(b):
    # AMAZON=Shopping, UBER=Transport, PAYTM=Utilities, APPLE=Entertainment, KRISHNA=Groceries, UPI=Dining
    answers = {"AMAZON": "shopping", "UBER": "transport", "PAYTM": "utilities", "APPLE COM": "entertainment",
               "SQ KRISHNA ENTERPRISES": "groceries", "UPI RAHUL SHARMA": "dining"}
    while b.pending_keys():
        b.handle(answers[b.pending_keys()[0]])


# ---- unit tests: categorizer ----
def test_normalize_strips_refs_and_punctuation():
    assert normalize("UBER *TRIP 9981") == "UBER TRIP"
    assert normalize("APPLE.COM/BILL") == "APPLE COM BILL"


def test_longest_rule_wins():
    rb = RuleBook.load(os.path.join(DATA, "merchant_rules.json"))
    assert rb.classify("UBER EATS 55")[1] == "Dining"
    assert rb.classify("UBER INDIA 77")[1] is None and rb.classify("UBER INDIA 77")[2]


# ---- scenario tests (use cases) ----
def test_uc1_auto_categorization_and_pending_count(bot):
    assert sum(t.category is not None for t in bot.txns) == 29
    assert len(bot.pending_keys()) == 6


def test_uc2_ambiguous_merchant_numeric_answer_applies_to_all(bot):
    assert bot.pending_keys()[0] == "AMAZON"
    r = bot.handle("1")
    assert "3 'AMAZON'" in r and "Shopping" in r
    assert all(t.category == "Shopping" for t in bot.txns if t.key == "AMAZON")


def test_uc3_unknown_merchant_free_text_and_invalid_retry(bot):
    bot.handle("1")                                    # resolve AMAZON
    assert bot.pending_keys()[0] == "SQ KRISHNA ENTERPRISES"
    r = bot.handle("banana split")                     # invalid answer -> re-asked, not applied
    assert "couldn't match" in r and bot.pending_keys()[0] == "SQ KRISHNA ENTERPRISES"
    r = bot.handle("it's groceries")
    assert all(t.category == "Groceries" for t in bot.txns if t.key == "SQ KRISHNA ENTERPRISES")


def test_uc4_correction_by_id_then_reference_resolution(bot):
    resolve_all(bot)
    before = bot.totals()["Shopping"]
    r = bot.handle("txn 4 should be shopping")         # Swiggy order -> Shopping
    assert "moved from Dining to Shopping" in r
    assert bot.totals()["Shopping"] == pytest.approx(before + 486.00)
    r = bot.handle("actually that should be Groceries")  # 'that' = txn 4
    assert "#4" in r and next(t for t in bot.txns if t.id == 4).category == "Groceries"


def test_uc5_context_carryover_in_queries(bot):
    resolve_all(bot)
    r1 = bot.handle("how much did I spend on dining in October?")
    r2 = bot.handle("what about November?")            # category carried from previous turn
    r3 = bot.handle("and groceries?")                  # month carried from previous turn
    assert "Dining in October 2026" in r1
    assert "Dining in November 2026" in r2
    assert "Groceries in November 2026" in r3


def test_uc6_merchant_wide_correction_and_undo(bot):
    resolve_all(bot)
    r = bot.handle("change all swiggy to groceries")
    assert "all 2 'SWIGGY'" in r
    bot.handle("undo")
    assert all(t.category == "Dining" for t in bot.txns if t.key == "SWIGGY")


def test_skip_leaves_uncategorized_and_totals_exclude_pending(bot):
    bot.handle("skip")
    assert all(t.category == "Uncategorized" for t in bot.txns if t.key == "AMAZON")
    assert "unresolved" in bot.handle("how much did I spend in total?")


def test_persistence_roundtrip(tmp_path):
    p = str(tmp_path / "s.json")
    a = Assistant(store_path=p); a.start(); a.handle("1")
    b = Assistant(store_path=p)
    assert all(t.category == "Shopping" for t in b.txns if t.key == "AMAZON")


# ---- negative / edge tests ----
def test_neg_unknown_transaction_id(bot):
    assert "can't find transaction #99" in bot.handle("move txn 99 to dining")


def test_neg_unknown_category_name(bot):
    assert "don't know the category" in bot.handle("change txn 5 to gadgets")


def test_neg_credit_cannot_be_recategorized(bot):
    assert "credit" in bot.handle("txn 1 should be dining") and next(t for t in bot.txns if t.id == 1).category == "Income"


def test_neg_month_without_data(bot):
    resolve_all(bot)
    assert "no transactions for March" in bot.handle("how much did I spend in March?")


def test_neg_ambiguous_merchant_in_bulk_correction(bot):
    resolve_all(bot)
    r = bot.handle("change all uber to dining")
    assert "matches 3 merchants" in r


def test_edge_empty_and_gibberish(bot):
    assert "type a message" in bot.handle("   ")
    b2 = Assistant(); b2.start(); resolve_all(b2)
    assert "didn't understand" in b2.handle("asdf qwerty")
    assert "couldn't match" in Assistant().handle("asdf qwerty")   # while a question is pending it re-asks


def test_nlu_intents():
    assert parse("show uncategorized").name == "list_pending"
    assert parse("what about November?").slots["followup"] is True
    assert parse("2", has_pending=True).name == "answer_option"

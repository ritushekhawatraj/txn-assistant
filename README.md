# Transaction Categorization Assistant (Conversational AI, Assignment 1 - Group 16)

A multi-turn assistant that categorizes **synthetic** bank transactions, asks about ambiguous/unknown
merchants, accepts user corrections and keeps spending totals up to date.

## Setup (BITS Prayogshala / any machine, Python 3.10+)
```bash
git clone <repo-url> && cd txn-assistant
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
```

## Run
```bash
python -m txn_assistant.cli                      # interactive chat
python -m txn_assistant.cli --store session.json # persist corrections between runs
python -m txn_assistant.api                      # HTTP API: POST http://127.0.0.1:8000/chat
python scripts/run_transcripts.py                # replay the six scripted conversations -> docs/transcripts.txt
python scripts/evaluate.py                       # metrics -> docs/metrics.json
python -m pytest -v                              # 17 functional tests
```
API example: `curl -X POST localhost:8000/chat -d '{"session":"a","message":"summary"}'`

## Example conversation for transaction categorization assistant
```
BOT: 'AMAZON' is ambiguous - 3 transaction(s)... 1) Shopping 2) Groceries 3) Entertainment
YOU: 1
YOU: how much did I spend on dining in October?   ->  what about November?  ->  and groceries?
YOU: txn 17 should be Dining  ->  actually that should be Shopping   |  undo
```

## Layout
| Path | Purpose |
|---|---|
| `txn_assistant/categorizer.py`, `categories.py` | normalisation, rule book, categories/synonyms |
| `txn_assistant/nlu.py` | intent + slot extraction |
| `txn_assistant/dialogue.py` | dialogue manager, state, tools, response generation |
| `txn_assistant/cli.py`, `api.py` | interfaces |
| `data/` | synthetic transactions (with gold labels used only by evaluation) and merchant rules |
| `tests/`, `scripts/`, `docs/` | tests, transcript/evaluation scripts, report assets |

Tag for submission: `git tag assignment-1`. All data is synthetic; no credentials or PII.

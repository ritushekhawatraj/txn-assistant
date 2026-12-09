"""Command-line interface. Run: python -m txn_assistant.cli these comments are for checkin to local branch"""
import argparse, sys
from .dialogue import Assistant


def main(argv=None):
    ap = argparse.ArgumentParser(description="Transaction Categorization Assistant")
    ap.add_argument("--store", help="JSON file to persist corrections between sessions")
    ap.add_argument("--script", help="text file of user turns to replay (one per line)")
    a = ap.parse_args(argv)
    bot = Assistant(store_path=a.store)
    print("BOT:", bot.start())
    lines = open(a.script).read().splitlines() if a.script else None
    while not bot.done:
        try:
            msg = lines.pop(0) if lines is not None and lines else (input("\nYOU: ") if lines is None else None)
        except EOFError:
            break
        if msg is None:
            break
        if lines is not None:
            print("\nYOU:", msg)
        print("BOT:", bot.handle(msg))


if __name__ == "__main__":
    main()

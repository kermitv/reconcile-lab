#!/usr/bin/env python3
"""Timed owner trial. Answer keys are not read until the last note is saved."""
import json
import sys
import time
from decimal import Decimal, InvalidOperation
from pathlib import Path

from score_owner import load_keys, score_session

TRIAL = Path(__file__).resolve().parent
RESULTS = TRIAL / "results"
FIELDS = ("amount_cents", "purpose", "payment_status", "payment_method")
STATUSES = ("paid", "unpaid", "unknown")
METHODS = ("cash", "card", "other", "unknown")


def money(cents):
    if cents is None:
        return "unknown"
    return f"${cents / 100:.2f}"


def show_value(field, value):
    if field == "amount_cents":
        return "" if value is None else f"{value / 100:.2f}"
    return "unknown" if value is None else str(value)


def parse_amount(text):
    body = text.strip().replace("$", "").replace(",", "")
    if body.count(".") > 1 or (body.count(".") == 1 and len(body.split(".")[1]) > 2):
        raise ValueError("use dollars, such as 15 or 13.50")
    try:
        amount = Decimal(body)
    except InvalidOperation:
        raise ValueError("use dollars, such as 15 or 13.50") from None
    if amount < 0 or amount * 100 != int(amount * 100):
        raise ValueError("use dollars, such as 15 or 13.50")
    return int(amount * 100)


def parse_choice(text, choices):
    value = text.strip().lower()
    if value not in choices:
        raise ValueError("choices: " + ", ".join(choices))
    return None if value == "unknown" else value


def render(entry, fields, index, total):
    print("\033[2J\033[H", end="")
    if entry["phase"] == "practice":
        label = f"Practice {index} of {total}  ·  {entry['mode']}  ·  not timed"
    else:
        label = f"Note {index} of {total}  ·  {entry['mode']}  ·  timed"
    print(label)
    print()
    print(entry["text"])
    print()
    if entry["mode"] == "correction":
        proposal = entry["initial"]
        rule = entry["rule"]
        print("Proposal")
        print(f"  amount {money(proposal['amount_cents'])}")
        print(f"  purpose {show_value('purpose', proposal['purpose']) or 'unknown'}")
        print(f"  status {show_value('payment_status', proposal['payment_status'])}")
        print(f"  method {show_value('payment_method', proposal['payment_method'])}")
        print()
        print(f"Rule {rule['state']}. Accepted spending {money(rule['accepted_paid_cents'])}. "
              f"Accepted method {show_value('payment_method', rule['accepted_method'])}.")
        if rule["review_reasons"]:
            print("Flag: " + "; ".join(rule["review_reasons"]))
        print()
    print("Fields")
    print(f"  amount [{show_value('amount_cents', fields['amount_cents'])}]")
    print(f"  purpose [{show_value('purpose', fields['purpose'])}]")
    print(f"  status [{show_value('payment_status', fields['payment_status'])}]")
    print(f"  method [{show_value('payment_method', fields['payment_method'])}]")
    print()
    print("k keep    e edit    c clear    s save    d defer")


def edit(fields):
    choice = input("Field (amount, purpose, status, method): ").strip().lower()
    names = {"amount": "amount_cents", "purpose": "purpose", "status": "payment_status",
             "method": "payment_method"}
    if choice not in names:
        print("Choose amount, purpose, status, or method.")
        input("Press Enter to continue.")
        return
    raw = input("Value (blank leaves it unknown): ")
    key = names[choice]
    if raw.strip() == "":
        fields[key] = None
        return
    if key == "amount_cents":
        fields[key] = parse_amount(raw)
    elif key == "purpose":
        fields[key] = raw.strip()
    elif key == "payment_status":
        fields[key] = parse_choice(raw, STATUSES)
    else:
        fields[key] = parse_choice(raw, METHODS)


def run_note(entry, index, total):
    fields = dict(entry["initial"])
    started = None
    while True:
        render(entry, fields, index, total)
        if started is None and entry["phase"] == "timed":
            started = time.perf_counter()
        try:
            command = input("> ").strip().lower()
            if command == "k":
                fields = dict(entry["initial"])
                action = "save"
                break
            if command == "e":
                edit(fields)
            elif command == "c":
                fields = {key: None for key in FIELDS}
            elif command == "s":
                action = "save"
                break
            elif command == "d":
                action = "defer"
                fields = None
                break
            elif command:
                print("Use k, e, c, s, or d.")
                input("Press Enter to continue.")
        except ValueError as error:
            print(error)
            input("Press Enter to continue.")
        except KeyboardInterrupt:
            raise
    seconds = None if started is None else round(time.perf_counter() - started, 3)
    return {"phase": entry["phase"], "mode": entry["mode"], "id": entry["id"],
            "action": action, "seconds": seconds, "fields": fields}


def pause(message):
    print("\033[2J\033[H", end="")
    print(message)
    input()


def main():
    schedule = json.loads((TRIAL / "schedule.json").read_text())
    RESULTS.mkdir(exist_ok=True)
    records = []
    pause("Two untimed practice notes come first, then the timed notes.\n"
          "The timer starts when a timed note appears and stops when you save or defer.\n"
          "Reading, checking, editing, and saving count. Waiting on the ready screen does not.\n"
          "\nPress Enter to start practice.")
    counts = {"practice": sum(row["phase"] == "practice" for row in schedule),
              "timed": sum(row["phase"] == "timed" for row in schedule)}
    seen = {"practice": 0, "timed": 0}
    try:
        for entry in schedule:
            seen[entry["phase"]] += 1
            if seen[entry["phase"]] > 1 or entry["phase"] == "timed":
                message = "Ready for the next note.\n\nPress Enter when you are ready."
                if entry["phase"] == "timed" and seen["timed"] == 1:
                    message = "Practice is finished. The next note is timed.\n\nPress Enter when you are ready."
                pause(message)
            records.append(run_note(entry, seen[entry["phase"]], counts[entry["phase"]]))
    except KeyboardInterrupt:
        partial = {"complete": False, "records": records, "human_timing": "partial"}
        (RESULTS / "partial-session.json").write_text(json.dumps(partial, indent=2) + "\n")
        print("\nStopped. Partial input is in evals/rl-001/trial/results/partial-session.json.")
        return 1
    prepared = json.loads((TRIAL / "prepared.json").read_text())
    report = score_session(records, load_keys(), prepared["pairs"])
    session = {"complete": True, "human_timing": "observed", "records": records, "score": report,
               "dropped": prepared["dropped"]}
    (RESULTS / "owner-session.json").write_text(json.dumps(session, indent=2) + "\n")
    print("\033[2J\033[H", end="")
    print(json.dumps({"limitations": prepared["limitations"], "dropped": prepared["dropped"],
                      "score": report}, indent=2))
    print("\nSaved evals/rl-001/trial/results/owner-session.json")
    return 0


if __name__ == "__main__":
    sys.exit(main())

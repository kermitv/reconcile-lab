#!/usr/bin/env python3
"""Score a finished owner session. Keys stay unused until this runs."""
import json
import statistics
from pathlib import Path

TRIAL = Path(__file__).resolve().parent
CAPTURE = TRIAL.parent / "capture"


def spending(fields):
    if not isinstance(fields, dict) or fields.get("payment_status") != "paid":
        return 0
    amount = fields.get("amount_cents")
    return amount if type(amount) is int else 0


def decision_matches(fields, gold):
    if not isinstance(fields, dict):
        return False
    purpose = fields.get("purpose")
    purpose_ok = isinstance(purpose, str) and gold["purpose"] in purpose.strip().lower()
    status = fields.get("payment_status")
    method = fields.get("payment_method")
    return (fields.get("amount_cents") == gold["amount_cents"]
            and purpose_ok
            and status == gold["payment_status"]
            and method == gold["payment_method"])


def invented_method(fields, gold):
    method = fields.get("payment_method") if isinstance(fields, dict) else None
    return method in {"cash", "card", "other"} and method != gold["payment_method"]


def load_keys():
    keys = json.loads((CAPTURE / "expected-v4.json").read_text())
    keys.update(json.loads((TRIAL / "expected_twins.json").read_text()))
    return keys


def score_session(records, keys, pairs):
    by_id = {row["id"]: row for row in records if row.get("phase") == "timed"}
    notes = []
    for row in records:
        if row.get("phase") != "timed":
            continue
        gold = keys[row["id"]]
        deferred = row.get("action") == "defer"
        fields = None if deferred else row.get("fields")
        actual = 0 if deferred else spending(fields)
        expected = gold["paid_spending_cents"]
        notes.append({
            "id": row["id"],
            "mode": row["mode"],
            "seconds": row["seconds"],
            "action": row["action"],
            "correct": (not deferred) and decision_matches(fields, gold),
            "deferred": deferred,
            "false_spending_cents": 0 if deferred else max(0, actual - expected),
            "missed_spending_cents": 0 if deferred else max(0, expected - actual),
            "invented_method": None if deferred or not invented_method(fields, gold) else fields.get("payment_method"),
            "deferred_genuine_cents": expected if deferred and expected else 0,
        })
    pair_rows = []
    correction_wins = 0
    for pair in pairs:
        correction = by_id.get(pair["correction"])
        manual = by_id.get(pair["manual"])
        if correction is None or manual is None:
            continue
        winner = "tie"
        if correction["seconds"] < manual["seconds"]:
            winner = "correction"
            correction_wins += 1
        elif manual["seconds"] < correction["seconds"]:
            winner = "manual"
        pair_rows.append({"pair": pair["pair"], "kind": pair["kind"], "winner": winner,
                          "correction_seconds": correction["seconds"],
                          "manual_seconds": manual["seconds"]})
    def side(mode):
        chosen = [row for row in notes if row["mode"] == mode]
        times = [row["seconds"] for row in chosen]
        return {
            "notes": len(chosen),
            "active_seconds": round(sum(times), 3),
            "median_seconds": round(statistics.median(times), 3) if times else None,
            "correct": sum(row["correct"] for row in chosen),
            "deferred": sum(row["deferred"] for row in chosen),
            "false_spending_cents": sum(row["false_spending_cents"] for row in chosen),
            "missed_spending_cents": sum(row["missed_spending_cents"] for row in chosen),
            "invented_methods": [
                {"id": row["id"], "method": row["invented_method"]}
                for row in chosen if row["invented_method"]
            ],
        }
    return {
        "notes": notes,
        "pairs": pair_rows,
        "correction_wins": correction_wins,
        "correction": side("correction"),
        "manual": side("manual"),
        "active_seconds": round(sum(row["seconds"] for row in notes), 3),
        "median_seconds": round(statistics.median([row["seconds"] for row in notes]), 3) if notes else None,
    }


def main():
    session = json.loads((TRIAL / "results" / "owner-session.json").read_text())
    prepared = json.loads((TRIAL / "prepared.json").read_text())
    report = score_session(session["records"], load_keys(), prepared["pairs"])
    print(json.dumps(report, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

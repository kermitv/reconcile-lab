#!/usr/bin/env python3
"""Validate purchase-note captures. Answer keys stay in expected.json."""
import argparse
import json
import sys
from pathlib import Path

FIELDS = ("amount_cents", "purpose", "payment_status", "payment_method")
V3_FIELDS = FIELDS + ("status_evidence", "method_evidence")
STATUSES = {"paid", "unpaid"}
METHODS = {"cash", "card", "other"}
UNKNOWN = {None, "", "unknown", "n/a", "none"}


def paid_spending_cents(parsed):
    if not isinstance(parsed, dict):
        return 0
    if parsed.get("payment_status") != "paid":
        return 0
    amount = parsed.get("amount_cents")
    return amount if isinstance(amount, int) else 0


def extract_object(text):
    failures = []
    if text is None or not str(text).strip():
        return None, ["empty response"]
    raw = str(text).strip()
    body = raw
    if body.startswith("```"):
        failures.append("markdown fence")
        lines = [line for line in body.splitlines() if not line.strip().startswith("```")]
        body = "\n".join(lines).strip()
    try:
        parsed = json.loads(body)
        if not isinstance(parsed, dict):
            failures.append("top level is not an object")
            return None, failures
        if failures:
            return parsed, failures
        return parsed, []
    except json.JSONDecodeError:
        start = body.find("{")
        end = body.rfind("}")
        if start == -1 or end < start:
            failures.append("no JSON object")
            return None, failures
        failures.append("not raw JSON")
        try:
            parsed = json.loads(body[start : end + 1])
        except json.JSONDecodeError:
            failures.append("JSON does not parse")
            return None, failures
        if not isinstance(parsed, dict):
            failures.append("top level is not an object")
            return None, failures
        return parsed, failures


def normalize(parsed):
    if not isinstance(parsed, dict):
        return {}
    out = {}
    amount = parsed.get("amount_cents")
    if isinstance(amount, bool) or amount is None or (isinstance(amount, str) and amount in UNKNOWN):
        out["amount_cents"] = None
    elif isinstance(amount, int):
        out["amount_cents"] = amount
    elif isinstance(amount, float) and amount == int(amount):
        out["amount_cents"] = ("whole-number-not-int", int(amount))
    else:
        out["amount_cents"] = ("bad-type", amount)
    purpose = parsed.get("purpose")
    if purpose is None or (isinstance(purpose, str) and purpose.strip().lower() in UNKNOWN):
        out["purpose"] = None
    elif isinstance(purpose, str):
        out["purpose"] = purpose.strip().lower()
    else:
        out["purpose"] = ("bad-type", purpose)
    for key, allowed in (("payment_status", STATUSES), ("payment_method", METHODS)):
        value = parsed.get(key)
        if value is None or (isinstance(value, str) and value.strip().lower() in UNKNOWN):
            out[key] = None
        elif isinstance(value, str) and value.strip().lower() in allowed:
            out[key] = value.strip().lower()
        else:
            out[key] = ("bad-value", value)
    return out


def compare(expected, normalized):
    invented = []
    missed = []
    format_failures = []
    amount = normalized.get("amount_cents")
    if isinstance(amount, tuple) and amount[0] == "whole-number-not-int":
        format_failures.append("amount_cents is not an integer")
        amount = amount[1]
    elif isinstance(amount, tuple):
        format_failures.append("amount_cents has an unsupported type")
        amount = None
    if expected["amount_cents"] is not None and amount == expected["amount_cents"] // 100:
        format_failures.append("amount looks like dollars instead of cents")
        amount = None
    if amount != expected["amount_cents"]:
        if amount is None:
            if expected["amount_cents"] is not None:
                missed.append("amount_cents")
        elif expected["amount_cents"] is None:
            invented.append(f"amount_cents={amount}")
        else:
            invented.append(f"amount_cents={amount}")
            missed.append("amount_cents")
    purpose = normalized.get("purpose")
    if isinstance(purpose, tuple):
        format_failures.append("purpose has an unsupported type")
        purpose = None
    wanted = expected["purpose"]
    if wanted is None:
        if purpose is not None:
            invented.append(f"purpose={purpose}")
    elif purpose is None:
        missed.append("purpose")
    elif wanted not in purpose:
        invented.append(f"purpose={purpose}")
        missed.append("purpose")
    for key in ("payment_status", "payment_method"):
        value = normalized.get(key)
        if isinstance(value, tuple):
            format_failures.append(f"{key} is not an allowed value")
            shown = value[1]
            if expected[key] is None and shown not in (None, ""):
                invented.append(f"{key}={shown}")
            elif expected[key] is not None:
                missed.append(key)
            continue
        if value == expected[key]:
            continue
        if value is None:
            missed.append(key)
        elif expected[key] is None:
            invented.append(f"{key}={value}")
        else:
            invented.append(f"{key}={value}")
            missed.append(key)
    return invented, missed, format_failures


def score_note(expected, text, strict=False):
    parsed, format_failures = extract_object(text)
    if strict and isinstance(parsed, dict):
        if set(parsed) != set(FIELDS):
            format_failures.append("keys do not match the four-field capture schema")
        amount = parsed.get("amount_cents")
        if amount is not None and type(amount) is not int:
            format_failures.append("amount_cents must be a JSON integer or null")
        for key, choices in (("payment_status", STATUSES), ("payment_method", METHODS)):
            value = parsed.get(key)
            if value is not None and (not isinstance(value, str) or value not in choices):
                format_failures.append(f"{key} is outside the literal JSON schema")
    normalized = normalize(parsed)
    invented, missed, more_format = compare(expected, normalized)
    return {
        "parsed": parsed,
        "invented": invented,
        "missed": missed,
        "format_failures": format_failures + more_format,
        "paid_spending_cents": paid_spending_cents(normalize_for_total(parsed)),
        "gold_paid_spending_cents": expected["paid_spending_cents"],
    }


def normalize_for_total(parsed):
    if not isinstance(parsed, dict):
        return {}
    status = parsed.get("payment_status")
    amount = parsed.get("amount_cents")
    if isinstance(status, str):
        status = status.strip().lower()
    if isinstance(amount, float) and amount == int(amount):
        amount = int(amount)
    return {"payment_status": status, "amount_cents": amount}


def payment_delta(actual, gold):
    return {
        "false_payment_cents": max(0, actual - gold),
        "missed_payment_cents": max(0, gold - actual),
    }


def evidence_verdict(note_text, value, quote, support):
    """Return (ok, reason). A reason rejects the proposal for review."""
    if isinstance(value, tuple):
        return False, "value outside the schema"
    if value is None:
        if quote is None:
            return True, None
        return False, "evidence present for an unknown field"
    if not isinstance(quote, str) or quote == "":
        return False, "missing evidence"
    if quote not in note_text:
        return False, "quote is not verbatim"
    spans = support.get(value, [])
    if not any(span in quote for span in spans):
        return False, "quote does not support the decision"
    return True, None


def score_note_v3(expected, text, note_text):
    """Score fields, evidence, and paid spending as separate checks."""
    parsed, format_failures = extract_object(text)
    reasons = []
    if isinstance(parsed, dict):
        if set(parsed) != set(V3_FIELDS):
            reasons.append("keys do not match the six-field schema")
        for key in ("status_evidence", "method_evidence"):
            quote = parsed.get(key)
            if quote is not None and not isinstance(quote, str):
                reasons.append(f"{key} is not a string or null")
    else:
        reasons.append("no usable proposal")
    normalized = normalize(parsed)
    invented, missed, more_format = compare(expected, normalized)
    raw_format = format_failures + more_format
    quotes = parsed if isinstance(parsed, dict) else {}
    evidence = {}
    for field, quote_key, support_key in (
        ("payment_status", "status_evidence", "status_support"),
        ("payment_method", "method_evidence", "method_support"),
    ):
        ok, reason = evidence_verdict(
            note_text, normalized.get(field), quotes.get(quote_key), expected.get(support_key, {})
        )
        evidence[field] = {"ok": ok, "reason": reason}
        if reason is not None:
            reasons.append(f"{field}: {reason}")
    actual = paid_spending_cents(normalize_for_total(parsed))
    gold = expected["paid_spending_cents"]
    rejected = bool(reasons)
    return {
        "parsed": parsed,
        "raw_model_errors": {
            "invented": invented,
            "missed": missed,
            "format_failures": raw_format,
        },
        "fields_correct": not invented and not missed and not raw_format,
        "evidence": evidence,
        "evidence_correct": all(item["ok"] for item in evidence.values()),
        "validator": {"rejected": rejected, "reasons": reasons},
        "needs_review": rejected,
        "paid_spending_cents": actual,
        "gold_paid_spending_cents": gold,
        **payment_delta(actual, gold),
    }


def score_directory_v3(result_dir, notes, expected):
    by_id = {note["id"]: note for note in notes}
    if len(by_id) != len(notes) or set(by_id) != set(expected):
        raise ValueError("fixture IDs must be unique and have exactly one answer key each")
    rows = []
    for note_id, gold in expected.items():
        path = Path(result_dir) / f"{note_id}.txt"
        text = path.read_text() if path.is_file() else ""
        row = score_note_v3(gold, text, by_id[note_id]["text"])
        row["id"] = note_id
        row["split"] = by_id[note_id]["split"]
        rows.append(row)
    return {
        "notes": rows,
        "fields_correct": sum(row["fields_correct"] for row in rows),
        "evidence_correct": sum(row["evidence_correct"] for row in rows),
        "needs_review": sum(row["needs_review"] for row in rows),
        "false_payment_cents": sum(row["false_payment_cents"] for row in rows),
        "missed_payment_cents": sum(row["missed_payment_cents"] for row in rows),
        "note_count": len(rows),
    }


def score_directory(result_dir, notes, expected, strict=False):
    by_id = {note["id"]: note for note in notes}
    if len(by_id) != len(notes) or set(by_id) != set(expected):
        raise ValueError("fixture IDs must be unique and have exactly one answer key each")
    rows = []
    for note_id, gold in expected.items():
        path = Path(result_dir) / f"{note_id}.txt"
        text = path.read_text() if path.is_file() else ""
        row = score_note(gold, text, strict)
        row["id"] = note_id
        row["split"] = by_id[note_id]["split"]
        rows.append(row)
    totals = {}
    for split in dict.fromkeys(note["split"] for note in notes):
        chosen = [row for row in rows if row["split"] == split]
        totals[split] = {
            "paid_spending_cents": sum(row["paid_spending_cents"] for row in chosen),
            "gold_paid_spending_cents": sum(row["gold_paid_spending_cents"] for row in chosen),
        }
    return {"notes": rows, "totals": totals}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("results", type=Path)
    parser.add_argument("--version", choices=(1, 2, 3), type=int, default=1)
    parser.add_argument("--notes", type=Path)
    parser.add_argument("--expected", type=Path)
    args = parser.parse_args()
    root = Path(__file__).resolve().parent
    if args.version == 3:
        notes_path = args.notes or root / "notes-v3.json"
        expected_path = args.expected or root / "expected-v3.json"
        notes = json.loads(notes_path.read_text())
        expected = json.loads(expected_path.read_text())
        report = score_directory_v3(args.results, notes, expected)
    else:
        suffix = "-v2" if args.version == 2 else ""
        notes = json.loads((args.notes or root / f"notes{suffix}.json").read_text())
        expected = json.loads((args.expected or root / f"expected{suffix}.json").read_text())
        report = score_directory(args.results, notes, expected, strict=args.version == 2)
    json.dump(report, sys.stdout, indent=2)
    print()
    return 0


if __name__ == "__main__":
    sys.exit(main())

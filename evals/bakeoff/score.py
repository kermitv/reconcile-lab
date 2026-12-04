#!/usr/bin/env python3
"""Score reconcile output against a bank_id -> app_id answer key."""
import json
import sys


def load_rows(text):
    start = text.find("[")
    end = text.rfind("]")
    if start == -1 or end < start:
        raise ValueError("no JSON array")
    rows = json.loads(text[start : end + 1])
    if not isinstance(rows, list):
        raise ValueError("top level is not an array")
    return rows


def score(expected, rows):
    problems = []
    got = {}
    for row in rows:
        if not isinstance(row, dict):
            problems.append("a row is not an object")
            continue
        missing = [key for key in ("bank_id", "app_id", "confidence", "reason") if key not in row]
        if missing:
            problems.append(f"{row.get('bank_id')} missing {', '.join(missing)}")
        bank_id = row.get("bank_id")
        if bank_id in got:
            problems.append(f"repeated {bank_id}")
        got[bank_id] = row.get("app_id")

    if set(got) != set(expected):
        problems.append(f"bank ids {sorted(got)} != {sorted(expected)}")

    used = [app_id for app_id in got.values() if app_id is not None]
    if len(used) != len(set(used)):
        problems.append("reused app_id")

    false_links = []
    misses = []
    for bank_id, want in expected.items():
        have = got.get(bank_id, "MISSING")
        if have == want:
            continue
        if want is None or (have not in (None, "MISSING")):
            false_links.append(f"{bank_id}: got {have}, want {want}")
        else:
            misses.append(f"{bank_id}: got {have}, want {want}")
    return problems, false_links, misses


def main():
    if len(sys.argv) < 2:
        print("usage: score.py expected.json [output.txt]", file=sys.stderr)
        return 2
    expected = json.load(open(sys.argv[1]))
    raw = open(sys.argv[2]).read() if len(sys.argv) > 2 else sys.stdin.read()
    try:
        rows = load_rows(raw)
    except (ValueError, json.JSONDecodeError) as exc:
        print(f"fail schema: {exc}")
        return 1
    problems, false_links, misses = score(expected, rows)
    for item in problems:
        print(f"schema: {item}")
    for item in false_links:
        print(f"false link: {item}")
    for item in misses:
        print(f"miss: {item}")
    if problems or false_links or misses:
        print("fail")
        return 1
    print("pass")
    return 0


if __name__ == "__main__":
    sys.exit(main())

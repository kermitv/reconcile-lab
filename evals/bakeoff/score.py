#!/usr/bin/env python3
"""Score reconcile output against a bank_id -> app_id answer key."""
import json
import sys


def reply_text(raw):
    lines = raw.splitlines()
    index = 0
    while index < len(lines) and lines[index].startswith(("slug:", "task:", "seconds:")):
        index += 1
    if index and index < len(lines) and lines[index] == "":
        index += 1
    if index:
        return "\n".join(lines[index:])
    return raw


def is_raw_array(text):
    try:
        parsed = json.loads(text.strip())
    except json.JSONDecodeError:
        return False
    return isinstance(parsed, list)


def load_rows(text):
    if is_raw_array(text):
        return json.loads(text.strip())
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


def report(expected, reply):
    lines = []
    wrapped = not is_raw_array(reply)
    try:
        rows = load_rows(reply)
    except (ValueError, json.JSONDecodeError) as exc:
        return f"fail schema: {exc}\n", 1
    problems, false_links, misses = score(expected, rows)
    for item in problems:
        lines.append(f"schema: {item}")
    for item in false_links:
        lines.append(f"false link: {item}")
    for item in misses:
        lines.append(f"miss: {item}")
    if wrapped:
        lines.append("wrapped")
    if problems or false_links or misses:
        lines.append("fail")
        return "\n".join(lines) + "\n", 1
    lines.append("pass")
    return "\n".join(lines) + "\n", 0


def main():
    if len(sys.argv) < 2:
        print("usage: score.py expected.json [output.txt]", file=sys.stderr)
        return 2
    expected = json.load(open(sys.argv[1]))
    raw = open(sys.argv[2]).read() if len(sys.argv) > 2 else sys.stdin.read()
    text, code = report(expected, reply_text(raw))
    sys.stdout.write(text)
    return code


if __name__ == "__main__":
    sys.exit(main())

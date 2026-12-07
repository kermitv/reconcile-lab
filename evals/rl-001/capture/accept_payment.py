"""Replay v3 purchase proposals through a conservative single-payment intake rule.

This rule recognizes a small set of complete English declarations. Unrecognized
wording is retained for review. It never reads gold labels or model scorecards.
"""
import argparse
import hashlib
import json
import re
from decimal import Decimal
from pathlib import Path

RULE = "capture-accept-v1"
UNITS = dict(zip("one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen nineteen".split(), range(1, 20)))
TENS = dict(zip("twenty thirty forty fifty sixty seventy eighty ninety".split(), range(20, 100, 10)))
SMALL = "|".join(UNITS)
ROUND = "|".join(TENS)
ONES = "|".join(list(UNITS)[:9])
WORDS = rf"(?:(?:{ROUND})(?:[ -](?:{ONES}))?|{SMALL})"
MONEY = rf"(?P<amount>\$(?:0|[1-9][0-9]*)(?:\.[0-9]{{2}})?|{WORDS}(?: dollars?|-dollar))"
CARD = r"(?:card|mastercard|visa|amex)"
TENDER = rf"(?P<method>cash|{CARD})"
# Reject punctuation, qualifications, second events and multi-amount descriptions.
PURPOSE = r" for (?P<purpose>[a-z]+(?: [a-z]+){0,6})[.]?"
QUALIFIER = re.compile(r"\b(and|but|or|if|unless|whether|although|except|then|not|never|yet|only|pending|maybe|tomorrow|refunded|returned|reversed|cancelled|canceled|void|declined|failed|unpaid|instead|allegedly|apparently|reportedly)\b", re.I)
DECLARATIONS = [re.compile(form + PURPOSE, re.I) for form in (
    rf"(?:I )?(?P<verb>paid) {MONEY}(?: (?:in |by |with (?:my )?)?{TENDER})?",
    rf"I (?P<verb>charged) {MONEY} to my (?P<method>{CARD})",
    rf"(?:The [a-z]+ )(?P<verb>charged) my (?P<method>{CARD}) {MONEY}",
    rf"I (?P<verb>handed over) (?:a )?{MONEY} (?P<method>bill|in notes|in cash)",
    rf"I (?P<verb>passed|handed|gave) (?:the [a-z]+) {MONEY} (?P<method>in notes|in bills|in cash|in coins)",
    rf"The [a-z]+ (?P<verb>took) {MONEY} (?P<method>in bills|in notes|in cash|in coins) from me",
)]


def cents(text):
    if text.startswith("$"):
        return int(Decimal(text[1:]) * 100)
    words = re.sub(r"(?: dollars?|-dollar)$", "", text.lower()).replace("-", " ").split()
    return 100 * sum(UNITS.get(word, TENS.get(word, 0)) for word in words)


def covers(note, quote, span):
    """Require a verbatim quote covering the actual verb or tender in context."""
    if not isinstance(quote, str) or not quote.strip():
        return False
    return any(m.start() <= span[0] and m.end() >= span[1]
               for m in re.finditer(re.escape(quote), note))


def decide(note, proposal):
    result = {"state": "no_payment_proposed", "accepted_paid_cents": 0,
              "accepted_method": None, "review_reasons": []}
    reasons = result["review_reasons"]
    fields = {"amount_cents", "purpose", "payment_status", "payment_method", "status_evidence", "method_evidence"}
    if not isinstance(proposal, dict) or set(proposal) != fields:
        reasons.append("unreadable or incomplete proposal")
        result["state"] = "held"
        return result

    match = None
    if not QUALIFIER.search(note):
        for declaration in DECLARATIONS:
            match = declaration.fullmatch(note)
            if match:
                break
    status = proposal["payment_status"]
    method = proposal["payment_method"]
    if status != "paid":
        if match or status not in ("unpaid", None):
            reasons.append("payment status requires review")
        if method is not None:
            reasons.append("no completed payment supports the proposed method")
    elif not match:
        reasons.append("note does not establish a supported single-payment declaration")
    else:
        amount = proposal["amount_cents"]
        if type(amount) is not int or amount <= 0 or amount != cents(match["amount"]):
            reasons.append("amount differs from the stated payment")
        if not covers(note, proposal["status_evidence"], match.span("verb")):
            reasons.append("status evidence does not cover the payment action")
        if not reasons:
            result.update(state="accepted", accepted_paid_cents=amount)
            token = match["method"]
            if token:
                kind = "card" if re.fullmatch(CARD, token, re.I) else "cash"
                start, end = match.span("method")
                # "notes" in "in notes" is sufficient in a recognized handover.
                if token.lower().startswith("in "):
                    start += 3
                if kind == method and covers(note, proposal["method_evidence"], (start, end)):
                    result["accepted_method"] = kind
                else:
                    reasons.append("method omitted or unsupported by the quoted tender")
            elif method is not None:
                reasons.append("no method is stated for this payment")
    if reasons and result["state"] != "accepted":
        result["state"] = "held"
    return result


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def replay(notes_path, raw_dir):
    meta = json.loads((raw_dir / "run.json").read_text())
    if meta["prompt_version"] != "capture-v3" or meta["sha256"].get(notes_path.name) != digest(notes_path):
        raise ValueError("notes or prompt version do not match the saved run")
    rows = []
    for note in json.loads(notes_path.read_text()):
        raw = raw_dir / (note["id"] + ".txt")
        try:
            proposal = json.loads(raw.read_text())
        except json.JSONDecodeError:
            proposal = None
        rows.append({"id": note["id"], "raw_sha256": digest(raw), **decide(note["text"], proposal)})
    return {"rule": RULE, "notes_file": notes_path.name, "notes_sha256": digest(notes_path),
            "source_run": raw_dir.name, "rows": rows,
            "accepted_paid_cents": sum(row["accepted_paid_cents"] for row in rows)}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("notes", type=Path)
    parser.add_argument("raw_run", type=Path)
    args = parser.parse_args()
    print(json.dumps(replay(args.notes, args.raw_run), indent=2))

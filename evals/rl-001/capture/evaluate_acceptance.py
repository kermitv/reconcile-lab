"""Score accepted spending only after applying the rule without answer keys."""
import argparse
import json
from pathlib import Path

from accept_payment import RULE, digest, replay

CAPTURE = Path(__file__).resolve().parent


def score_run(raw_dir):
    meta = json.loads((raw_dir / "run.json").read_text())
    notes = CAPTURE / meta["notes_file"]
    result = replay(notes, raw_dir)
    key_names = [name for name in meta["sha256"] if name.startswith("expected")]
    if len(key_names) != 1:
        raise ValueError("expected exactly one scoring key in the saved run metadata")
    key = CAPTURE / key_names[0]
    if digest(key) != meta["sha256"][key.name]:
        raise ValueError(f"answer key changed since capture: {key}")
    expected = json.loads(key.read_text())
    if {r["id"] for r in result["rows"]} != set(expected):
        raise ValueError("source and answer key IDs differ")
    totals = dict(expected_cents=0, proposed_cents=0, accepted_cents=0, false_proposed_cents=0,
                  false_accepted_cents=0, genuine_cents_held=0, unsupported_methods_accepted=0,
                  notes_flagged=0)
    for row in result["rows"]:
        gold = expected[row["id"]]
        source = raw_dir / (row["id"] + ".txt")
        try:
            proposal = json.loads(source.read_text())
        except json.JSONDecodeError:
            proposal = None
        proposed = 0
        if isinstance(proposal, dict) and proposal.get("payment_status") == "paid":
            amount = proposal.get("amount_cents")
            if type(amount) is int:
                proposed = amount
        paid = gold["paid_spending_cents"]
        accepted = row["accepted_paid_cents"]
        totals["expected_cents"] += paid
        totals["proposed_cents"] += proposed
        totals["accepted_cents"] += accepted
        totals["false_proposed_cents"] += max(0, proposed - paid)
        totals["false_accepted_cents"] += max(0, accepted - paid)
        totals["genuine_cents_held"] += max(0, paid - accepted)
        totals["unsupported_methods_accepted"] += row["accepted_method"] not in (None, gold["payment_method"])
        totals["notes_flagged"] += bool(row["review_reasons"])
        row.update(proposed_cents=proposed, expected_cents=paid)
    result.update(source_run=str(raw_dir.relative_to(CAPTURE)), key_sha256=digest(key), totals=totals)
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("runs", type=Path, nargs="+")
    args = parser.parse_args()
    print(json.dumps({"rule": RULE, "rule_sha256": digest(CAPTURE / "accept_payment.py"),
                      "runs": [score_run(run.resolve()) for run in args.runs]}, indent=2))


if __name__ == "__main__":
    main()

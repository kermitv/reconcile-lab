"""Compare saved Apple on-device capture runs. Does not call a model."""
import argparse
import json
from pathlib import Path

from evaluate_acceptance import score_run

FIELDS = ("amount_cents", "payment_status", "payment_method")


def proposal(path):
    try:
        body = json.loads(path.read_text())
    except json.JSONDecodeError:
        return None
    if not isinstance(body, dict):
        return None
    return {field: body.get(field) for field in FIELDS}


def identity(raw_dir):
    meta = json.loads((raw_dir / "run.json").read_text())
    return {"run": raw_dir.name, "apple_identity": meta.get("apple_identity"),
            "os": meta.get("os"), "host": meta.get("host")}


def compare(baseline, repeats):
    baseline = Path(baseline)
    repeats = [Path(run) for run in repeats]
    scored = [score_run(run) for run in (baseline, *repeats)]
    notes = []
    for index, row in enumerate(scored[0]["rows"]):
        note_id = row["id"]
        views = [proposal(run / f"{note_id}.txt") for run in (baseline, *repeats)]
        repeat_views = views[1:]
        notes.append({
            "id": note_id,
            "proposals": views,
            "accepted_cents": [item["rows"][index]["accepted_paid_cents"] for item in scored],
            "repeats_agree": len(set(json.dumps(view, sort_keys=True) for view in repeat_views)) == 1,
            "matches_baseline": all(view == views[0] for view in repeat_views),
        })
    return {
        "baseline": identity(baseline),
        "repeats": [identity(run) for run in repeats],
        "totals": [item["totals"] for item in scored],
        "notes": notes,
        "repeat_notes_that_flip": [note["id"] for note in notes if not note["repeats_agree"]],
        "notes_that_differ_from_baseline": [note["id"] for note in notes if not note["matches_baseline"]],
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--baseline", type=Path, required=True)
    parser.add_argument("repeats", type=Path, nargs="+")
    args = parser.parse_args()
    print(json.dumps(compare(args.baseline, args.repeats), indent=2))


if __name__ == "__main__":
    main()

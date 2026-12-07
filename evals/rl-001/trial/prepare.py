#!/usr/bin/env python3
"""Build the owner-trial schedule from saved Apple proposals.

The schedule has no answer keys. A new correction note is included only when
the existing acceptance rule flags that saved proposal.
"""
import hashlib
import json
import sys
from pathlib import Path

CAPTURE = Path(__file__).resolve().parents[1] / "capture"
sys.path.insert(0, str(CAPTURE))
from accept_payment import decide  # noqa: E402

TRIAL = Path(__file__).resolve().parent
REPO = TRIAL.parents[2]
APPLE_RUN = CAPTURE / "results/v3/apple/20261205T013908.387063Z-notes-v4"
ORIGINALS = json.loads((CAPTURE / "notes-v4.json").read_text())
ORIGINAL_TEXT = {note["id"]: note["text"] for note in ORIGINALS}

# Fixed before the twin model run. Originals are the correction side for the
# first three pairs and the manual side for the last three.
PAIRS = [
    {"pair": 1, "kind": "cash on hand, no spending",
     "correction": "RL-001-V4-N01", "manual": "RL-001-T-N01"},
    {"pair": 2, "kind": "unsupported method on a genuine payment",
     "correction": "RL-001-V4-N04", "manual": "RL-001-T-N04"},
    {"pair": 3, "kind": "two-amount deposit",
     "correction": "RL-001-V4-N07", "manual": "RL-001-T-N07"},
    {"pair": 4, "kind": "genuine cash payment, method quote not accepted",
     "correction": "RL-001-T-N06", "manual": "RL-001-V4-N06"},
    {"pair": 5, "kind": "future payment, no spending",
     "correction": "RL-001-T-N08", "manual": "RL-001-V4-N08"},
    {"pair": 6, "kind": "someone else paid, no spending",
     "correction": "RL-001-T-N09", "manual": "RL-001-V4-N09"},
]
ORDER = [
    ("correction", "RL-001-V4-N01"),
    ("manual", "RL-001-V4-N08"),
    ("manual", "RL-001-T-N04"),
    ("correction", "RL-001-T-N06"),
    ("correction", "RL-001-V4-N07"),
    ("manual", "RL-001-V4-N09"),
    ("manual", "RL-001-T-N01"),
    ("correction", "RL-001-T-N09"),
    ("correction", "RL-001-V4-N04"),
    ("manual", "RL-001-T-N07"),
    ("manual", "RL-001-V4-N06"),
    ("correction", "RL-001-T-N08"),
]


def load_notes(path):
    return {note["id"]: note["text"] for note in json.loads(path.read_text())}


def proposal_for(note_id, apple_dir):
    if note_id.startswith("RL-001-V4-"):
        raw_path = APPLE_RUN / f"{note_id}.txt"
    else:
        raw_path = apple_dir / f"{note_id}.txt"
    raw = raw_path.read_text()
    return raw_path, raw, json.loads(raw)


def blank():
    return {"amount_cents": None, "purpose": None, "payment_status": None, "payment_method": None}


def item(note_id, mode, text, phase, raw_path=None, raw=None, proposal=None):
    if mode == "manual":
        rule = None
        initial = blank()
        digest = None
    else:
        rule = decide(text, proposal)
        initial = {key: proposal.get(key) for key in blank()}
        digest = hashlib.sha256(raw.encode()).hexdigest()
    return {
        "phase": phase,
        "mode": mode,
        "id": note_id,
        "text": text,
        "initial": initial,
        "rule": rule,
        "proposal_sha256": digest,
        "proposal_path": None if raw_path is None else str(raw_path.relative_to(REPO)),
    }


def main():
    if len(sys.argv) != 2:
        raise SystemExit("usage: prepare.py apple-result-dir")
    apple_dir = Path(sys.argv[1]).resolve()
    texts = {}
    texts.update(ORIGINAL_TEXT)
    texts.update(load_notes(TRIAL / "notes_apple.json"))
    texts.update(load_notes(TRIAL / "notes_manual.json"))
    dropped = []
    usable = []
    for pair in PAIRS:
        correction = pair["correction"]
        _, raw, proposal = proposal_for(correction, apple_dir)
        decision = decide(texts[correction], proposal)
        if not decision["review_reasons"]:
            dropped.append({**pair, "reason": "Apple's proposal was not flagged by the current rule",
                            "rule": decision, "proposal": proposal})
            continue
        original_id = correction if correction.startswith("RL-001-V4-") else pair["manual"]
        twin_id = pair["manual"] if original_id == correction else correction
        if abs(len(texts[original_id]) - len(texts[twin_id])) > 4:
            dropped.append({**pair, "reason": "reading length differs by more than four characters"})
            continue
        usable.append(pair)
    usable_ids = {note_id for pair in usable for note_id in (pair["correction"], pair["manual"])}
    schedule = [
        item("RL-001-T-P1", "correction", texts["RL-001-T-P1"], "practice",
             *(proposal_for("RL-001-T-P1", apple_dir))),
        item("RL-001-T-P2", "manual", texts["RL-001-T-P2"], "practice"),
    ]
    for mode, note_id in ORDER:
        if note_id not in usable_ids:
            continue
        if mode == "correction":
            raw_path, raw, proposal = proposal_for(note_id, apple_dir)
            schedule.append(item(note_id, mode, texts[note_id], "timed", raw_path, raw, proposal))
        else:
            schedule.append(item(note_id, mode, texts[note_id], "timed"))
    limitations = []
    twine = next((pair for pair in usable if pair["pair"] == 4), None)
    if twine is not None:
        _, _, proposal = proposal_for(twine["correction"], apple_dir)
        reasons = decide(texts[twine["correction"]], proposal)["review_reasons"]
        if reasons != ["method omitted or unsupported by the quoted tender"]:
            limitations.append(
                "Pair 4 uses two paid-cash notes of nearly the same length. "
                "The chalk original is flagged because its method quote does not cover cash. "
                "Apple read the twine note as $7.50 rather than $8.75, so that correction "
                "is flagged for the amount. The proposal was not edited."
            )
    prepared = {
        "prompt": "capture-v3",
        "rule": "capture-accept-v1",
        "source_run": "results/v3/apple/20261205T013908.387063Z-notes-v4",
        "twin_run": str(apple_dir.relative_to(REPO)),
        "pairs": usable,
        "dropped": dropped,
        "limitations": limitations,
        "human_timing": "pending",
    }
    (TRIAL / "prepared.json").write_text(json.dumps(prepared, indent=2) + "\n")
    (TRIAL / "schedule.json").write_text(json.dumps(schedule, indent=2) + "\n")
    print(f"pairs {len(usable)} dropped {len(dropped)} notes {len(schedule)}")
    for row in dropped:
        print(f"dropped pair {row['pair']}: {row['reason']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())

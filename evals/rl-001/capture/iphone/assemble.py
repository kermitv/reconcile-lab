"""Package pasted iPhone replies for the existing acceptance scorer.

Does not call a model. Copies each reply file unchanged. A missing reply is
an error. This script does not invent a response.
"""
import hashlib
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

CAPTURE = Path(__file__).resolve().parents[1]
INBOX = Path(__file__).resolve().parent / "inbox"
PROMPT = CAPTURE / "prompt-v3.txt"
NOTES = CAPTURE / "notes-v4.json"
KEY = CAPTURE / "expected-v4.json"
CLOUD_MODELS = {"cloud", "cloud pro", "private cloud compute", "extension model", "chatgpt"}
RADIOS = {"off", "on", "not observed"}
MAC = {"unreachable", "reachable", "not observed"}
RECORDED = {"before the first note", "after reconnect", "not observed"}


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def load_notes():
    notes = json.loads(NOTES.read_text())
    if [note["id"] for note in notes] != [f"RL-001-V4-N{i:02d}" for i in range(1, 10)]:
        raise ValueError("notes-v4.json is not the prepared nine-note set")
    return notes


def network(conditions):
    wifi = conditions["wifi"]
    cellular = conditions["cellular"]
    mac = conditions["mac"]
    line = f"wifi {wifi}; cellular {cellular}; mac {mac}"
    confirmed = wifi == "off" and cellular == "off" and mac == "unreachable"
    if not confirmed:
        line += "; radio-off not confirmed"
    return line, confirmed


def read_conditions(path):
    try:
        conditions = json.loads(path.read_text())
    except (OSError, json.JSONDecodeError) as exc:
        raise ValueError(f"conditions file is missing or unreadable: {path}") from exc
    if conditions.get("status") != "replies-saved":
        raise ValueError("set status to replies-saved only after the nine replies are stored")
    for field in ("date", "iphone_model", "os_build", "selected_model"):
        if not isinstance(conditions.get(field), str) or not conditions[field].strip():
            raise ValueError(f"record {field} before packaging")
    if conditions.get("wifi") not in RADIOS or conditions.get("cellular") not in RADIOS:
        raise ValueError("wifi and cellular must be off, on, or not observed")
    if conditions.get("mac") not in MAC:
        raise ValueError("mac must be unreachable, reachable, or not observed")
    if conditions.get("conditions_recorded") not in RECORDED:
        raise ValueError("conditions_recorded must say when the radios and Mac were checked")
    if not isinstance(conditions.get("changes_or_uncertainty"), str):
        raise ValueError("changes_or_uncertainty must be a string")
    selected = conditions["selected_model"].strip().casefold()
    if selected in CLOUD_MODELS:
        raise ValueError("keep Cloud, Cloud Pro, and extension models out of this package")
    return conditions


def assemble(inbox, destination):
    conditions = read_conditions(Path(inbox) / "conditions.json")
    notes = load_notes()
    missing = [note["id"] for note in notes if not (Path(inbox) / f"{note['id']}.txt").is_file()]
    if missing:
        raise ValueError("missing reply files: " + ", ".join(missing))
    line, confirmed = network(conditions)
    destination = Path(destination)
    destination.mkdir(parents=True, exist_ok=False)
    replies = {}
    for note in notes:
        source = Path(inbox) / f"{note['id']}.txt"
        target = destination / source.name
        target.write_bytes(source.read_bytes())
        replies[source.name] = digest(target)
    meta = {
        "model": conditions["selected_model"].strip(),
        "on_device_label": conditions["selected_model"].strip().casefold() == "on-device",
        "backend": "iphone-shortcuts",
        "network": line,
        "offline_confirmed": confirmed,
        "observed_date": conditions["date"].strip(),
        "conditions_recorded": conditions["conditions_recorded"],
        "packaged_utc": datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S.%fZ"),
        "device": conditions["iphone_model"].strip(),
        "os": conditions["os_build"].strip(),
        "human_review_time": "not observed",
        "prompt_version": "capture-v3",
        "notes_file": NOTES.name,
        "input_ids": [note["id"] for note in notes],
        "changes_or_uncertainty": conditions["changes_or_uncertainty"],
        "conditions": conditions,
        "reply_sha256": replies,
        "sha256": {path.name: digest(path) for path in (PROMPT, NOTES, KEY)},
    }
    (destination / "run.json").write_text(json.dumps(meta, indent=2) + "\n")
    return destination


def main():
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S.%fZ")
    destination = CAPTURE / "results" / "v3" / "iphone" / f"{stamp}-notes-v4"
    try:
        out = assemble(INBOX, destination)
    except ValueError as exc:
        print(exc, file=sys.stderr)
        return 2
    print(f"Result directory: {out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())

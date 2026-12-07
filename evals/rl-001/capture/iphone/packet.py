"""Write the phone packet for the nine-note capture. Does not call a model."""
import hashlib
import json
from pathlib import Path

CAPTURE = Path(__file__).resolve().parents[1]
PROMPT = CAPTURE / "prompt-v3.txt"
NOTES = CAPTURE / "notes-v4.json"
OUT = Path(__file__).resolve().parent / "phone-packet.txt"


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def render():
    notes = json.loads(NOTES.read_text())
    ids = " ".join(note["id"] for note in notes)
    parts = [
        "RL-001 iPhone packet",
        "prompt_version: capture-v3",
        f"prompt_file: {PROMPT.name}",
        f"prompt_sha256: {digest(PROMPT)}",
        f"notes_file: {NOTES.name}",
        f"notes_sha256: {digest(NOTES)}",
        f"input_ids: {ids}",
        "",
        "Copy this file to the iPhone while it is online. Paste PROMPT into Use Model.",
        "Paste one NOTE per run. Do not include an answer key.",
        "",
        "=== PROMPT ===",
        PROMPT.read_text(),
    ]
    for note in notes:
        parts.append(f"=== {note['id']} ===")
        parts.append(note["text"])
        parts.append("")
    return "\n".join(parts)


def main():
    OUT.write_text(render())
    print(OUT)


if __name__ == "__main__":
    main()

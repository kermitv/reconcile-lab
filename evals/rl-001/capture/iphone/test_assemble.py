import json
import sys
import tempfile
import unittest
from pathlib import Path

IPHONE = Path(__file__).resolve().parent
CAPTURE = IPHONE.parent
sys.path.insert(0, str(IPHONE))
sys.path.insert(0, str(CAPTURE))

import assemble
import evaluate_acceptance
import packet


BLANK = {
    "amount_cents": None,
    "purpose": None,
    "payment_status": None,
    "status_evidence": None,
    "payment_method": None,
    "method_evidence": None,
}


def conditions(**updates):
    base = {
        "status": "replies-saved",
        "date": "2026-12-04",
        "iphone_model": "example",
        "os_build": "example",
        "selected_model": "On-Device",
        "conditions_recorded": "before the first note",
        "wifi": "not observed",
        "cellular": "not observed",
        "mac": "not observed",
        "changes_or_uncertainty": "",
    }
    base.update(updates)
    return base


def fill(inbox, replies, observed):
    inbox.mkdir()
    (inbox / "conditions.json").write_text(json.dumps(observed))
    for name, body in replies.items():
        (inbox / name).write_bytes(body)


class IPhonePackage(unittest.TestCase):
    def test_packet_matches_sources_and_hides_the_key(self):
        rendered = packet.render()
        notes = json.loads((CAPTURE / "notes-v4.json").read_text())
        prompt = (CAPTURE / "prompt-v3.txt").read_text()
        self.assertIn(prompt, rendered)
        self.assertNotIn("paid_spending_cents", rendered)
        for note in notes:
            self.assertIn(note["id"], rendered)
            self.assertIn(note["text"], rendered)
        sheet = (IPHONE / "RUN.md").read_text()
        for note in notes:
            self.assertIn(note["id"], sheet)
            self.assertIn(note["text"], sheet)

    def test_missing_reply_is_not_replaced(self):
        with tempfile.TemporaryDirectory() as tmp:
            inbox = Path(tmp) / "inbox"
            notes = assemble.load_notes()
            replies = {f"{note['id']}.txt": b"{}\n" for note in notes}
            del replies["RL-001-V4-N04.txt"]
            fill(inbox, replies, conditions())
            with self.assertRaises(ValueError) as caught:
                assemble.assemble(inbox, Path(tmp) / "out")
            self.assertIn("RL-001-V4-N04", str(caught.exception))
            self.assertFalse((Path(tmp) / "out").exists())

    def test_cloud_selection_stays_out(self):
        with tempfile.TemporaryDirectory() as tmp:
            inbox = Path(tmp) / "inbox"
            notes = assemble.load_notes()
            replies = {f"{note['id']}.txt": b"{}\n" for note in notes}
            fill(inbox, replies, conditions(selected_model="Cloud Pro"))
            with self.assertRaises(ValueError):
                assemble.assemble(inbox, Path(tmp) / "out")

    def test_packaged_replies_score_without_repair(self):
        with tempfile.TemporaryDirectory(dir=CAPTURE) as tmp:
            inbox = Path(tmp) / "inbox"
            notes = assemble.load_notes()
            raw = "INTERRUPTED: Shortcuts closed\n".encode()
            replies = {f"{note['id']}.txt": (json.dumps(BLANK) + "\n").encode() for note in notes}
            replies["RL-001-V4-N03.txt"] = raw
            fill(inbox, replies, conditions(wifi="off", cellular="off", mac="unreachable"))
            out = assemble.assemble(inbox, Path(tmp) / "out")
            self.assertEqual((out / "RL-001-V4-N03.txt").read_bytes(), raw)
            meta = json.loads((out / "run.json").read_text())
            self.assertTrue(meta["offline_confirmed"])
            self.assertEqual(meta["prompt_version"], "capture-v3")
            scored = evaluate_acceptance.score_run(out)
            row = next(item for item in scored["rows"] if item["id"] == "RL-001-V4-N03")
            self.assertEqual(row["state"], "held")
            self.assertIn("unreadable or incomplete proposal", row["review_reasons"])

            inbox = Path(tmp) / "unconfirmed"
            fill(inbox, replies, conditions())
            other = assemble.assemble(inbox, Path(tmp) / "other")
            recorded = json.loads((other / "run.json").read_text())
            self.assertFalse(recorded["offline_confirmed"])
            self.assertIn("radio-off not confirmed", recorded["network"])


if __name__ == "__main__":
    unittest.main()

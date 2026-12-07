import json
import tempfile
import unittest
from pathlib import Path

import apple_repeat
from accept_payment import digest
from run import host_facts, run_apple

CAPTURE = Path(__file__).resolve().parent
BLANK = {
    "amount_cents": None,
    "purpose": None,
    "payment_status": None,
    "status_evidence": None,
    "payment_method": None,
    "method_evidence": None,
}


def write_run(root, amount):
    root.mkdir()
    notes = json.loads((CAPTURE / "notes-v4.json").read_text())
    for note in notes:
        body = dict(BLANK)
        if note["id"] == "RL-001-V4-N01":
            body["amount_cents"] = amount
        (root / f"{note['id']}.txt").write_text(json.dumps(body))
    (root / "run.json").write_text(json.dumps({
        "prompt_version": "capture-v3",
        "notes_file": "notes-v4.json",
        "os": "test",
        "sha256": {name: digest(CAPTURE / name) for name in
                   ("prompt-v3.txt", "notes-v4.json", "expected-v4.json")},
    }))


class AppleRepeat(unittest.TestCase):
    def test_three_runs_keep_a_flip_separate_from_the_baseline(self):
        with tempfile.TemporaryDirectory(dir=CAPTURE) as tmp:
            root = Path(tmp)
            write_run(root / "baseline", 4100)
            write_run(root / "one", 4100)
            write_run(root / "two", 4100)
            write_run(root / "three", 4800)
            report = apple_repeat.compare(root / "baseline", [root / "one", root / "two", root / "three"])
            self.assertEqual(report["repeat_notes_that_flip"], ["RL-001-V4-N01"])
            self.assertEqual(report["notes_that_differ_from_baseline"], ["RL-001-V4-N01"])
            stable = next(note for note in report["notes"] if note["id"] == "RL-001-V4-N02")
            self.assertTrue(stable["repeats_agree"])
            self.assertTrue(stable["matches_baseline"])

    def test_host_facts_omit_machine_identifiers(self):
        facts = host_facts()
        self.assertEqual(set(facts), {"hw_model", "os_build"})
        blob = json.dumps(facts)
        self.assertNotIn("IOPlatformSerial", blob)
        self.assertNotIn("Provisioning", blob)


class AppleIdentity(unittest.TestCase):
    def test_saved_identity_is_attached(self):
        with tempfile.TemporaryDirectory(dir=CAPTURE) as tmp:
            root = Path(tmp)
            out = root / "out"
            out.mkdir()
            binary = root / "fake-apple.sh"
            binary.write_text(
                "#!/bin/sh\n"
                "printf '%s\\n' '{\"variant\":\"AFM 3 Core Advanced\",\"context_size\":8192}' > \"$3/identity.json\"\n"
                "printf '%s\\n' '{}' > \"$3/N.txt\"\n"
            )
            binary.chmod(0o755)
            meta = run_apple(binary, out, root / "prompt.txt", root / "notes.json",
                             [{"id": "N", "text": "note"}])
            self.assertEqual(meta["apple_identity"]["variant"], "AFM 3 Core Advanced")
            self.assertIn("hw_model", meta["host"])


if __name__ == "__main__":
    unittest.main()

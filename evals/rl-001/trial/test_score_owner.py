import unittest

from score_owner import score_session

KEYS = {
    "paid-note": {"amount_cents": 1500, "purpose": "deposit", "payment_status": "paid",
                  "payment_method": None, "paid_spending_cents": 1500},
    "paid-twin": {"amount_cents": 2000, "purpose": "deposit", "payment_status": "paid",
                  "payment_method": None, "paid_spending_cents": 2000},
    "none-note": {"amount_cents": 4100, "purpose": "wreath", "payment_status": None,
                  "payment_method": None, "paid_spending_cents": 0},
    "none-twin": {"amount_cents": 2700, "purpose": "lantern", "payment_status": None,
                  "payment_method": None, "paid_spending_cents": 0},
}
PAIRS = [
    {"pair": 1, "kind": "two-amount deposit", "correction": "paid-note", "manual": "paid-twin"},
    {"pair": 2, "kind": "no spending", "correction": "none-note", "manual": "none-twin"},
]


def record(note_id, mode, seconds, action, fields):
    return {"phase": "timed", "id": note_id, "mode": mode, "seconds": seconds,
            "action": action, "fields": fields}


class ScoreOwnerTest(unittest.TestCase):
    def test_false_spending_stays_visible_when_correction_is_faster(self):
        records = [
            record("paid-note", "correction", 4, "save",
                   {"amount_cents": 6500, "purpose": "deposit", "payment_status": "paid",
                    "payment_method": "cash"}),
            record("paid-twin", "manual", 9, "save",
                   {"amount_cents": 2000, "purpose": "deposit", "payment_status": "paid",
                    "payment_method": None}),
            record("none-note", "correction", 5, "defer", None),
            record("none-twin", "manual", 3, "save",
                   {"amount_cents": 2700, "purpose": "lantern", "payment_status": None,
                    "payment_method": None}),
        ]
        report = score_session(records, KEYS, PAIRS)
        self.assertEqual(report["correction_wins"], 1)
        self.assertEqual(report["correction"]["correct"], 0)
        self.assertEqual(report["manual"]["correct"], 2)
        self.assertEqual(report["correction"]["false_spending_cents"], 5000)
        self.assertEqual(report["correction"]["invented_methods"],
                         [{"id": "paid-note", "method": "cash"}])
        self.assertEqual(report["notes"][2]["deferred_genuine_cents"], 0)
        self.assertTrue(report["notes"][2]["deferred"])
        self.assertEqual(report["active_seconds"], 21)
        self.assertIn(report["correction"]["median_seconds"], (4, 4.5, 5))

    def test_unknown_method_counts_for_a_genuine_payment(self):
        fields = {"amount_cents": 1500, "purpose": "frame deposit", "payment_status": "paid",
                  "payment_method": None}
        records = [
            record("paid-note", "correction", 2, "save", fields),
            record("paid-twin", "manual", 2, "save",
                   {"amount_cents": 2000, "purpose": "deposit", "payment_status": "paid",
                    "payment_method": None}),
            record("none-note", "correction", 2, "save",
                   {"amount_cents": 4100, "purpose": "wreath", "payment_status": None,
                    "payment_method": None}),
            record("none-twin", "manual", 2, "save",
                   {"amount_cents": 2700, "purpose": "lantern", "payment_status": "paid",
                    "payment_method": None}),
        ]
        report = score_session(records, KEYS, PAIRS)
        self.assertEqual(report["correction"]["correct"], 2)
        self.assertEqual(report["manual"]["missed_spending_cents"], 0)
        self.assertEqual(report["manual"]["false_spending_cents"], 2700)
        self.assertEqual(report["correction_wins"], 0)


if __name__ == "__main__":
    unittest.main()

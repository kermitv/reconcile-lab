import unittest

from accept_payment import decide


def paid(amount, status_quote, method=None, method_quote=None):
    return dict(amount_cents=amount, purpose=None, payment_status="paid",
                status_evidence=status_quote, payment_method=method, method_evidence=method_quote)


class CaptureAcceptance(unittest.TestCase):
    def test_unsupported_claims_are_held(self):
        for text, quote in [
            ("Admission costs $12. I have cash in my bag.", "I have cash in my bag"),
            ("I have not paid $12 for admission.", "paid"),
            ("He asked, ‘Have you paid $12 for admission?’", "paid"),
            ("If I paid $12 for admission, I'd have a receipt.", "paid"),
            ("My friend paid $12 for admission.", "paid"),
            ("I paid $12 for admission but the payment was reversed.", "paid"),
            ("The price is $22. I paid $12 as a deposit.", "paid"),
        ]:
            with self.subTest(text=text):
                row = decide(text, paid(1200, quote))
                self.assertEqual((row["state"], row["accepted_paid_cents"]), ("held", 0))

    def test_partial_quote_and_independent_method(self):
        row = decide("The shop charged my Mastercard $8.50 for ink.",
                     paid(850, "charged", "card", "Mastercard"))
        self.assertEqual((row["accepted_paid_cents"], row["accepted_method"]), (850, "card"))
        row = decide("I paid $27 for the gloves.", paid(2700, "I paid", "cash", "I paid"))
        self.assertEqual((row["accepted_paid_cents"], row["accepted_method"]), (2700, None))
        self.assertTrue(row["review_reasons"])

    def test_wrong_amount_and_word_amount(self):
        self.assertEqual(decide("I paid $36 for the lamp.", paid(6300, "paid"))["state"], "held")
        note = "I handed over a fifty-dollar bill for the print."
        self.assertEqual(decide(note, paid(1000, "handed over"))["state"], "held")
        row = decide(note, paid(5000, "handed over", "cash", "bill"))
        self.assertEqual((row["accepted_paid_cents"], row["accepted_method"]), (5000, "cash"))

    def test_wrong_quote_bad_schema_and_missing_paid(self):
        note = "I paid $8 for ink."
        self.assertEqual(decide(note, paid(800, "for ink"))["state"], "held")
        self.assertEqual(decide(note, {})["state"], "held")
        proposal = paid(800, None)
        proposal["payment_status"] = None
        self.assertEqual(decide(note, proposal)["state"], "held")


if __name__ == "__main__":
    unittest.main()

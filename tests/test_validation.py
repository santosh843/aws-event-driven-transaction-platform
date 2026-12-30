import unittest

from src.lambda_function import process_csv_text, validate_transaction


class ValidationTests(unittest.TestCase):
    def test_valid_row(self):
        row = {
            "transaction_id": "TXN-1",
            "transaction_date": "2026-12-01",
            "customer_id": "C-1",
            "amount": "25.50",
            "currency": "USD",
        }
        self.assertEqual(validate_transaction(row), (True, ""))

    def test_non_numeric_amount(self):
        row = {
            "transaction_id": "TXN-1",
            "transaction_date": "2026-12-01",
            "customer_id": "C-1",
            "amount": "abc",
            "currency": "USD",
        }
        valid, reason = validate_transaction(row)
        self.assertFalse(valid)
        self.assertEqual(reason, "Amount must be numeric")

    def test_zero_amount(self):
        row = {
            "transaction_id": "TXN-1",
            "transaction_date": "2026-12-01",
            "customer_id": "C-1",
            "amount": "0",
            "currency": "USD",
        }
        self.assertFalse(validate_transaction(row)[0])

    def test_missing_fields(self):
        valid, reason = validate_transaction({"transaction_id": "TXN-1"})
        self.assertFalse(valid)
        self.assertIn("Missing required field", reason)

    def test_csv_rows_split(self):
        csv_text = (
            "transaction_id,transaction_date,customer_id,amount,currency\n"
            "TXN-1,2026-12-01,C-1,25.00,USD\n"
            "TXN-2,2026-12-02,C-2,wrong,USD\n"
        )
        valid, rejected = process_csv_text(csv_text)
        self.assertEqual(len(valid), 1)
        self.assertEqual(len(rejected), 1)
        self.assertEqual(rejected[0]["rejection_reason"], "Amount must be numeric")

    def test_missing_columns_raises(self):
        with self.assertRaisesRegex(ValueError, "missing required column"):
            process_csv_text("transaction_id,amount\nTXN-1,10\n")


if __name__ == "__main__":
    unittest.main()

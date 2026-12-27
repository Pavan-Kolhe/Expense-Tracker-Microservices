import os
import sys
import unittest

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "src")))

from app.service.regexEngine import RegexEngine
from app.service.localNlpEngine import LocalNlpEngine
from app.service.messageService import MessageService


class TestParserRegression(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.regex = RegexEngine()
        cls.nlp = LocalNlpEngine()
        cls.hybrid = MessageService()

    def test_frontend_presets_supported(self):
        # 1. HDFC UPI Debit
        res = self.hybrid.process_message(
            "Dear UPI user A/C 4589 debited by 350.00 on 18-Oct-26 from HDFC Bank to SWIGGY. Ref 429182."
        )
        self.assertIsNotNone(res)
        self.assertAlmostEqual(res["amount"], 350.0)
        self.assertEqual(res["transaction_type"], "DEBIT")
        self.assertEqual(res["payment_mode"], "UPI")
        self.assertEqual(res["bank_name"], "HDFC")
        self.assertEqual(res["account_ref"], "XX4589")
        self.assertEqual(res["merchant"], "Swiggy")

        # 2. ICICI Salary Credit
        res_cr = self.hybrid.process_message(
            "Salary of INR 85,000.00 credited to your A/C XX9012 on 01-Oct-26 by INFOSYS."
        )
        self.assertIsNotNone(res_cr)
        self.assertAlmostEqual(res_cr["amount"], 85000.0)
        self.assertEqual(res_cr["transaction_type"], "CREDIT")
        self.assertEqual(res_cr["account_ref"], "XX9012")
        self.assertEqual(res_cr["merchant"].lower(), "infosys")

    def test_icici_dual_debit_credit_bug_fixed(self):
        # Payee is "credited" while user account is "debited" -> must be DEBIT
        sms = (
            "Acct XXX702 debited with INR42.97 on 03-Dec-19 and "
            "bharatpe09899148115@yesbankltd credited.Info:UPI-933716309044."
        )
        res = self.hybrid.process_message(sms)
        self.assertIsNotNone(res)
        self.assertAlmostEqual(res["amount"], 42.97)
        self.assertEqual(res["transaction_type"], "DEBIT")
        self.assertEqual(res["account_ref"], "XX702")
        self.assertEqual(res["payment_mode"], "UPI")

    def test_icici_semicolon_payee_and_3digit_acct(self):
        sms = (
            "ICICI Bank Acct XX556 debited for Rs 30.00 on 10-Mar-25; "
            "Hotel Dhana Shr credited. UPI:506930432346. Call 18002662 for dispute."
        )
        res = self.hybrid.process_message(sms)
        self.assertIsNotNone(res)
        self.assertAlmostEqual(res["amount"], 30.0)
        self.assertEqual(res["transaction_type"], "DEBIT")
        self.assertEqual(res["account_ref"], "XX556")
        self.assertEqual(res["bank_name"], "ICICI")
        self.assertIn("hotel", res["merchant"].lower())

    def test_balance_distractor_ignored(self):
        sms = (
            "Your A/c XXXXXX5888 has been debited with Rs 6979.77 on 09-03-2026 "
            "towards NACH mandate of NAVI FINSERV LTD. Avl Bal: Rs.28,045.78 -Narmada Bank"
        )
        res = self.hybrid.process_message(sms)
        self.assertIsNotNone(res)
        self.assertAlmostEqual(res["amount"], 6979.77)
        self.assertEqual(res["merchant"], "Navi Finserv")
        self.assertEqual(res["account_ref"], "XX5888")

    def test_non_financial_and_failed_rejected(self):
        rejects = [
            "SBI: Your One Time Password (OTP) for transaction of INR 500 is 192842.",
            "IBOTP for Rs. 2000 transfer on ICICI Bank using GPay. Use 244103 within 1 hour & keep secure.",
            "Your ICICI Bank Savings Acc opening Auth Code is: 8789.",
            "Dear Customer, your ICICI Bank account balance for A/C XX8812 is INR 45,210.50.",
            "Dear Customer, your payment of Rs 610.64 for Youtube, as per Standing Instruction X, is due by 18/05/2022 and will be debited through your Card 5444.",
            "Transaction failed: Rs. 1,299.00 at Swiggy could not be processed due to insufficient balance.",
            "Congratulations! You are pre-approved for a personal loan of Rs 5,00,000 from Axis Bank.",
            "Congrats! Nokia 3650 is yours. Calls cost 150p/min.",
        ]
        for text in rejects:
            with self.subTest(text=text[:50]):
                self.assertIsNone(self.hybrid.process_message(text))

    def test_statement_csv_and_signed_amounts(self):
        # Trailing signed ledger amount + date token (must NOT pick year/day as amount)
        stmt1 = self.hybrid.process_message(
            "14/12/2025 NEFT DR-DCNB0736639-VENKATESH BANERJEE-NETBANK, MUM-MLBRN95084612153-FLAT RENT DEC -14240.00"
        )
        self.assertIsNotNone(stmt1)
        self.assertAlmostEqual(stmt1["amount"], 14240.0)
        self.assertEqual(stmt1["transaction_type"], "DEBIT")
        self.assertIn("venkatesh", stmt1["merchant"].lower())

        # CSV debit row with running balance
        stmt2 = self.hybrid.process_message(
            'Txn Date,Description,Debit,Credit,Balance\n31/05/26,"NEFT/N769354490552058/REKHA PATEL/HOUSE RENT",33392.65,,542911.84'
        )
        self.assertIsNotNone(stmt2)
        self.assertAlmostEqual(stmt2["amount"], 33392.65)
        self.assertEqual(stmt2["transaction_type"], "DEBIT")
        self.assertIn("rekha", stmt2["merchant"].lower())

        # Completed wallet credit containing 'Total balance is' should NOT be rejected
        cr = self.hybrid.process_message(
            "₹42.73 has been credited to your Swiggy Money (Powered by ICICI Bank). Total balance is ₹883.47."
        )
        self.assertIsNotNone(cr)
        self.assertAlmostEqual(cr["amount"], 42.73)
        self.assertEqual(cr["transaction_type"], "CREDIT")

    def test_pii_masking(self):
        masked = RegexEngine.mask_pii("Contact 9876543210 card 4111222233334444")
        self.assertNotIn("9876543210", masked)
        self.assertIn("[PHONE_MASKED]", masked)
        self.assertNotIn("4111222233334444", masked)
        self.assertIn("XX4444", masked)

    def test_nlp_tier2_handles_conversational_and_unseen_entities(self):
        res = self.nlp.parse("Paid 650 rs to Blue Tokai Coffee via UPI")
        self.assertIsNotNone(res)
        self.assertAlmostEqual(res["amount"], 650.0)
        self.assertEqual(res["payment_mode"], "UPI")
        self.assertNotEqual(res["merchant"], "Unknown")

        chat = self.hybrid.process_message("ordered movie tickets on BookMyShow for 650")
        self.assertIsNotNone(chat)
        self.assertAlmostEqual(chat["amount"], 650.0)
        self.assertEqual(chat["merchant"], "BookMyShow")


if __name__ == "__main__":
    unittest.main()

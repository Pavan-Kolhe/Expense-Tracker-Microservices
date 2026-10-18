import re
from typing import Optional, Dict, Any, Tuple

MERCHANT_CATEGORY_MAP = {
    "swiggy": ("Swiggy", "Food & Dining"),
    "zomato": ("Zomato", "Food & Dining"),
    "starbucks": ("Starbucks", "Food & Dining"),
    "uber": ("Uber", "Transportation"),
    "ola": ("Ola", "Transportation"),
    "auto": ("Auto", "Transportation"),
    "amazon": ("Amazon", "Shopping"),
    "flipkart": ("Flipkart", "Shopping"),
    "blinkit": ("Blinkit", "Groceries"),
    "zepto": ("Zepto", "Groceries"),
    "reliance fresh": ("Reliance Fresh", "Groceries"),
    "shell petrol": ("Shell Petrol", "Fuel"),
    "bookmyshow": ("BookMyShow", "Entertainment"),
    "netflix": ("Netflix", "Entertainment"),
    "apollo pharmacy": ("Apollo Pharmacy", "Healthcare"),
    "decathlon": ("Decathlon", "Sports"),
    "ramesh": ("Ramesh", "Food & Dining")
}

KNOWN_BANKS = ["HDFC", "SBI", "ICICI", "AXIS", "KOTAK", "PNB", "BOB", "INDUSIND", "YES BANK"]

REJECT_PATTERNS = [
    re.compile(r'\b(?:otp|one time password|verification code|security code)\b', re.IGNORECASE),
    re.compile(r'\b(?:pre-approved|apply now|flat \d+% off|cashback offer|congratulations)\b', re.IGNORECASE),
    re.compile(r'\b(?:available balance for a/c|balance for a/c|bill of .* is due|cheque book)\b', re.IGNORECASE),
]

CARD_PATTERNS = [
    # 1. Alert: Rs.500 debited from HDFC Bank card XX1234 at Swiggy on 18-Oct
    re.compile(
        r'(?:Rs\.?|INR)\s*(?P<amount>\d+(?:\.\d{1,2})?)\s+'
        r'.*?(?:debited|spent|successful)'
        r'.*?(?:card|a/c)\s*(?:ending|xx)?\s*(?P<acct>\d{4})?'
        r'.*?\bat\s+(?P<merchant>[A-Za-z0-9\s]+?)(?:\s+on|\.|$)',
        re.IGNORECASE
    ),
    # 2. Your HDFC credit card ending 1234 was spent for Rs 500 at Swiggy
    re.compile(
        r'(?:card|a/c)\s*(?:ending|xx)?\s*(?P<acct>\d{4})?'
        r'.*?(?:spent for|transaction of)\s+(?:Rs\.?|INR)\s*(?P<amount>\d+(?:\.\d{1,2})?)'
        r'.*?\bat\s+(?P<merchant>[A-Za-z0-9\s]+?)(?:\s+on|\.|$)',
        re.IGNORECASE
    ),
    # 3. INR 500 spent on your HDFC Card 1234 at Swiggy
    re.compile(
        r'(?:Rs\.?|INR)\s*(?P<amount>\d+(?:\.\d{1,2})?)\s+spent\s+on\s+.*?'
        r'(?:card|a/c)\s*(?:xx)?\s*(?P<acct>\d{4})?'
        r'.*?\bat\s+(?P<merchant>[A-Za-z0-9\s]+?)(?:\s+on|\.|$)',
        re.IGNORECASE
    ),
    # 4. Bank: Transaction of INR 500 successful on card XX1234 at Swiggy
    re.compile(
        r'transaction\s+of\s+(?:Rs\.?|INR)\s*(?P<amount>\d+(?:\.\d{1,2})?)'
        r'.*?(?:card|a/c)\s*(?:xx)?\s*(?P<acct>\d{4})?'
        r'.*?\bat\s+(?P<merchant>[A-Za-z0-9\s]+?)(?:\s+on|\.|$)',
        re.IGNORECASE
    )
]

UPI_PATTERNS = [
    # 1. Sent Rs.500 from HDFC Bank A/c XX1234 to Swiggy via UPI
    # 2. Paid INR 500 to Swiggy (vpa) using UPI on 18-Oct from HDFC A/c XX1234
    re.compile(
        r'(?:sent|paid|debited)\s+(?:Rs\.?|INR)\s*(?P<amount>\d+(?:\.\d{1,2})?)'
        r'.*?\bto\s+(?P<merchant>[A-Za-z0-9\s]+?)'
        r'(?:\s*\(|\s+via|\s+using|\s+from|\s+towards|\s+on|\.|$)',
        re.IGNORECASE
    ),
    # 3. UPI payment of Rs 500 to Swiggy successful from HDFC account ending 1234
    re.compile(
        r'UPI\s+payment\s+of\s+(?:Rs\.?|INR)\s*(?P<amount>\d+(?:\.\d{1,2})?)'
        r'.*?\bto\s+(?P<merchant>[A-Za-z0-9\s]+?)'
        r'(?:\s+successful|\s+from|\.|$)',
        re.IGNORECASE
    )
]

class RegexEngine:
    """High-speed deterministic extraction engine (< 0.1ms latency)"""

    @staticmethod
    def is_rejected(text: str) -> bool:
        for pattern in REJECT_PATTERNS:
            if pattern.search(text):
                return True
        return False

    @staticmethod
    def mask_pii(text: str) -> str:
        text = re.sub(r'\b[6-9]\d{9}\b', '[PHONE_MASKED]', text)
        text = re.sub(r'\b(?:\d{8,12}|\b\d{4}(?=\d{4}))(\d{4})\b', r'XX\1', text)
        return text

    @classmethod
    def resolve_merchant(cls, raw_merchant: str) -> Tuple[str, str]:
        clean = raw_merchant.strip().lower()
        for key, (canonical, cat) in MERCHANT_CATEGORY_MAP.items():
            if key in clean:
                return canonical, cat
        words = clean.split()
        brand = words[0].capitalize() if words else "Unknown"
        return brand, "General"

    @classmethod
    def detect_bank(cls, text: str) -> Optional[str]:
        for bank in KNOWN_BANKS:
            if re.search(r'\b' + re.escape(bank) + r'\b', text, re.IGNORECASE):
                return bank.upper()
        return None

    @classmethod
    def detect_account(cls, text: str) -> Optional[str]:
        m = re.search(r'(?:a/c|card|ending|acct)[\s\w]*(?:xx)?(\d{4})\b', text, re.IGNORECASE)
        if m:
            return f"XX{m.group(1)}"
        return None

    @classmethod
    def parse(cls, text: str) -> Optional[Dict[str, Any]]:
        if cls.is_rejected(text):
            return None

        # Try Card patterns
        for pattern in CARD_PATTERNS:
            match = pattern.search(text)
            if match:
                groups = match.groupdict()
                amount_str = groups.get("amount")
                if amount_str:
                    raw_merchant = groups.get("merchant", "Unknown")
                    merchant, category = cls.resolve_merchant(raw_merchant)
                    acct = groups.get("acct") or cls.detect_account(text)
                    bank = cls.detect_bank(text)
                    return {
                        "amount": float(amount_str),
                        "currency": "INR",
                        "merchant": merchant,
                        "category": category,
                        "transaction_type": "DEBIT",
                        "payment_mode": "CARD",
                        "account_ref": f"XX{acct}" if (acct and not acct.startswith("XX")) else acct,
                        "bank_name": bank,
                        "confidence": 1.0,
                        "parsed_via": "REGEX_DETERMINISTIC"
                    }

        # Try UPI patterns
        for pattern in UPI_PATTERNS:
            match = pattern.search(text)
            if match:
                groups = match.groupdict()
                amount_str = groups.get("amount")
                if amount_str:
                    raw_merchant = groups.get("merchant", "Unknown")
                    merchant, category = cls.resolve_merchant(raw_merchant)
                    acct = cls.detect_account(text)
                    bank = cls.detect_bank(text)
                    return {
                        "amount": float(amount_str),
                        "currency": "INR",
                        "merchant": merchant,
                        "category": category,
                        "transaction_type": "DEBIT",
                        "payment_mode": "UPI",
                        "account_ref": acct,
                        "bank_name": bank,
                        "confidence": 1.0,
                        "parsed_via": "REGEX_DETERMINISTIC"
                    }

        return None

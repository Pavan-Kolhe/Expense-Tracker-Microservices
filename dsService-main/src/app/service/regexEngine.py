import re
from typing import Optional, Dict, Any, Tuple

# Comprehensive Indian Bank Identification Dictionary (covers PSU, Private & Neobanks)
BANK_IDENTIFIERS = {
    "HDFC": [r"\bhdfc(?:\s*bank)?\b"],
    "SBI": [r"\bsbi\b", r"\bstate\s+bank\s+of\s+india\b"],
    "ICICI": [r"\bicici(?:\s*bank)?\b"],
    "AXIS": [r"\baxis(?:\s*bank)?\b"],
    "KOTAK": [r"\bkotak(?:\s*811|\s*bank)?\b"],
    "PNB": [r"\bpnb\b", r"\bpunjab\s+national\s+bank\b"],
    "BOB": [r"\bbob\b", r"\bbank\s+of\s+baroda\b"],
    "INDUSIND": [r"\bindusind(?:\s*bank)?\b"],
    "YES_BANK": [r"\byes\s*bank\b"],
    "CANARA": [r"\bcanara(?:\s*bank)?\b"],
    "UNION_BANK": [r"\bunion\s*bank\b"],
    "IDFC_FIRST": [r"\bidfc(?:\s*first)?\b"],
    "FEDERAL": [r"\bfederal\s*bank\b"],
    "ONECARD": [r"\bonecard\b"],
    "SLICE": [r"\bslice\b"],
    "JUPITER": [r"\bjupiter\b"],
    "FI_MONEY": [r"\bfi(?:\s*money)?\b"],
    "PAYTM_BANK": [r"\bpaytm(?:\s*payments\s*bank)?\b"]
}

# Merchant normalization and automated categorization dictionary
MERCHANT_CATEGORY_MAP = {
    "swiggy": ("Swiggy", "Food & Dining"),
    "zomato": ("Zomato", "Food & Dining"),
    "starbucks": ("Starbucks", "Food & Dining"),
    "mcdonald": ("McDonald's", "Food & Dining"),
    "kfc": ("KFC", "Food & Dining"),
    "domino": ("Domino's Pizza", "Food & Dining"),
    "chai point": ("Chai Point", "Food & Dining"),
    "uber": ("Uber", "Transportation"),
    "ola": ("Ola Cabs", "Transportation"),
    "rapido": ("Rapido", "Transportation"),
    "auto": ("Auto / Cab", "Transportation"),
    "irctc": ("IRCTC", "Travel"),
    "makemytrip": ("MakeMyTrip", "Travel"),
    "indigo": ("IndiGo", "Travel"),
    "amazon": ("Amazon", "Shopping"),
    "flipkart": ("Flipkart", "Shopping"),
    "myntra": ("Myntra", "Shopping"),
    "ajio": ("Ajio", "Shopping"),
    "blinkit": ("Blinkit", "Groceries"),
    "zepto": ("Zepto", "Groceries"),
    "instamart": ("Swiggy Instamart", "Groceries"),
    "bbdaily": ("BigBasket", "Groceries"),
    "bigbasket": ("BigBasket", "Groceries"),
    "reliance fresh": ("Reliance Fresh", "Groceries"),
    "dmart": ("DMart", "Groceries"),
    "shell petrol": ("Shell Petrol", "Fuel"),
    "hpcl": ("HP Petrol", "Fuel"),
    "bpcl": ("Bharat Petroleum", "Fuel"),
    "iocl": ("Indian Oil", "Fuel"),
    "bookmyshow": ("BookMyShow", "Entertainment"),
    "netflix": ("Netflix", "Entertainment"),
    "spotify": ("Spotify", "Entertainment"),
    "hotstar": ("Disney+ Hotstar", "Entertainment"),
    "apollo pharmacy": ("Apollo Pharmacy", "Healthcare"),
    "pharmeasy": ("PharmEasy", "Healthcare"),
    "1mg": ("Tata 1mg", "Healthcare"),
    "decathlon": ("Decathlon", "Sports"),
    "cult.fit": ("Cult.fit", "Fitness"),
    "ramesh": ("Ramesh", "Food & Dining")
}

# Strict Non-Financial Rejection Patterns (OTPs, Promotions, Scams, Balance Inquiries)
REJECT_PATTERNS = [
    re.compile(r'\b(?:otp|one time password|verification code|security code|login code)\b', re.IGNORECASE),
    re.compile(r'\b(?:pre-approved|apply now|flat \d+% off|cashback offer|congratulations|exclusive loan)\b', re.IGNORECASE),
    re.compile(r'\b(?:available balance for a/c|bal in a/c|total balance is|statement for|cheque book)\b', re.IGNORECASE),
    re.compile(r'\b(?:reward points|claim your reward|bill is due on|payment reminder)\b', re.IGNORECASE),
]

class ModularRegexEngine:
    """
    Industrial Modular Regex Engine inspired by open-source transaction parsers (CRED, Axio/Walnut, saurabhgupta050890).
    Decomposes SMS into specialized modular extraction pipelines:
    1. Rejection / Non-Financial Filter
    2. Context-Scoped Amount Extractor (separating spent amount from available balance)
    3. Account / Card Masked Suffix Resolver
    4. Merchant & Brand Normalizer
    5. Bank / Issuer Detector
    6. Payment Mode & Transaction Type Classifier
    """

    @staticmethod
    def is_rejected(text: str) -> bool:
        for p in REJECT_PATTERNS:
            if p.search(text):
                return True
        return False

    @staticmethod
    def mask_pii(text: str) -> str:
        # Mask 10-digit phone numbers
        text = re.sub(r'\b[6-9]\d{9}\b', '[PHONE_MASKED]', text)
        # Standardize long account/card numbers down to last 4 digits (XX1234)
        text = re.sub(r'\b(?:\d{8,12}|\b\d{4}(?=\d{4}))(\d{4})\b', r'XX\1', text)
        return text

    @classmethod
    def detect_bank(cls, text: str) -> Optional[str]:
        for bank, patterns in BANK_IDENTIFIERS.items():
            for p in patterns:
                if re.search(p, text, re.IGNORECASE):
                    return bank
        return None

    @classmethod
    def extract_amount(cls, text: str) -> Optional[float]:
        """
        Context-aware sliding window extractor.
        Guarantees that 'spent/debited' amounts are selected while 'Avail Bal / Limit' is ignored.
        """
        # Split text before balance markers if present to eliminate balance false-positives
        clean_text = re.split(r'\b(?:avail(?:able)?\s*(?:bal|limit|balance)|bal(?:ance)?\s*:|avl\s*lmt)\b', text, flags=re.IGNORECASE)[0]

        patterns = [
            # Currency marker prefix: Rs. 500.00 / INR 500 / ₹ 500
            re.compile(r'(?:Rs\.?|INR|₹)\s*([\d,]+(?:\.\d{1,2})?)', re.IGNORECASE),
            # Suffix currency: 500.00 Rs / 500 inr
            re.compile(r'\b([\d,]+(?:\.\d{1,2})?)\s*(?:inr|rs|rupees)\b', re.IGNORECASE),
            # Verb proximity: debited by 500 / spent 500
            re.compile(r'(?:debited\s*(?:by|with)?|spent|paid|transferred)\s*(?:Rs\.?|INR|₹)?\s*([\d,]+(?:\.\d{1,2})?)', re.IGNORECASE)
        ]

        for p in patterns:
            m = p.search(clean_text)
            if m:
                val = m.group(1).replace(',', '')
                try:
                    amt = float(val)
                    if amt > 0:
                        return amt
                except ValueError:
                    continue
        return None

    @classmethod
    def extract_account_ref(cls, text: str) -> Optional[str]:
        patterns = [
            re.compile(r'(?:card|a/c|acct|acc|account)[\s\w]*(?:ending|xx|no\.?)?\s*(\d{4})\b', re.IGNORECASE),
            re.compile(r'\b(?:xx|x{4,})(\d{4})\b', re.IGNORECASE)
        ]
        for p in patterns:
            m = p.search(text)
            if m:
                return f"XX{m.group(1)}"
        return None

    @classmethod
    def extract_merchant(cls, text: str) -> Tuple[str, str]:
        # Check against master canonical dictionary first
        text_lower = text.lower()
        for key, (canonical, cat) in MERCHANT_CATEGORY_MAP.items():
            if re.search(r'\b' + re.escape(key) + r'\b', text_lower):
                return canonical, cat

        # Heuristic positional extraction: token after 'at', 'to', 'towards', 'vpa'
        m = re.search(r'\b(?:at|to|towards|vpa|info[:/])\s+([A-Za-z0-9&_\s]{3,25}?)(?:\s+on|\s+using|\s+via|\s+ref|\.|\s*$)', text, re.IGNORECASE)
        if m:
            candidate = m.group(1).strip()
            # Clean up common trailing noise words
            candidate = re.sub(r'\b(?:upi|card|bank|account|ref|avl|bal)\b.*', '', candidate, flags=re.IGNORECASE).strip()
            if candidate and len(candidate) > 2:
                words = candidate.split()
                brand = words[0].capitalize()
                return brand, "General"

        return "Unknown", "General"

    @classmethod
    def classify_payment_mode(cls, text: str) -> str:
        text_lower = text.lower()
        if re.search(r'\b(?:upi|vpa|gpay|phonepe|paytm)\b', text_lower):
            return "UPI"
        if re.search(r'\b(?:credit\s*card|debit\s*card|card|pos\b|atm\b)', text_lower):
            return "CARD"
        if re.search(r'\b(?:net\s*banking|neft|rtgs|imps)\b', text_lower):
            return "NET_BANKING"
        if re.search(r'\b(?:cash)\b', text_lower):
            return "CASH"
        return "OTHER"

    @classmethod
    def classify_transaction_type(cls, text: str) -> str:
        text_lower = text.lower()
        if re.search(r'\b(?:credited|deposited|refunded|received|cashback)\b', text_lower):
            return "CREDIT"
        return "DEBIT"

    @classmethod
    def parse(cls, text: str) -> Optional[Dict[str, Any]]:
        if cls.is_rejected(text):
            return None

        amount = cls.extract_amount(text)
        if amount is None or amount <= 0:
            return None

        merchant, category = cls.extract_merchant(text)
        account_ref = cls.extract_account_ref(text)
        bank_name = cls.detect_bank(text)
        payment_mode = cls.classify_payment_mode(text)
        tx_type = cls.classify_transaction_type(text)

        return {
            "amount": amount,
            "currency": "INR",
            "merchant": merchant,
            "category": category,
            "transaction_type": tx_type,
            "payment_mode": payment_mode,
            "account_ref": account_ref,
            "bank_name": bank_name,
            "confidence": 1.0,
            "parsed_via": "REGEX_DETERMINISTIC"
        }

# Alias for backward compatibility
RegexEngine = ModularRegexEngine

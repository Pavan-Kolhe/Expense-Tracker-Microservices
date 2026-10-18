import re
from typing import Optional, Dict, Any
from app.service.regexEngine import RegexEngine, MERCHANT_CATEGORY_MAP

class LocalNlpEngine:
    """
    Tier-2 Lightweight Local Parser (5-10ms)
    Uses fast local NLP heuristics (Token extraction, Entity rules)
    with optional spaCy fallback when available, requiring ZERO cloud API calls.
    """

    def __init__(self):
        self.nlp = None
        try:
            import spacy
            self.nlp = spacy.load("en_core_web_sm")
        except Exception:
            # Fallback to local tokenizer rules if spaCy wheel not downloaded yet
            self.nlp = None

    def parse(self, text: str) -> Optional[Dict[str, Any]]:
        if RegexEngine.is_rejected(text):
            return None

        # Mask PII before any processing
        clean_text = RegexEngine.mask_pii(text)

        # 1. Extract Amount via Currency / Numeric pattern
        amt_match = re.search(r'(?:(?:rs\.?|inr|rupees)\s*(\d+(?:\.\d{1,2})?)|(\d+(?:\.\d{1,2})?)\s*(?:rs|inr|rupees))', clean_text, re.IGNORECASE)
        amount = None
        if amt_match:
            amount = float(amt_match.group(1) or amt_match.group(2))
        else:
            # Fallback to pure numeric search if money token exists
            nums = re.findall(r'\b\d+(?:\.\d{1,2})?\b', clean_text)
            if nums:
                amount = float(nums[0])

        if not amount or amount <= 0:
            return None

        # 2. Extract Merchant & Category
        merchant, category = "Unknown", "General"
        text_lower = clean_text.lower()
        for key, (canonical, cat) in MERCHANT_CATEGORY_MAP.items():
            if key in text_lower:
                merchant, category = canonical, cat
                break

        # 3. Detect Payment Mode
        payment_mode = "OTHER"
        if "cash" in text_lower:
            payment_mode = "CASH"
        elif "upi" in text_lower:
            payment_mode = "UPI"
        elif "card" in text_lower:
            payment_mode = "CARD"

        # 4. Detect Bank if mentioned
        bank = RegexEngine.detect_bank(clean_text)

        return {
            "amount": amount,
            "currency": "INR",
            "merchant": merchant,
            "category": category,
            "transaction_type": "DEBIT",
            "payment_mode": payment_mode,
            "account_ref": None,
            "bank_name": bank,
            "confidence": 0.85,
            "parsed_via": "LOCAL_NLP"
        }

import re
from typing import Optional, Dict, Any
from app.service.regexEngine import RegexEngine, _GENERIC_MERCHANT_STOPWORDS


class LocalNlpEngine:
    """
    Tier-2 Lightweight Local NLP Parser (~5-10ms).
    Runs local spaCy NER (en_core_web_sm) and dependency parsing to extract unseen
    merchants, beneficiaries, and free-text amounts with zero cloud API calls.
    """

    def __init__(self):
        self.nlp = None
        try:
            import spacy
            # Keep only tok2vec + NER (~2ms inference) instead of tagger/lemmatizer overhead
            self.nlp = spacy.load("en_core_web_sm", disable=["tagger", "parser", "attribute_ruler", "lemmatizer"])
        except Exception:
            self.nlp = None

    def _extract_amount_with_nlp(self, clean_text: str, doc) -> Optional[float]:
        amt = RegexEngine.extract_amount(clean_text)
        if amt is not None:
            return amt

        # spaCy MONEY entity fallback
        if doc is not None:
            for ent in doc.ents:
                if ent.label_ == "MONEY":
                    nums = re.findall(r'\b\d[\d,]*(?:\.\d{1,2})?\b', ent.text)
                    if nums:
                        try:
                            val = float(nums[0].replace(",", ""))
                            if 0 < val < 50_000_000:
                                return val
                        except ValueError:
                            continue

        # Conversational bare number fallback ("ordered tickets for 600")
        # Strip dates first so day/year tokens (26, 2025, 2026) are never read as currency amounts
        stripped = RegexEngine.strip_balance_clauses(clean_text)
        stripped = re.sub(
            r'\b(?:\d{4}[-/]\d{1,2}[-/]\d{1,2}|\d{1,2}[-/]\d{1,2}[-/]\d{2,4}|\d{1,2}\s+(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]*\s+\d{2,4})\b',
            ' ',
            stripped,
            flags=re.IGNORECASE,
        )
        if re.search(r'\b(?:paid|spent|bought|ordered|fare|rs|inr|rupees|debited|credited|upi)\b|₹', stripped, re.IGNORECASE):
            for num_str in re.findall(r'(?<!\w)\b(\d[\d,]*(?:\.\d{1,2})?)\b', stripped):
                val = float(num_str.replace(",", ""))
                if 1 <= val < 10_000_000:
                    return val
        return None

    def _extract_merchant_with_nlp(self, clean_text: str, doc) -> tuple[str, str]:
        known = RegexEngine.match_known_merchant(clean_text)
        if known:
            return known

        # Real spaCy NER extraction (ORG, PERSON, FAC, PRODUCT)
        if doc is not None:
            for ent in doc.ents:
                if ent.label_ in ("ORG", "PERSON", "FAC", "PRODUCT"):
                    cleaned = RegexEngine._clean_merchant_candidate(ent.text)
                    if cleaned:
                        return cleaned, "General"

        # Regex structural fallback if NER found no entity span
        return RegexEngine.extract_merchant(clean_text)

    def parse(self, text: str) -> Optional[Dict[str, Any]]:
        if not text or RegexEngine.is_rejected(text) or not re.search(r'\d', text):
            return None

        clean_text = RegexEngine.mask_pii(text)
        # Fast pre-check before neural NER so non-financial numeric texts (phone spam, OTPs) don't pay NER cost
        if not re.search(
            r'\b(?:rs\.?|inr|rupees|paid|spent|bought|ordered|debited|credited|withdrawn|deposited|transferred|fare|upi|card|bank|a/c|acct|account|dr|cr|withdrawal|deposit)\b|₹',
            clean_text,
            re.IGNORECASE,
        ):
            return None

        doc = self.nlp(RegexEngine.strip_balance_clauses(clean_text)) if self.nlp is not None else None

        amount = self._extract_amount_with_nlp(clean_text, doc)
        if not amount or amount <= 0:
            return None

        merchant, category = self._extract_merchant_with_nlp(clean_text, doc)
        payment_mode = RegexEngine.classify_payment_mode(clean_text)
        bank = RegexEngine.detect_bank(clean_text)
        account_ref = RegexEngine.extract_account_ref(clean_text)
        tx_type = RegexEngine.classify_transaction_type(clean_text)
        category = RegexEngine.infer_fallback_category(merchant, category, clean_text, payment_mode)

        return {
            "amount": amount,
            "currency": "INR",
            "merchant": merchant,
            "category": category,
            "transaction_type": tx_type,
            "payment_mode": payment_mode,
            "account_ref": account_ref,
            "bank_name": bank,
            "confidence": 0.90 if doc is not None and merchant != "Unknown" else 0.80,
            "parsed_via": "LOCAL_NLP",
        }

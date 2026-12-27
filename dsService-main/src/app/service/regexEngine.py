import re
from typing import Optional, Dict, Any, Tuple

# Comprehensive Indian Bank Identification Dictionary (PSU, Private, Foreign & Neobanks)
BANK_IDENTIFIERS = {
    "HDFC": [r"\bhdfc(?:\s*bank)?\b"],
    "SBI": [r"\bsbi\b", r"\bstate\s+bank\s+of\s+india\b"],
    "ICICI": [r"\bicici(?:\s*bank)?\b"],
    "AXIS": [r"\baxis(?:\s*bank)?\b"],
    "KOTAK": [r"\bkotak(?:\s*811|\s*mahindra|\s*bank)?\b"],
    "PNB": [r"\bpnb\b", r"\bpunjab\s+national\s+bank\b"],
    "BOB": [r"\bbob\b", r"\bbank\s+of\s+baroda\b"],
    "INDUSIND": [r"\bindusind(?:\s*bank)?\b"],
    "YES_BANK": [r"\byes\s*bank\b"],
    "CANARA": [r"\bcanara(?:\s*bank)?\b"],
    "UNION_BANK": [r"\bunion\s*bank\b"],
    "IDFC_FIRST": [r"\bidfc(?:\s*first(?:\s*bank)?)?\b"],
    "FEDERAL": [r"\bfederal\s*bank\b"],
    "RBL": [r"\brbl(?:\s*bank)?\b"],
    "AU_BANK": [r"\bau\s*(?:small\s*finance\s*)?bank\b"],
    "CITI": [r"\bciti(?:\s*bank)?\b"],
    "IDBI": [r"\bidbi(?:\s*bank)?\b"],
    "HSBC": [r"\bhsbc\b"],
    "SCB": [r"\bstandard\s+chartered\b"],
    "BANDHAN": [r"\bbandhan\s*bank\b"],
    "SIB": [r"\bsouth\s+indian\s*bank\b"],
    "KVB": [r"\bkarur\s+vysya\b"],
    "BAJAJ": [r"\bbajaj\s*(?:finance|finserv)\b"],
    "AMEX": [r"\bamex\b", r"\bamerican\s+express\b"],
    "ONECARD": [r"\bonecard\b"],
    "SLICE": [r"\bslice\b"],
    "JUPITER": [r"\bjupiter\b"],
    "FI_MONEY": [r"\bfi(?:\s*money)?\b"],
    "PAYTM_BANK": [r"\bpaytm\s*payments\s*bank\b"],
}

# Merchant normalization and automated categorization dictionary (checked longest-key-first)
MERCHANT_CATEGORY_MAP = {
    "swiggy instamart": ("Swiggy Instamart", "Groceries"),
    "swiggy": ("Swiggy", "Food & Dining"),
    "zomato": ("Zomato", "Food & Dining"),
    "starbucks": ("Starbucks", "Food & Dining"),
    "mcdonald": ("McDonald's", "Food & Dining"),
    "kfc": ("KFC", "Food & Dining"),
    "domino": ("Domino's Pizza", "Food & Dining"),
    "burger king": ("Burger King", "Food & Dining"),
    "pizza hut": ("Pizza Hut", "Food & Dining"),
    "chai point": ("Chai Point", "Food & Dining"),
    "chaayos": ("Chaayos", "Food & Dining"),
    "haldiram": ("Haldiram's", "Food & Dining"),
    "uber": ("Uber", "Transportation"),
    "ola": ("Ola Cabs", "Transportation"),
    "rapido": ("Rapido", "Transportation"),
    "auto": ("Auto", "Transportation"),
    "fastag": ("FASTag", "Transportation"),
    "irctc": ("IRCTC", "Travel"),
    "makemytrip": ("MakeMyTrip", "Travel"),
    "goibibo": ("Goibibo", "Travel"),
    "cleartrip": ("Cleartrip", "Travel"),
    "redbus": ("redBus", "Travel"),
    "indigo": ("IndiGo", "Travel"),
    "air india": ("Air India", "Travel"),
    "vistara": ("Vistara", "Travel"),
    "amazon prime": ("Amazon Prime", "Entertainment"),
    "amazon": ("Amazon", "Shopping"),
    "flipkart": ("Flipkart", "Shopping"),
    "myntra": ("Myntra", "Shopping"),
    "ajio": ("Ajio", "Shopping"),
    "meesho": ("Meesho", "Shopping"),
    "shopsy": ("Shopsy", "Shopping"),
    "tata cliq": ("Tata Cliq", "Shopping"),
    "tatacliq": ("Tata Cliq", "Shopping"),
    "nykaa": ("Nykaa", "Shopping"),
    "croma": ("Croma", "Shopping"),
    "westside": ("Westside", "Shopping"),
    "ikea": ("IKEA", "Shopping"),
    "lenskart": ("Lenskart", "Shopping"),
    "blinkit": ("Blinkit", "Groceries"),
    "zepto": ("Zepto", "Groceries"),
    "instamart": ("Instamart", "Groceries"),
    "bbdaily": ("BigBasket", "Groceries"),
    "bigbasket": ("BigBasket", "Groceries"),
    "jiomart": ("JioMart", "Groceries"),
    "reliance fresh": ("Reliance Fresh", "Groceries"),
    "dmart": ("DMart", "Groceries"),
    "shell petrol": ("Shell Petrol", "Fuel"),
    "hindustan petroleum": ("Hindustan Petroleum", "Fuel"),
    "hpcl": ("HP Petrol", "Fuel"),
    "bpcl": ("Bharat Petroleum", "Fuel"),
    "iocl": ("Indian Oil", "Fuel"),
    "jio-bp": ("Jio-bp", "Fuel"),
    "bookmyshow": ("BookMyShow", "Entertainment"),
    "netflix": ("Netflix", "Entertainment"),
    "spotify": ("Spotify", "Entertainment"),
    "hotstar": ("Disney+ Hotstar", "Entertainment"),
    "sony liv": ("Sony LIV", "Entertainment"),
    "sonyliv": ("Sony LIV", "Entertainment"),
    "youtube": ("YouTube", "Entertainment"),
    "apollo pharmacy": ("Apollo Pharmacy", "Healthcare"),
    "pharmeasy": ("PharmEasy", "Healthcare"),
    "netmeds": ("Netmeds", "Healthcare"),
    "1mg": ("Tata 1mg", "Healthcare"),
    "practo": ("Practo", "Healthcare"),
    "decathlon": ("Decathlon", "Sports"),
    "cult.fit": ("Cult.fit", "Fitness"),
    "angel one": ("Angel One", "Investment"),
    "angelone": ("Angel One", "Investment"),
    "zerodha": ("Zerodha", "Investment"),
    "groww": ("Groww", "Investment"),
    "upstox": ("Upstox", "Investment"),
    "paytm money": ("Paytm Money", "Investment"),
    "policybazaar": ("PolicyBazaar", "Insurance"),
    "tata aig": ("Tata AIG", "Insurance"),
    "navi finserv": ("Navi Finserv", "EMI"),
    "lic housing": ("LIC Housing Finance", "EMI"),
    "adani electricity": ("Adani Electricity", "Utilities"),
    "msedcl": ("MSEDCL", "Utilities"),
    "bescom": ("BESCOM", "Utilities"),
    "nobroker": ("NoBroker", "Rent"),
    "airtel": ("Airtel", "Utilities"),
    "jio": ("Jio", "Utilities"),
    "hathway": ("Hathway", "Utilities"),
}

_SORTED_MERCHANT_KEYS = sorted(MERCHANT_CATEGORY_MAP.items(), key=lambda kv: -len(kv[0]))
_MERCHANT_REGEXES = [
    (re.compile(r'\b' + re.escape(k) + r'\b', re.IGNORECASE), canonical, cat)
    for k, (canonical, cat) in _SORTED_MERCHANT_KEYS
]

# Non-financial rejection patterns (OTPs, promos, balance-only alerts, failed/future mandates)
REJECT_PATTERNS = [
    re.compile(r'\b(?:[a-z]*otp|one[\s-]*time[\s-]*password|verification\s+code|security\s+code|login\s+code|secret\s+code|auth(?:orization)?\s+code|confirmation\s+code)\b', re.IGNORECASE),
    re.compile(r'\b(?:do\s+not\s+share\s+(?:this\s+)?otp|valid\s+for\s+\[?\d+\s*(?:m\b|min|mins|sec|hr|hour))\b', re.IGNORECASE),
    re.compile(r'\b(?:pre-approved|apply\s+now|flat\s+\d+%\s*off|cashback\s+offer|win\s+cashback|win\s+cash|congratulations|congrats!?|exclusive\s+(?:loan|offer)|download\s+the\s+new|claim\s+your\s+free|calls?\s+cost)\b', re.IGNORECASE),
    re.compile(r'\b(?:statement\s+for|cheque\s+book\s+dispatch|keep\s+your\s+account\s+safe|credit\s+score|kyc\s+(?:pending|update|expired))\b', re.IGNORECASE),
    re.compile(r'\b(?:reward\s+points|claim\s+your\s+reward|bill\s+(?:of\s+.*?)?is\s+due\s+on|payment\s+reminder|minimum\s+amount\s+due)\b', re.IGNORECASE),
    re.compile(r'\b(?:is\s+due\s+by\s+\S+\s+and\s+will\s+be\s+debited|transaction\s+(?:failed|declined|unsuccessful)|could\s+not\s+be\s+processed|insufficient\s+(?:balance|funds))\b', re.IGNORECASE),
]

# Balance-only patterns (rejected ONLY when no completed debit/credit transaction verb is present)
_BALANCE_ONLY_PATTERNS = [
    re.compile(r'\b(?:available\s+balance\s+for\s+a/c|bal\s+in\s+a/c|total\s+balance\s+is|account\s+balance\s+for\s+a/c\s+\S+\s+is\b)\b', re.IGNORECASE),
]

_COMPLETED_TXN_VERB = re.compile(
    r'\b(?:debited|credited|spent|paid|withdrawn|deposited|transferred|deducted)\b',
    re.IGNORECASE,
)

_GENERIC_MERCHANT_STOPWORDS = frozenset({
    "your", "a/c", "ac", "acct", "account", "bank", "upi", "card", "debit", "credit",
    "rs", "inr", "date", "ist", "auto-debit", "nach", "mandate", "loan", "emi", "ref",
    "hdfc", "icici", "sbi", "axis", "kotak", "pnb", "bob", "rbl", "citi", "idbi",
    "indusind", "idfc", "canara", "federal", "hsbc", "yes", "union", "au",
    "order", "payment", "share", "netbank", "mumbai", "bangalore", "delhi",
})


class ModularRegexEngine:
    """
    Two-tier Indian banking SMS & conversational transaction parser (Tier 1: Regex fast path).
    Handles bank alerts, statement rows, UPI VPA/slash formats, balance disambiguation, and PII masking.
    """

    @staticmethod
    def is_rejected(text: str) -> bool:
        for p in REJECT_PATTERNS:
            if p.search(text):
                return True
        if not _COMPLETED_TXN_VERB.search(text):
            for p in _BALANCE_ONLY_PATTERNS:
                if p.search(text):
                    return True
        return False

    @staticmethod
    def mask_pii(text: str) -> str:
        # Mask 10-digit Indian mobile numbers
        text = re.sub(r'\b[6-9]\d{9}\b', '[PHONE_MASKED]', text)
        # Truncate long account/card numbers down to masked last 4 digits (XX1234)
        text = re.sub(r'\b(?:\d{8,12}|\d{4}[\s-]\d{4}[\s-]\d{4}[\s-])(\d{4})\b', r'XX\1', text)
        return text

    @staticmethod
    def strip_balance_clauses(text: str) -> str:
        """Removes trailing available balance / credit limit clauses to avoid false amount matches."""
        return re.split(
            r'(?:\.\s*The\s+)?\b(?:avail(?:able)?\s*(?:credit\s*)?(?:bal(?:ance)?|lmt|limit)|'
            r'avl\.?\s*(?:credit\s*)?(?:bal|lmt|limit)|'
            r'(?:total|current|closing)?\s*bal(?:ance)?\s*(?::|-|\bis\b)|credit\s+limit)\b',
            text,
            maxsplit=1,
            flags=re.IGNORECASE,
        )[0]

    @classmethod
    def detect_bank(cls, text: str) -> Optional[str]:
        for bank, patterns in BANK_IDENTIFIERS.items():
            for p in patterns:
                if re.search(p, text, re.IGNORECASE):
                    return bank
        return None

    @classmethod
    def extract_amount(cls, text: str) -> Optional[float]:
        """Extracts transaction spend/credit amount while ignoring running balances and reference IDs."""
        clean_text = cls.strip_balance_clauses(text)

        patterns = [
            # CSV Debit/Credit column row: ..., "desc", 33392.65, , 542911.84  OR  ..., "desc", , 33392.65, 542911.84
            re.compile(r',\s*"[^"]+"\s*,\s*([\d,]+(?:\.\d{1,2})?)\s*,\s*,\s*[\d,]+'),
            re.compile(r',\s*"[^"]+"\s*,\s*,\s*([\d,]+(?:\.\d{1,2})?)\s*,\s*[\d,]+'),
            # Statement explicit withdrawal/deposit columns
            re.compile(r'(?:Withdrawal|Deposit)\s*:\s*([\d,]+(?:\.\d{1,2})?)', re.IGNORECASE),
            # Currency marker prefix: Rs. 500.00 / INR42.97 / ₹1,251.00
            re.compile(r'(?:Rs\.?|INR|₹)\s*([\d,]+(?:\.\d{1,2})?)', re.IGNORECASE),
            # Amount followed by Dr/Cr in bank statement lines: 2,149.11 Dr
            re.compile(r'\b([\d,]+(?:\.\d{1,2})?)\s*(?:Dr|Cr)\b', re.IGNORECASE),
            # Comma statement with trailing amount + balance: , 22654.00, 195230.92$
            re.compile(r',\s*([\d,]+\.\d{2})\s*,\s*[\d,]+\.\d{2}\s*$'),
            # Trailing signed bank ledger value: -83.47, +120, -24,388
            re.compile(r'(?:^|\s)[+-]([\d,]+(?:\.\d{1,2})?)\s*$'),
            # CSV signed ledger value: , -231.57,
            re.compile(r',\s*-([\d,]+(?:\.\d{1,2})?)\s*,'),
            # Suffix currency: 500.00 Rs / 500 inr / 500 rupees
            re.compile(r'\b([\d,]+(?:\.\d{1,2})?)\s*(?:inr|rs\.?|rupees)\b', re.IGNORECASE),
            # Verb proximity: debited by 500 / spent 500
            re.compile(r'(?:debited\s*(?:by|with|for)?|credited\s*(?:by|with)?|spent|paid|transferred|cost)\s*(?:Rs\.?|INR|₹)?\s*([\d,]+(?:\.\d{1,2})?)', re.IGNORECASE),
        ]

        for p in patterns:
            m = p.search(clean_text)
            if m:
                val = m.group(1).replace(',', '')
                try:
                    amt = float(val)
                    if 0 < amt < 50_000_000:
                        return amt
                except ValueError:
                    continue
        return None

    @classmethod
    def extract_account_ref(cls, text: str) -> Optional[str]:
        patterns = [
            re.compile(r'(?:credit\s*card|debit\s*card|card|cc|dc|a/c|acct|acc|account)[\s\w:.-]{0,20}?(?:ending(?:\s+with)?|xx+|x+|\*+|no\.?)?\s*(?:xx+|x+|\*+)?(\d{3,4})\b', re.IGNORECASE),
            re.compile(r'\b(?:[xX*]{2,})(\d{3,4})\b'),
        ]
        for p in patterns:
            m = p.search(text)
            if m:
                return f"XX{m.group(1)}"
        return None

    @classmethod
    def match_known_merchant(cls, text: str) -> Optional[Tuple[str, str]]:
        for pat, canonical, cat in _MERCHANT_REGEXES:
            if pat.search(text):
                return canonical, cat
        return None

    @classmethod
    def _clean_merchant_candidate(cls, candidate: str) -> Optional[str]:
        candidate = re.sub(r'^(?:IND\*|INB/|UPI[-/]|EBA\*|BIL\*)', '', candidate, flags=re.IGNORECASE)
        candidate = re.sub(r'\b(?:upi|card|bank|account|acct|a/c|ref|avl|bal|on|using|via|limited|ltd|pvt)\b.*', '', candidate, flags=re.IGNORECASE).strip(" .-*:/-")
        words = [w for w in candidate.split() if len(w) > 1 or w.isalpha()]
        if not words:
            return None
        joined = " ".join(words[:3])
        if joined.lower() in _GENERIC_MERCHANT_STOPWORDS or words[0].lower() in _GENERIC_MERCHANT_STOPWORDS:
            return None
        if joined.isdigit() or len(joined) < 2:
            return None
        return " ".join(w.capitalize() if not w.isupper() or len(w) > 4 else w for w in words[:3])

    @classmethod
    def extract_merchant(cls, text: str) -> Tuple[str, str]:
        known = cls.match_known_merchant(text)
        if known:
            return known

        # 1. ICICI semicolon payee pattern: "; Hotel Dhana Shr credited."
        m = re.search(r';\s*([A-Za-z][A-Za-z0-9\s.&*-]{1,35}?)\s+credited\b', text, re.IGNORECASE)
        if m:
            cleaned = cls._clean_merchant_candidate(m.group(1))
            if cleaned:
                return cleaned, "General"

        # 2. Structured UPI/IMPS/NEFT/POS/CLG bank statement narrations
        structured_patterns = [
            re.compile(r'\b(?:UPI|IMPS|NEFT)/(?:DR/|CR/|P2M/|P2A/)?[A-Z0-9]+/([A-Za-z][A-Za-z0-9\s.&*-]{1,35}?)(?:/|$)', re.IGNORECASE),
            re.compile(r'\b(?:NEFT|RTGS|IMPS)\s*(?:DR|CR)\s*-[A-Z0-9]+-([A-Za-z][A-Za-z0-9\s.&*-]{2,40}?)(?:-|$)', re.IGNORECASE),
            re.compile(r'\bUPI-([A-Za-z][A-Za-z0-9\s.&*-]{2,35}?)-[a-z0-9._-]+@', re.IGNORECASE),
            re.compile(r'\bPOS/([A-Za-z][A-Za-z0-9\s.&*-]{2,35}?)(?:/|$)', re.IGNORECASE),
            re.compile(r'\bCLG/\d+/([A-Za-z][A-Za-z0-9\s.&*-]{2,35}?)(?:\s+[-+]?\d|/|$)', re.IGNORECASE),
        ]
        for pat in structured_patterns:
            m = pat.search(text)
            if m:
                raw_part = m.group(1).strip()
                if raw_part.upper() not in ("ORDER", "PAYMENT", "SHARE", "TRANSFER", "UPI"):
                    cleaned = cls._clean_merchant_candidate(raw_part)
                    if cleaned:
                        return cleaned, "General"

        # 3. Prepositional merchant / counterparty phrases (skipping bank/a/c stopwords)
        prep_patterns = [
            re.compile(r'\btowards\s+(?:NACH\s+mandate\s+of|UPI\s+payment\s+to)\s+([A-Za-z0-9][A-Za-z0-9&.*_\s-]{1,35}?)(?=\s+(?:on|using|via|ref|avl|bal)\b|[.,;]|\s*$)', re.IGNORECASE),
            re.compile(r'\b(?:at|towards|credited\s+by|received\s+from|paid\s+to|spent\s+at)\s+([A-Za-z0-9][A-Za-z0-9&.*_\s-]{1,35}?)(?=\s+(?:on|using|via|for|from|in|ref|upi|avl|bal|through|is|was)\b|[.,;(]|\s*$)', re.IGNORECASE),
            re.compile(r'\b(?:to|by)\s+(?:VPA\s+)?([A-Za-z][A-Za-z0-9&.*_\s-]{1,35}?)(?=\s+(?:on|using|via|for|from|in|ref|upi|avl|bal|through)\b|[.,;(]|\s*$)', re.IGNORECASE),
        ]
        for pat in prep_patterns:
            for m in pat.finditer(text):
                cleaned = cls._clean_merchant_candidate(m.group(1))
                if cleaned:
                    return cleaned, "General"

        # 4. UPI VPA handle fallback (e.g., bharatpe098@yesbankltd -> Bharatpe, priya13@apl -> Priya)
        m = re.search(r'\b([A-Za-z][A-Za-z._-]{2,24})\d*@[A-Za-z]{2,15}\b', text)
        if m:
            handle = re.sub(r'[._-]+', ' ', m.group(1)).strip()
            known_vpa = cls.match_known_merchant(handle)
            if known_vpa:
                return known_vpa
            cleaned = cls._clean_merchant_candidate(handle)
            if cleaned:
                return cleaned, "General"

        return "Unknown", "General"

    @classmethod
    def classify_payment_mode(cls, text: str) -> str:
        text_lower = text.lower()
        if re.search(r'\b(?:upi|vpa|gpay|google\s*pay|phonepe|paytm|bhim)\b', text_lower) or "@" in text_lower:
            return "UPI"
        if re.search(r'\b(?:credit\s*card|debit\s*card|card|\bcc\b|\bdc\b|\bpos\b|\batm\b)', text_lower):
            return "CARD"
        if re.search(r'\b(?:net\s*banking|neft|rtgs|imps|nach)\b', text_lower):
            return "NET_BANKING"
        if re.search(r'\bcash\b', text_lower):
            return "CASH"
        return "OTHER"

    @classmethod
    def classify_transaction_type(cls, text: str) -> str:
        text_lower = text.lower()
        # Explicit credit to the user's own account/card (evaluated BEFORE generic payee 'credited')
        if re.search(
            r'\b(?:credited\s+(?:to|in)\s+(?:your\s+|[\w\s]{0,18}\s+)?(?:a/?c|acct|acc|account|bank|card)|'
            r'has\s+been\s+credited|account\s+[\w*]+\s+(?:is|was)?\s*credited|'
            r'received\s+in\s+(?:your\s+)?(?:a/?c|acct|account)|deposited\s+(?:in|to)|'
            r'salary\s+(?:of|credited)|refund(?:ed)?\s+(?:to|in|received)|reversal|cashback\s+credited|'
            r'transferred\s+to\s+(?:your\s+)?a/?c)\b',
            text_lower,
        ) or re.search(
            r'(?:,\s*"[^"]+"\s*,\s*,\s*[\d,.]+\s*,|Deposit\s*:\s*[\d,.]+|[\d,]+(?:\.\d{1,2})?\s*Cr\b|/CR/|\b(?:NEFT|RTGS|IMPS)\s+CR-|\s\+[\d,.]+\s*$)',
            text,
            re.IGNORECASE,
        ):
            if not re.search(r'\b(?:debited|withdrawn|spent|deducted)\b', text_lower):
                return "CREDIT"
            if re.search(r'\b(?:reversal|refund)\b', text_lower):
                return "CREDIT"

        if re.search(
            r'\b(?:debited|withdrawn|withdrawal|spent|deducted|paid|purchase\s+of|charged|transferred\s+from|auto-debit|nach\s+mandate)\b',
            text_lower,
        ) or re.search(
            r'(?:,\s*"[^"]+"\s*,\s*[\d,.]+\s*,\s*,|Withdrawal\s*:\s*[\d,.]+|[\d,]+(?:\.\d{1,2})?\s*Dr\b|/DR/|\b(?:NEFT|RTGS|IMPS)\s+DR-|\s-[\d,.]+\s*$)',
            text,
            re.IGNORECASE,
        ):
            return "DEBIT"

        if re.search(r'\b(?:credited|deposited|refunded|refund|received|cashback|salary)\b', text_lower):
            return "CREDIT"

        return "DEBIT"

    @classmethod
    def infer_fallback_category(cls, merchant: str, category: str, text: str, payment_mode: str) -> str:
        if category != "General":
            return category
        tl = text.lower()
        if re.search(r'\b(?:salary|payroll)\b', tl):
            return "Salary"
        if re.search(r'\b(?:emi|nach\s+mandate|loan)\b', tl):
            return "EMI"
        if re.search(r'\b(?:refund|reversal)\b', tl):
            return "Refund"
        if re.search(r'\b(?:rent|maintenance)\b', tl):
            return "Rent"
        if re.search(r'\b(?:electricity|water|broadband|recharge|bill)\b', tl):
            return "Utilities"
        if payment_mode == "CASH" or re.search(r'\b(?:chai|coffee|lunch|dinner|breakfast|cafe|restaurant|hotel)\b', tl):
            return "Food & Dining"
        if re.search(r'\b(?:medicines?|pharmacy|hospital|clinic)\b', tl):
            return "Healthcare"
        return "General"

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
        category = cls.infer_fallback_category(merchant, category, text, payment_mode)

        return {
            "amount": amount,
            "currency": "INR",
            "merchant": merchant,
            "category": category,
            "transaction_type": tx_type,
            "payment_mode": payment_mode,
            "account_ref": account_ref,
            "bank_name": bank_name,
            "confidence": 1.0 if merchant != "Unknown" else 0.75,
            "parsed_via": "REGEX_DETERMINISTIC",
        }


# Alias for backward compatibility
RegexEngine = ModularRegexEngine

from app.service.regexEngine import RegexEngine
from app.service.localNlpEngine import LocalNlpEngine
from app.service.Expense import Expense
from typing import Optional, Dict, Any

class MessageService:
    """
    Production-grade hybrid transaction extraction pipeline.
    Tier 1: Sub-millisecond Regex Engine (< 0.1ms, $0)
    Tier 2: Local Offline NLP Engine (~5ms, $0)
    """

    def __init__(self):
        self.regex_engine = RegexEngine()
        self.nlp_engine = LocalNlpEngine()

    def process_message(self, message: str) -> Optional[Dict[str, Any]]:
        if not message or not isinstance(message, str):
            return None

        # Tier 1: Deterministic Regex Fast-Path (covers standard bank SMS)
        result = self.regex_engine.parse(message)
        if result is not None:
            return Expense(**result).serialize()

        # Tier 2: Local Offline NLP Engine (covers casual/unmatched text)
        result = self.nlp_engine.parse(message)
        if result is not None:
            return Expense(**result).serialize()

        # If rejected (OTP / spam / promo / balance inquiry) or unparseable
        return None
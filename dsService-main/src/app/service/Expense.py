from typing import Optional
from pydantic import BaseModel, Field

class Expense(BaseModel):
    """Production-grade financial transaction entity"""
    amount: float = Field(..., description="Transaction amount")
    currency: str = Field(default="INR", description="ISO 4217 Currency code")
    merchant: str = Field(default="Unknown", description="Canonical merchant name")
    category: str = Field(default="General", description="Expense category")
    transaction_type: str = Field(default="DEBIT", description="DEBIT, CREDIT, or TRANSFER")
    payment_mode: Optional[str] = Field(default="OTHER", description="UPI, CARD, CASH, NET_BANKING")
    account_ref: Optional[str] = Field(default=None, description="Masked account reference (e.g. XX1234)")
    bank_name: Optional[str] = Field(default=None, description="Bank or Provider name")
    confidence: float = Field(default=1.0, description="Confidence score between 0.0 and 1.0")
    parsed_via: str = Field(default="REGEX_DETERMINISTIC", description="REGEX_DETERMINISTIC or LOCAL_NLP")

    def serialize(self):
        return {
            "amount": self.amount,
            "currency": self.currency,
            "merchant": self.merchant,
            "category": self.category,
            "transaction_type": self.transaction_type,
            "payment_mode": self.payment_mode,
            "account_ref": self.account_ref,
            "bank_name": self.bank_name,
            "confidence": self.confidence,
            "parsed_via": self.parsed_via
        }
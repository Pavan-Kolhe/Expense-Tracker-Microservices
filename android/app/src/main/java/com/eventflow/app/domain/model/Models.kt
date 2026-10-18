package com.eventflow.app.domain.model

import java.util.UUID

enum class TransactionType {
    DEBIT,
    CREDIT,
    UNKNOWN
}

enum class SyncStatus {
    PENDING,
    SYNCED,
    FAILED
}

data class ExpenseItem(
    val id: Long = 0,
    val eventId: String = UUID.randomUUID().toString(),
    val amount: Double,
    val currency: String = "INR",
    val merchant: String,
    val category: String,
    val transactionType: TransactionType,
    val paymentMode: String,
    val bankName: String,
    val accountRef: String,
    val timestamp: Long = System.currentTimeMillis(),
    val syncStatus: SyncStatus = SyncStatus.PENDING,
    val rawSmsExcerpt: String? = null
)

data class ParsedSmsResult(
    val isFinancial: Boolean,
    val amount: Double? = null,
    val currency: String = "INR",
    val merchant: String? = null,
    val category: String = "General",
    val transactionType: TransactionType = TransactionType.DEBIT,
    val paymentMode: String = "UPI",
    val bankName: String = "Bank",
    val accountRef: String = "XX****",
    val rejectReason: String? = null,
    val rawMaskedText: String = ""
)

data class UserSession(
    val token: String? = null,
    val username: String? = null,
    val userId: String? = null,
    val gatewayUrl: String = "http://10.0.2.2:8000"
) {
    val isAuthenticated: Boolean get() = !token.isNullOrBlank()
}

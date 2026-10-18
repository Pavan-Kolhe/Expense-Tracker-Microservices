package com.eventflow.app.data.local

import androidx.room.Entity
import androidx.room.Index
import androidx.room.PrimaryKey
import com.eventflow.app.domain.model.ExpenseItem
import com.eventflow.app.domain.model.SyncStatus
import com.eventflow.app.domain.model.TransactionType

@Entity(
    tableName = "expenses",
    indices = [Index(value = ["eventId"], unique = true)]
)
data class ExpenseEntity(
    @PrimaryKey(autoGenerate = true)
    val id: Long = 0,
    val eventId: String,
    val amount: Double,
    val currency: String = "INR",
    val merchant: String,
    val category: String,
    val transactionType: String,
    val paymentMode: String,
    val bankName: String,
    val accountRef: String,
    val timestamp: Long,
    val syncStatus: String,
    val rawExcerpt: String?
) {
    fun toDomainModel(): ExpenseItem {
        return ExpenseItem(
            id = id,
            eventId = eventId,
            amount = amount,
            currency = currency,
            merchant = merchant,
            category = category,
            transactionType = when (transactionType.uppercase()) {
                "CREDIT" -> TransactionType.CREDIT
                "DEBIT" -> TransactionType.DEBIT
                else -> TransactionType.UNKNOWN
            },
            paymentMode = paymentMode,
            bankName = bankName,
            accountRef = accountRef,
            timestamp = timestamp,
            syncStatus = when (syncStatus) {
                "SYNCED" -> SyncStatus.SYNCED
                "FAILED" -> SyncStatus.FAILED
                else -> SyncStatus.PENDING
            },
            rawSmsExcerpt = rawExcerpt
        )
    }

    companion object {
        fun fromDomainModel(item: ExpenseItem): ExpenseEntity {
            return ExpenseEntity(
                id = item.id,
                eventId = item.eventId,
                amount = item.amount,
                currency = item.currency,
                merchant = item.merchant,
                category = item.category,
                transactionType = item.transactionType.name,
                paymentMode = item.paymentMode,
                bankName = item.bankName,
                accountRef = item.accountRef,
                timestamp = item.timestamp,
                syncStatus = item.syncStatus.name,
                rawExcerpt = item.rawSmsExcerpt
            )
        }
    }
}

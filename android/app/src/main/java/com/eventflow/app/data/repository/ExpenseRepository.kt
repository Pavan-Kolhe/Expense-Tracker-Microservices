package com.eventflow.app.data.repository

import com.eventflow.app.data.local.ExpenseDao
import com.eventflow.app.data.local.ExpenseEntity
import com.eventflow.app.data.remote.KongApiService
import com.eventflow.app.data.remote.RemoteExpenseDto
import com.eventflow.app.data.remote.SmsIngestRequest
import com.eventflow.app.domain.model.ExpenseItem
import com.eventflow.app.domain.model.SyncStatus
import com.eventflow.app.domain.model.TransactionType
import kotlinx.coroutines.flow.Flow
import kotlinx.coroutines.flow.map

class ExpenseRepository(
    private val expenseDao: ExpenseDao,
    private val apiService: KongApiService
) {

    fun getExpensesFlow(): Flow<List<ExpenseItem>> {
        return expenseDao.getAllExpensesFlow().map { entities ->
            entities.map { it.toDomainModel() }
        }
    }

    suspend fun addExpenseLocally(item: ExpenseItem): Long {
        val entity = ExpenseEntity.fromDomainModel(item)
        return expenseDao.insertExpense(entity)
    }

    /**
     * Drains the local Room offline queue and sends pending expenses upstream to Kafka.
     */
    suspend fun syncPendingExpenses(): Result<Int> {
        return try {
            val pending = expenseDao.getPendingExpenses()
            var syncedCount = 0

            for (entity in pending) {
                val dto = RemoteExpenseDto(
                    eventId = entity.eventId,
                    amount = entity.amount,
                    currency = entity.currency,
                    merchant = entity.merchant,
                    category = entity.category,
                    transactionType = entity.transactionType,
                    paymentMode = entity.paymentMode,
                    bankName = entity.bankName,
                    accountRef = entity.accountRef,
                    createdAt = null
                )

                val response = apiService.addExpenseAsync(dto)
                if (response.isSuccessful) {
                    expenseDao.updateSyncStatus(entity.eventId, SyncStatus.SYNCED.name)
                    syncedCount++
                } else {
                    expenseDao.updateSyncStatus(entity.eventId, SyncStatus.FAILED.name)
                }
            }
            Result.success(syncedCount)
        } catch (e: Exception) {
            Result.failure(e)
        }
    }

    /**
     * Dispatches SMS text to the dsService NLP engine on Kong.
     */
    suspend fun ingestSmsRemotely(message: String, eventId: String): Result<String> {
        return try {
            val response = apiService.ingestSmsMessage(SmsIngestRequest(message = message, eventId = eventId))
            if (response.isSuccessful && response.body() != null) {
                Result.success(response.body()!!.eventId)
            } else {
                Result.failure(Exception("Gateway rejected message: ${response.code()}"))
            }
        } catch (e: Exception) {
            Result.failure(e)
        }
    }

    /**
     * Fetches historical confirmed records from MySQL via Expense Service.
     */
    suspend fun refreshRemoteExpenses(): Result<Unit> {
        return try {
            val response = apiService.getExpenses()
            if (response.isSuccessful && response.body() != null) {
                for (remote in response.body()!!) {
                    val eventId = remote.eventId ?: "remote-${System.currentTimeMillis()}-${remote.amount}"
                    val entity = ExpenseEntity(
                        eventId = eventId,
                        amount = remote.amount,
                        currency = remote.currency ?: "INR",
                        merchant = remote.merchant ?: "Unknown",
                        category = remote.category ?: "General",
                        transactionType = (remote.transactionType ?: "DEBIT").uppercase(),
                        paymentMode = remote.paymentMode ?: "UPI",
                        bankName = remote.bankName ?: "Bank",
                        accountRef = remote.accountRef ?: "XX****",
                        timestamp = System.currentTimeMillis(),
                        syncStatus = SyncStatus.SYNCED.name,
                        rawExcerpt = null
                    )
                    expenseDao.insertExpense(entity)
                }
                Result.success(Unit)
            } else {
                Result.failure(Exception("Failed to fetch expenses: ${response.code()}"))
            }
        } catch (e: Exception) {
            Result.failure(e)
        }
    }

    suspend fun deleteExpense(eventId: String) {
        expenseDao.deleteByEventId(eventId)
    }

    suspend fun clearAllExpenses() {
        expenseDao.clearAll()
    }
}

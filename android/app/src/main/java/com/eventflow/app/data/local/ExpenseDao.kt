package com.eventflow.app.data.local

import androidx.room.Dao
import androidx.room.Insert
import androidx.room.OnConflictStrategy
import androidx.room.Query
import kotlinx.coroutines.flow.Flow

@Dao
interface ExpenseDao {

    @Query("SELECT * FROM expenses ORDER BY timestamp DESC")
    fun getAllExpensesFlow(): Flow<List<ExpenseEntity>>

    @Query("SELECT * FROM expenses WHERE syncStatus = 'PENDING' ORDER BY timestamp ASC")
    suspend fun getPendingExpenses(): List<ExpenseEntity>

    @Insert(onConflict = OnConflictStrategy.IGNORE)
    suspend fun insertExpense(expense: ExpenseEntity): Long

    @Query("UPDATE expenses SET syncStatus = :status WHERE eventId = :eventId")
    suspend fun updateSyncStatus(eventId: String, status: String)

    @Query("SELECT * FROM expenses WHERE eventId = :eventId LIMIT 1")
    suspend fun getByEventId(eventId: String): ExpenseEntity?

    @Query("DELETE FROM expenses WHERE eventId = :eventId")
    suspend fun deleteByEventId(eventId: String)

    @Query("DELETE FROM expenses WHERE id = :id")
    suspend fun deleteById(id: Long)

    @Query("DELETE FROM expenses")
    suspend fun clearAll()
}

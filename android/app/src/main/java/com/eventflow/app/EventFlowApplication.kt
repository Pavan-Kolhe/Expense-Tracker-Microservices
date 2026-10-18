package com.eventflow.app

import android.app.Application
import com.eventflow.app.data.local.AppDatabase
import com.eventflow.app.data.remote.NetworkClient
import com.eventflow.app.data.repository.AuthRepository
import com.eventflow.app.data.repository.ExpenseRepository
import com.eventflow.app.data.security.SecureStorage

class EventFlowApplication : Application() {

    lateinit var secureStorage: SecureStorage
        private set

    lateinit var networkClient: NetworkClient
        private set

    lateinit var appDatabase: AppDatabase
        private set

    lateinit var expenseRepository: ExpenseRepository
        private set

    lateinit var authRepository: AuthRepository
        private set

    override fun onCreate() {
        super.onCreate()

        secureStorage = SecureStorage(this)
        networkClient = NetworkClient(secureStorage)
        appDatabase = AppDatabase.getInstance(this)

        val apiService = networkClient.createApiService()
        expenseRepository = ExpenseRepository(appDatabase.expenseDao(), apiService)
        authRepository = AuthRepository(apiService, secureStorage)
    }

    fun reinitNetwork() {
        val apiService = networkClient.createApiService()
        expenseRepository = ExpenseRepository(appDatabase.expenseDao(), apiService)
        authRepository = AuthRepository(apiService, secureStorage)
    }
}

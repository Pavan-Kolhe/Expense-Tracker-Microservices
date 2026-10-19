package com.eventflow.app.data.repository

import com.eventflow.app.data.remote.KongApiService
import com.eventflow.app.data.remote.LoginRequest
import com.eventflow.app.data.remote.SignupRequest
import com.eventflow.app.data.security.SecureStorage
import com.eventflow.app.domain.model.UserSession

class AuthRepository(
    private val apiService: KongApiService,
    private val secureStorage: SecureStorage
) {

    fun getSession(): UserSession = secureStorage.getSession()

    fun updateGatewayUrl(url: String) {
        secureStorage.setGatewayUrl(url)
    }

    suspend fun login(username: String, pass: String): Result<Unit> {
        return try {
            val response = apiService.login(LoginRequest(username = username, password = pass))
            if (response.isSuccessful && response.body()?.accessToken != null) {
                val body = response.body()!!
                secureStorage.saveSession(
                    token = body.accessToken!!,
                    username = username,
                    userId = body.userId
                )
                Result.success(Unit)
            } else {
                Result.failure(Exception("Authentication failed: ${response.code()} ${response.message()}"))
            }
        } catch (e: Exception) {
            Result.failure(e)
        }
    }

    suspend fun signup(username: String, pass: String): Result<Unit> {
        return try {
            val response = apiService.signup(SignupRequest(username = username, password = pass))
            if (response.isSuccessful && response.body()?.accessToken != null) {
                val body = response.body()!!
                secureStorage.saveSession(
                    token = body.accessToken!!,
                    username = username,
                    userId = body.userId
                )
                Result.success(Unit)
            } else {
                Result.failure(Exception("Registration failed: ${response.code()} ${response.message()}"))
            }
        } catch (e: Exception) {
            Result.failure(e)
        }
    }

    fun loginOffline(username: String = "Daily User") {
        secureStorage.saveSession(
            token = "offline-guest-token",
            username = username,
            userId = "local-guest-1"
        )
    }

    fun logout() {
        secureStorage.clearSession()
    }
}

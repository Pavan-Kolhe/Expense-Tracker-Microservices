package com.eventflow.app.data.security

import android.content.Context
import android.content.SharedPreferences
import androidx.security.crypto.EncryptedSharedPreferences
import androidx.security.crypto.MasterKey
import com.eventflow.app.domain.model.UserSession

class SecureStorage(context: Context) {

    private val masterKey = MasterKey.Builder(context)
        .setKeyScheme(MasterKey.KeyScheme.AES256_GCM)
        .build()

    private val sharedPreferences: SharedPreferences = EncryptedSharedPreferences.create(
        context,
        "eventflow_secure_prefs",
        masterKey,
        EncryptedSharedPreferences.PrefKeyEncryptionScheme.AES256_SIV,
        EncryptedSharedPreferences.PrefValueEncryptionScheme.AES256_GCM
    )

    fun saveSession(token: String, username: String, userId: String? = null) {
        sharedPreferences.edit()
            .putString(KEY_JWT_TOKEN, token)
            .putString(KEY_USERNAME, username)
            .putString(KEY_USER_ID, userId)
            .apply()
    }

    fun getSession(): UserSession {
        val token = sharedPreferences.getString(KEY_JWT_TOKEN, null)
        val username = sharedPreferences.getString(KEY_USERNAME, null)
        val userId = sharedPreferences.getString(KEY_USER_ID, null)
        val gatewayUrl = sharedPreferences.getString(KEY_GATEWAY_URL, "http://10.0.2.2:8000") ?: "http://10.0.2.2:8000"

        return UserSession(
            token = token,
            username = username,
            userId = userId,
            gatewayUrl = gatewayUrl
        )
    }

    fun setGatewayUrl(url: String) {
        sharedPreferences.edit()
            .putString(KEY_GATEWAY_URL, url.trimEnd('/'))
            .apply()
    }

    fun clearSession() {
        sharedPreferences.edit()
            .remove(KEY_JWT_TOKEN)
            .remove(KEY_USERNAME)
            .remove(KEY_USER_ID)
            .apply()
    }

    companion object {
        private const val KEY_JWT_TOKEN = "jwt_token"
        private const val KEY_USERNAME = "username"
        private const val KEY_USER_ID = "user_id"
        private const val KEY_GATEWAY_URL = "gateway_url"
    }
}

package com.eventflow.app.data.remote

import com.google.gson.annotations.SerializedName

data class LoginRequest(
    @SerializedName("username") val username: String,
    @SerializedName("password") val password: String
)

data class SignupRequest(
    @SerializedName("username") val username: String,
    @SerializedName("password") val password: String,
    @SerializedName("firstName") val firstName: String = "Mobile",
    @SerializedName("lastName") val lastName: String = "User",
    @SerializedName("email") val email: String = "mobile@eventflow.internal"
)

data class AuthResponseDto(
    @SerializedName("accessToken") val accessToken: String?,
    @SerializedName("token") val refreshToken: String?,
    @SerializedName("userId") val userId: String?
)

data class RemoteExpenseDto(
    @SerializedName("event_id") val eventId: String?,
    @SerializedName("amount") val amount: Double,
    @SerializedName("currency") val currency: String? = "INR",
    @SerializedName("merchant") val merchant: String?,
    @SerializedName("category") val category: String?,
    @SerializedName("transaction_type") val transactionType: String?,
    @SerializedName("payment_mode") val paymentMode: String?,
    @SerializedName("bank_name") val bankName: String?,
    @SerializedName("account_ref") val accountRef: String?,
    @SerializedName("created_at") val createdAt: String?
)

data class AddExpenseAsyncResponse(
    @SerializedName("event_id") val eventId: String,
    @SerializedName("status") val status: String
)

data class SmsIngestRequest(
    @SerializedName("message") val message: String,
    @SerializedName("event_id") val eventId: String? = null
)

data class SmsIngestResponse(
    @SerializedName("event_id") val eventId: String,
    @SerializedName("status") val status: String
)

data class EventStatusResponseDto(
    @SerializedName("event_id") val eventId: String,
    @SerializedName("status") val status: String
)

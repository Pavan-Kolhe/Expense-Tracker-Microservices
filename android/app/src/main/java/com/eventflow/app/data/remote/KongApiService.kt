package com.eventflow.app.data.remote

import retrofit2.Response
import retrofit2.http.Body
import retrofit2.http.GET
import retrofit2.http.POST
import retrofit2.http.Path

interface KongApiService {

    // --- Auth Service via Kong ---
    @POST("/auth/v1/login")
    suspend fun login(@Body request: LoginRequest): Response<AuthResponseDto>

    @POST("/auth/v1/signup")
    suspend fun signup(@Body request: SignupRequest): Response<AuthResponseDto>

    // --- Expense Service via Kong ---
    @GET("/expense/v1/getExpense")
    suspend fun getExpenses(): Response<List<RemoteExpenseDto>>

    @POST("/expense/v1/addExpenseAsync")
    suspend fun addExpenseAsync(@Body expense: RemoteExpenseDto): Response<AddExpenseAsyncResponse>

    @GET("/expense/v1/status/{eventId}")
    suspend fun getEventStatus(@Path("eventId") eventId: String): Response<EventStatusResponseDto>

    // --- DS Service (NLP Ingestion) via Kong ---
    @POST("/v1/ds/message")
    suspend fun ingestSmsMessage(@Body request: SmsIngestRequest): Response<SmsIngestResponse>
}

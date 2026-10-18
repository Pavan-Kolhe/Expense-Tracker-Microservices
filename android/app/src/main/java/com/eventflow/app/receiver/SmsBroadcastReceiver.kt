package com.eventflow.app.receiver

import android.content.BroadcastReceiver
import android.content.Context
import android.content.Intent
import android.provider.Telephony
import com.eventflow.app.EventFlowApplication
import com.eventflow.app.domain.model.ExpenseItem
import com.eventflow.app.domain.model.SyncStatus
import com.eventflow.app.domain.parser.LocalSmsParser
import com.eventflow.app.worker.ExpenseSyncWorker
import kotlinx.coroutines.CoroutineScope
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.launch
import java.util.UUID

class SmsBroadcastReceiver : BroadcastReceiver() {

    private val scope = CoroutineScope(Dispatchers.IO)

    override fun onReceive(context: Context, intent: Intent) {
        if (intent.action != Telephony.Sms.Intents.SMS_RECEIVED_ACTION) return

        val messages = Telephony.Sms.Intents.getMessagesFromIntent(intent)
        if (messages.isNullOrEmpty()) return

        for (sms in messages) {
            val sender = sms.displayOriginatingAddress ?: continue
            val body = sms.displayMessageBody ?: continue

            // 1. Zero Raw Inbox Leakage / On-Device Privacy Filter
            // Discards personal 10-digit mobile numbers in memory immediately
            if (!LocalSmsParser.isFinancialSender(sender)) {
                continue
            }

            // 2. Local Regex & NLP Parse
            val parseResult = LocalSmsParser.parse(sender, body)
            if (!parseResult.isFinancial || parseResult.amount == null) {
                continue
            }

            // 3. Save to Room Database with PENDING sync status
            val app = context.applicationContext as? EventFlowApplication ?: continue
            val expenseItem = ExpenseItem(
                eventId = UUID.randomUUID().toString(),
                amount = parseResult.amount,
                currency = parseResult.currency,
                merchant = parseResult.merchant ?: "Unknown",
                category = parseResult.category,
                transactionType = parseResult.transactionType,
                paymentMode = parseResult.paymentMode,
                bankName = parseResult.bankName,
                accountRef = parseResult.accountRef,
                timestamp = sms.timestampMillis,
                syncStatus = SyncStatus.PENDING,
                rawSmsExcerpt = parseResult.rawMaskedText
            )

            scope.launch {
                app.expenseRepository.addExpenseLocally(expenseItem)
                // 4. Enqueue WorkManager for guaranteed upstream delivery to Kafka
                ExpenseSyncWorker.enqueue(context)
            }
        }
    }
}

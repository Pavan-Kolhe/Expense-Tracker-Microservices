package com.eventflow.app.ui.screens.sms

import android.widget.Toast
import java.util.Locale
import androidx.compose.foundation.background
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.layout.width
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.filled.Bolt
import androidx.compose.material.icons.filled.CheckCircle
import androidx.compose.material.icons.filled.Info
import androidx.compose.material.icons.filled.Security
import androidx.compose.material.icons.filled.Warning
import androidx.compose.material3.Button
import androidx.compose.material3.ButtonDefaults
import androidx.compose.material3.Icon
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.OutlinedTextField
import androidx.compose.material3.OutlinedTextFieldDefaults
import androidx.compose.material3.Surface
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.rememberCoroutineScope
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.text.font.FontFamily
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import com.eventflow.app.EventFlowApplication
import com.eventflow.app.domain.model.ExpenseItem
import com.eventflow.app.domain.model.ParsedSmsResult
import com.eventflow.app.domain.model.SyncStatus
import com.eventflow.app.domain.parser.LocalSmsParser
import com.eventflow.app.ui.theme.Amber400
import com.eventflow.app.ui.theme.Emerald400
import com.eventflow.app.ui.theme.Emerald500
import com.eventflow.app.ui.theme.Indigo400
import com.eventflow.app.ui.theme.Rose400
import com.eventflow.app.ui.theme.Slate400
import com.eventflow.app.ui.theme.Slate500
import com.eventflow.app.ui.theme.Slate800
import com.eventflow.app.ui.theme.Slate900
import com.eventflow.app.ui.theme.Slate950
import com.eventflow.app.worker.ExpenseSyncWorker
import kotlinx.coroutines.launch
import java.util.UUID

data class SmsPreset(val label: String, val sender: String, val body: String)

val PRESETS = listOf(
    SmsPreset(
        label = "HDFC UPI Debit",
        sender = "VM-HDFCBK",
        body = "Dear UPI user A/C 4589 debited by 350.00 on 18-Oct-26 to SWIGGY. Ref 429182."
    ),
    SmsPreset(
        label = "SBI Card Debit",
        sender = "AX-SBIINB",
        body = "Rs 4,999.00 debited from SBI Card ending 1234 at CROMA on 17-Oct-26. Avail Lmt Rs 45,000."
    ),
    SmsPreset(
        label = "ICICI Salary Credit",
        sender = "AD-ICICIB",
        body = "Salary of INR 85,000.00 credited to your A/C XX9012 on 01-Oct-26 by INFOSYS."
    ),
    SmsPreset(
        label = "Spam OTP (Reject)",
        sender = "VK-AMAZON",
        body = "Your OTP for Amazon login is 492819. Valid for 10 minutes. Do not share with anyone."
    )
)

@Composable
fun SmsSimulatorScreen(modifier: Modifier = Modifier) {
    val context = LocalContext.current
    val app = context.applicationContext as EventFlowApplication
    val scope = rememberCoroutineScope()

    var sender by remember { mutableStateOf(PRESETS[0].sender) }
    var body by remember { mutableStateOf(PRESETS[0].body) }
    var parseResult by remember { mutableStateOf<ParsedSmsResult?>(null) }
    var parseDurationNs by remember { mutableStateOf<Long?>(null) }

    LazyColumn(
        modifier = modifier
            .fillMaxSize()
            .background(Slate950)
            .padding(16.dp),
        verticalArrangement = Arrangement.spacedBy(16.dp)
    ) {
        item {
            Text(
                text = "SMS Interceptor Radar",
                style = MaterialTheme.typography.headlineMedium,
                color = MaterialTheme.colorScheme.onBackground
            )
            Text(
                text = "On-device TRAI header validation, microsecond regex parsing, and PII sanitization",
                style = MaterialTheme.typography.bodyMedium,
                color = Slate400
            )
        }

        // Educational Privacy Card
        item {
            Surface(
                modifier = Modifier.fillMaxWidth(),
                shape = RoundedCornerShape(16.dp),
                color = Slate900
            ) {
                Row(
                    modifier = Modifier.padding(14.dp),
                    verticalAlignment = Alignment.Top
                ) {
                    Icon(
                        imageVector = Icons.Default.Security,
                        contentDescription = "Security policy",
                        tint = Emerald400,
                        modifier = Modifier.size(20.dp)
                    )
                    Spacer(modifier = Modifier.width(10.dp))
                    Column {
                        Text(
                            text = "Zero-Knowledge Local Ingestion",
                            style = MaterialTheme.typography.titleMedium,
                            color = MaterialTheme.colorScheme.onSurface
                        )
                        Spacer(modifier = Modifier.height(2.dp))
                        Text(
                            text = "1. Messages from personal 10-digit numbers are discarded in memory.\n2. Card/Account digits are masked to 'XX1234' before network egress.\n3. OTPs & balance alerts are rejected immediately.",
                            style = MaterialTheme.typography.bodyMedium,
                            color = Slate400,
                            lineHeight = 18.sp
                        )
                    }
                }
            }
        }

        // Preset Chips
        item {
            Text(
                text = "Test Bank Scenarios:",
                style = MaterialTheme.typography.titleMedium,
                color = MaterialTheme.colorScheme.onSurface
            )
            Spacer(modifier = Modifier.height(8.dp))
            Row(
                modifier = Modifier.fillMaxWidth(),
                horizontalArrangement = Arrangement.spacedBy(8.dp)
            ) {
                PRESETS.take(2).forEach { preset ->
                    Button(
                        onClick = {
                            sender = preset.sender
                            body = preset.body
                            parseResult = null
                        },
                        colors = ButtonDefaults.buttonColors(
                            containerColor = if (body == preset.body) Emerald500 else Slate900,
                            contentColor = if (body == preset.body) Slate950 else MaterialTheme.colorScheme.onSurface
                        ),
                        shape = RoundedCornerShape(10.dp),
                        modifier = Modifier.weight(1f)
                    ) {
                        Text(text = preset.label, maxLines = 1, fontSize = 11.sp, fontWeight = FontWeight.SemiBold)
                    }
                }
            }
            Spacer(modifier = Modifier.height(6.dp))
            Row(
                modifier = Modifier.fillMaxWidth(),
                horizontalArrangement = Arrangement.spacedBy(8.dp)
            ) {
                PRESETS.drop(2).forEach { preset ->
                    Button(
                        onClick = {
                            sender = preset.sender
                            body = preset.body
                            parseResult = null
                        },
                        colors = ButtonDefaults.buttonColors(
                            containerColor = if (body == preset.body) Emerald500 else Slate900,
                            contentColor = if (body == preset.body) Slate950 else MaterialTheme.colorScheme.onSurface
                        ),
                        shape = RoundedCornerShape(10.dp),
                        modifier = Modifier.weight(1f)
                    ) {
                        Text(text = preset.label, maxLines = 1, fontSize = 11.sp, fontWeight = FontWeight.SemiBold)
                    }
                }
            }
        }

        // Input Fields
        item {
            OutlinedTextField(
                value = sender,
                onValueChange = { sender = it },
                label = { Text("TRAI Header (e.g. VM-HDFCBK)") },
                modifier = Modifier.fillMaxWidth(),
                colors = OutlinedTextFieldDefaults.colors(
                    focusedBorderColor = Emerald500,
                    unfocusedBorderColor = Slate800,
                    focusedTextColor = MaterialTheme.colorScheme.onSurface,
                    unfocusedTextColor = MaterialTheme.colorScheme.onSurface
                ),
                shape = RoundedCornerShape(12.dp)
            )
            Spacer(modifier = Modifier.height(8.dp))
            OutlinedTextField(
                value = body,
                onValueChange = { body = it },
                label = { Text("Incoming SMS Text") },
                modifier = Modifier.fillMaxWidth(),
                minLines = 3,
                colors = OutlinedTextFieldDefaults.colors(
                    focusedBorderColor = Emerald500,
                    unfocusedBorderColor = Slate800,
                    focusedTextColor = MaterialTheme.colorScheme.onSurface,
                    unfocusedTextColor = MaterialTheme.colorScheme.onSurface
                ),
                shape = RoundedCornerShape(12.dp)
            )
        }

        // Ingest Button
        item {
            Button(
                onClick = {
                    val t0 = System.nanoTime()
                    val result = LocalSmsParser.parse(sender, body)
                    val elapsed = System.nanoTime() - t0
                    parseDurationNs = elapsed
                    parseResult = result

                    if (result.isFinancial && result.amount != null) {
                        val item = ExpenseItem(
                            eventId = UUID.randomUUID().toString(),
                            amount = result.amount,
                            currency = result.currency,
                            merchant = result.merchant ?: "Unknown",
                            category = result.category,
                            transactionType = result.transactionType,
                            paymentMode = result.paymentMode,
                            bankName = result.bankName,
                            accountRef = result.accountRef,
                            timestamp = System.currentTimeMillis(),
                            syncStatus = SyncStatus.PENDING,
                            rawSmsExcerpt = result.rawMaskedText
                        )

                        scope.launch {
                            app.expenseRepository.addExpenseLocally(item)
                            ExpenseSyncWorker.enqueue(context)
                        }
                        Toast.makeText(context, "Ingested & Queued for Sync!", Toast.LENGTH_SHORT).show()
                    }
                },
                modifier = Modifier
                    .fillMaxWidth()
                    .height(50.dp),
                colors = ButtonDefaults.buttonColors(
                    containerColor = Emerald500,
                    contentColor = Slate950
                ),
                shape = RoundedCornerShape(14.dp)
            ) {
                Icon(imageVector = Icons.Default.Bolt, contentDescription = null)
                Spacer(modifier = Modifier.width(6.dp))
                Text(text = "Execute Local Parse & Queue", fontWeight = FontWeight.Bold)
            }
        }

        // Live Parsing Output
        parseResult?.let { res ->
            item {
                Surface(
                    modifier = Modifier.fillMaxWidth(),
                    shape = RoundedCornerShape(16.dp),
                    color = Slate900
                ) {
                    Column(modifier = Modifier.padding(16.dp)) {
                        Row(
                            modifier = Modifier.fillMaxWidth(),
                            horizontalArrangement = Arrangement.SpaceBetween,
                            verticalAlignment = Alignment.CenterVertically
                        ) {
                            Text(
                                text = "Extraction Telemetry",
                                style = MaterialTheme.typography.titleMedium,
                                color = MaterialTheme.colorScheme.onSurface
                            )
                            parseDurationNs?.let { ns ->
                                Text(
                                    text = "${String.format(Locale.US, "%.3f", ns / 1_000_000.0)} ms",
                                    style = MaterialTheme.typography.labelSmall,
                                    color = Emerald400,
                                    fontFamily = FontFamily.Monospace,
                                    fontWeight = FontWeight.Bold
                                )
                            }
                        }

                        Spacer(modifier = Modifier.height(12.dp))

                        if (!res.isFinancial) {
                            Row(verticalAlignment = Alignment.CenterVertically) {
                                Icon(Icons.Default.Warning, contentDescription = null, tint = Rose400)
                                Spacer(modifier = Modifier.width(8.dp))
                                Text(
                                    text = res.rejectReason ?: "Message Discarded (Non-Financial)",
                                    color = Rose400,
                                    style = MaterialTheme.typography.bodyMedium
                                )
                            }
                        } else {
                            Row(verticalAlignment = Alignment.CenterVertically) {
                                Icon(Icons.Default.CheckCircle, contentDescription = null, tint = Emerald400)
                                Spacer(modifier = Modifier.width(8.dp))
                                Text(
                                    text = "Successfully Parsed & Sanitized",
                                    color = Emerald400,
                                    style = MaterialTheme.typography.bodyMedium,
                                    fontWeight = FontWeight.Bold
                                )
                            }

                            Spacer(modifier = Modifier.height(10.dp))

                            Text(
                                text = "Amount: ₹${res.amount} (${res.transactionType.name})\nMerchant: ${res.merchant}\nCategory: ${res.category}\nBank: ${res.bankName} (${res.accountRef})\nPayment Mode: ${res.paymentMode}",
                                style = MaterialTheme.typography.bodyMedium,
                                color = Slate400,
                                lineHeight = 20.sp,
                                fontFamily = FontFamily.Monospace
                            )

                            Spacer(modifier = Modifier.height(10.dp))
                            Text(
                                text = "PII Sanitized Text (Saved for Audit):",
                                style = MaterialTheme.typography.labelSmall,
                                color = Slate500
                            )
                            Text(
                                text = res.rawMaskedText,
                                style = MaterialTheme.typography.labelSmall,
                                color = Slate400,
                                fontFamily = FontFamily.Monospace
                            )
                        }
                    }
                }
            }
        }

        item {
            Spacer(modifier = Modifier.height(24.dp))
        }
    }
}

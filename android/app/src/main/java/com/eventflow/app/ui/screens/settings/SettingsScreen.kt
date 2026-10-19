package com.eventflow.app.ui.screens.settings

import android.widget.Toast
import androidx.compose.foundation.background
import androidx.compose.foundation.layout.Arrangement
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
import androidx.compose.material.icons.filled.Check
import androidx.compose.material.icons.filled.Key
import androidx.compose.material.icons.filled.Lan
import androidx.compose.material.icons.filled.Lock
import androidx.compose.material.icons.filled.Logout
import androidx.compose.material.icons.filled.Shield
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
import com.eventflow.app.ui.theme.Emerald400
import com.eventflow.app.ui.theme.Emerald500
import com.eventflow.app.ui.theme.Rose400
import com.eventflow.app.ui.theme.Rose500
import com.eventflow.app.ui.theme.Slate400
import com.eventflow.app.ui.theme.Slate500
import com.eventflow.app.ui.theme.Slate800
import com.eventflow.app.ui.theme.Slate900
import com.eventflow.app.ui.theme.Slate950
import kotlinx.coroutines.launch

@Composable
fun SettingsScreen(
    onNavigateToAuth: () -> Unit,
    modifier: Modifier = Modifier
) {
    val context = LocalContext.current
    val app = context.applicationContext as EventFlowApplication
    val scope = rememberCoroutineScope()
    val session = app.authRepository.getSession()

    var gatewayUrl by remember { mutableStateOf(session.gatewayUrl) }

    LazyColumn(
        modifier = modifier
            .fillMaxSize()
            .background(Slate950)
            .padding(16.dp),
        verticalArrangement = Arrangement.spacedBy(16.dp)
    ) {
        item {
            Text(
                text = "Settings & Privacy Center",
                style = MaterialTheme.typography.headlineMedium,
                color = MaterialTheme.colorScheme.onBackground
            )
            Text(
                text = "Gateway routing, hardware Keystore encryption, and privacy rules",
                style = MaterialTheme.typography.bodyMedium,
                color = Slate400
            )
        }

        // Active Session Card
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
                            text = "Authentication Session",
                            style = MaterialTheme.typography.titleMedium,
                            color = MaterialTheme.colorScheme.onSurface
                        )
                        Icon(Icons.Default.Key, contentDescription = null, tint = Emerald400)
                    }

                    Spacer(modifier = Modifier.height(10.dp))

                    if (session.isAuthenticated) {
                        Text(
                            text = "Logged in as: ${session.username}",
                            style = MaterialTheme.typography.bodyMedium,
                            color = Emerald400,
                            fontWeight = FontWeight.Bold
                        )
                        Text(
                            text = "Token: AES-256 GCM encrypted in Android Keystore",
                            style = MaterialTheme.typography.labelSmall,
                            color = Slate500
                        )

                        Spacer(modifier = Modifier.height(12.dp))

                        Button(
                            onClick = {
                                app.authRepository.logout()
                                Toast.makeText(context, "Logged out", Toast.LENGTH_SHORT).show()
                                onNavigateToAuth()
                            },
                            colors = ButtonDefaults.buttonColors(
                                containerColor = Slate800,
                                contentColor = Rose400
                            ),
                            shape = RoundedCornerShape(10.dp)
                        ) {
                            Icon(Icons.Default.Logout, contentDescription = null, modifier = Modifier.size(16.dp))
                            Spacer(modifier = Modifier.width(6.dp))
                            Text("Sign Out")
                        }
                    } else {
                        Text(
                            text = "No active session. Operating in unauthenticated demo mode.",
                            style = MaterialTheme.typography.bodyMedium,
                            color = Slate400
                        )
                        Spacer(modifier = Modifier.height(12.dp))
                        Button(
                            onClick = onNavigateToAuth,
                            colors = ButtonDefaults.buttonColors(
                                containerColor = Emerald500,
                                contentColor = Slate950
                            ),
                            shape = RoundedCornerShape(10.dp)
                        ) {
                            Text("Sign In / Demo Login", fontWeight = FontWeight.Bold)
                        }
                    }
                }
            }
        }

        // Kong Gateway Endpoint Editor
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
                            text = "Kong Gateway Host",
                            style = MaterialTheme.typography.titleMedium,
                            color = MaterialTheme.colorScheme.onSurface
                        )
                        Icon(Icons.Default.Lan, contentDescription = null, tint = Emerald400)
                    }

                    Spacer(modifier = Modifier.height(6.dp))
                    Text(
                        text = "Android Emulator default is 'http://10.0.2.2:8000'. For physical devices on the same Wi-Fi, enter your PC's LAN IP.",
                        style = MaterialTheme.typography.bodyMedium,
                        color = Slate400
                    )

                    Spacer(modifier = Modifier.height(10.dp))

                    OutlinedTextField(
                        value = gatewayUrl,
                        onValueChange = { gatewayUrl = it },
                        modifier = Modifier.fillMaxWidth(),
                        singleLine = true,
                        colors = OutlinedTextFieldDefaults.colors(
                            focusedBorderColor = Emerald500,
                            unfocusedBorderColor = Slate800,
                            focusedTextColor = MaterialTheme.colorScheme.onSurface,
                            unfocusedTextColor = MaterialTheme.colorScheme.onSurface
                        ),
                        shape = RoundedCornerShape(12.dp)
                    )

                    Spacer(modifier = Modifier.height(10.dp))

                    Button(
                        onClick = {
                            app.authRepository.updateGatewayUrl(gatewayUrl)
                            app.reinitNetwork()
                            Toast.makeText(context, "Gateway URL saved!", Toast.LENGTH_SHORT).show()
                        },
                        colors = ButtonDefaults.buttonColors(
                            containerColor = Slate800,
                            contentColor = Emerald400
                        ),
                        shape = RoundedCornerShape(10.dp)
                    ) {
                        Icon(Icons.Default.Check, contentDescription = null, modifier = Modifier.size(16.dp))
                        Spacer(modifier = Modifier.width(6.dp))
                        Text("Apply Host Configuration")
                    }
                }
            }
        }

        // TRAI Allowlist Inspector
        item {
            Surface(
                modifier = Modifier.fillMaxWidth(),
                shape = RoundedCornerShape(16.dp),
                color = Slate900
            ) {
                Column(modifier = Modifier.padding(16.dp)) {
                    Text(
                        text = "TRAI Sender Allowlist (In-Memory)",
                        style = MaterialTheme.typography.titleMedium,
                        color = MaterialTheme.colorScheme.onSurface
                    )
                    Spacer(modifier = Modifier.height(6.dp))
                    Text(
                        text = "HDFC, SBI, ICICI, AXIS, KOTAK, PNB, BOB, PAYTM, INDUSIND",
                        style = MaterialTheme.typography.bodyMedium,
                        color = Slate400,
                        fontFamily = FontFamily.Monospace
                    )
                    Spacer(modifier = Modifier.height(6.dp))
                    Text(
                        text = "Personal 10-digit phone numbers (+91...) are immediately discarded by SmsBroadcastReceiver before parsing or storage.",
                        style = MaterialTheme.typography.labelSmall,
                        color = Slate500
                    )
                }
            }
        }

        // Data Management Card
        item {
            Surface(
                modifier = Modifier.fillMaxWidth(),
                shape = RoundedCornerShape(16.dp),
                color = Slate900
            ) {
                Column(modifier = Modifier.padding(16.dp)) {
                    Text(
                        text = "Data Management",
                        style = MaterialTheme.typography.titleMedium,
                        color = MaterialTheme.colorScheme.onSurface
                    )
                    Spacer(modifier = Modifier.height(6.dp))
                    Text(
                        text = "Clear all local expenses and start fresh with daily tracking.",
                        style = MaterialTheme.typography.bodySmall,
                        color = Slate400
                    )
                    Spacer(modifier = Modifier.height(12.dp))
                    Button(
                        onClick = {
                            scope.launch {
                                app.expenseRepository.clearAllExpenses()
                                Toast.makeText(context, "Local expenses cleared", Toast.LENGTH_SHORT).show()
                            }
                        },
                        colors = ButtonDefaults.buttonColors(
                            containerColor = Slate800,
                            contentColor = Rose400
                        ),
                        shape = RoundedCornerShape(10.dp)
                    ) {
                        Text("Clear All Local Expenses")
                    }
                }
            }
        }

        item {
            Spacer(modifier = Modifier.height(24.dp))
        }
    }
}

package com.eventflow.app.ui.navigation

import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.filled.Assessment
import androidx.compose.material.icons.filled.History
import androidx.compose.material.icons.filled.Home
import androidx.compose.material.icons.filled.Message
import androidx.compose.material.icons.filled.Settings
import androidx.compose.ui.graphics.vector.ImageVector

sealed class Screen(val route: String, val title: String, val icon: ImageVector? = null) {
    object Dashboard : Screen("dashboard", "Dashboard", Icons.Default.Home)
    object SmsSimulator : Screen("sms_simulator", "SMS Radar", Icons.Default.Message)
    object History : Screen("history", "Ledger", Icons.Default.History)
    object Settings : Screen("settings", "Settings", Icons.Default.Settings)
    object Auth : Screen("auth", "Sign In")
}

val BottomNavItems = listOf(
    Screen.Dashboard,
    Screen.SmsSimulator,
    Screen.History,
    Screen.Settings
)

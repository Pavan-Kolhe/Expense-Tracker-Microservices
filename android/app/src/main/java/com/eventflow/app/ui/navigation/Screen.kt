package com.eventflow.app.ui.navigation

import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.filled.Assessment
import androidx.compose.material.icons.filled.History
import androidx.compose.material.icons.filled.Home
import androidx.compose.material.icons.filled.Message
import androidx.compose.material.icons.filled.Settings
import androidx.compose.ui.graphics.vector.ImageVector

sealed class Screen(val route: String, val title: String, val icon: ImageVector? = null) {
    object Dashboard : Screen("dashboard", "Home", Icons.Default.Home)
    object History : Screen("history", "Expenses", Icons.Default.History)
    object SmsSimulator : Screen("sms_simulator", "Auto-Track", Icons.Default.Message)
    object Settings : Screen("settings", "Settings", Icons.Default.Settings)
    object Auth : Screen("auth", "Sign In")
}

val BottomNavItems = listOf(
    Screen.Dashboard,
    Screen.History,
    Screen.SmsSimulator,
    Screen.Settings
)

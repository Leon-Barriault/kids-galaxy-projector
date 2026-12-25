package com.kidsgalaxy.manager.ui

import androidx.compose.foundation.background
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.foundation.verticalScroll
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.filled.Refresh
import androidx.compose.material3.Icon
import androidx.compose.material3.IconButton
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.res.stringResource
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import com.kidsgalaxy.manager.ManagerUiState
import com.kidsgalaxy.manager.R

private val HealthBackground = Color(0xFF0A0E2A)
private val HealthCard = Color(0xFF141A3A)
private val HealthText = Color.White
private val HealthMuted = Color(0xFFB0BEC5)
private val HealthOk = Color(0xFF81C784)
private val HealthBad = Color(0xFFE57373)

@Composable
fun RoomHealthScreen(
    state: ManagerUiState,
    onRefresh: () -> Unit,
) {
    val health = state.roomHealth
    Column(
        modifier =
            Modifier
                .fillMaxSize()
                .background(HealthBackground)
                .verticalScroll(rememberScrollState())
                .padding(16.dp),
        verticalArrangement = Arrangement.spacedBy(12.dp),
    ) {
        val refreshLabel = stringResource(R.string.room_health_refresh)
        Row(
            modifier = Modifier.fillMaxWidth(),
            verticalAlignment = Alignment.CenterVertically,
        ) {
            Text(
                text = stringResource(R.string.room_health_title),
                color = HealthText,
                fontSize = 22.sp,
                fontWeight = FontWeight.Bold,
                modifier = Modifier.weight(1f),
            )
            IconButton(onClick = onRefresh) {
                Icon(
                    imageVector = Icons.Default.Refresh,
                    contentDescription = refreshLabel,
                    tint = Color(0xFF4FC3F7),
                )
            }
        }
        Text(
            text = stringResource(R.string.room_health_subtitle),
            color = HealthMuted,
            fontSize = 14.sp,
        )
        HealthLine(
            ok = state.roomHealthReachable,
            text =
                stringResource(
                    if (state.roomHealthReachable) {
                        R.string.room_health_server_ok
                    } else {
                        R.string.room_health_server_down
                    },
                ),
        )
        HealthLine(
            ok = health?.wallConnected == true,
            text =
                stringResource(
                    if (health?.wallConnected == true) {
                        R.string.room_health_wall_ok
                    } else {
                        R.string.room_health_wall_down
                    },
                ),
        )
        Text(
            text = stringResource(R.string.room_health_kid_tablets, health?.kidTablets ?: 0),
            color = HealthText,
        )
        Text(
            text = stringResource(R.string.room_health_manager_tablets, health?.managerTablets ?: 0),
            color = HealthText,
        )
        val errors = health?.recentErrors.orEmpty()
        if (errors.isEmpty()) {
            Text(stringResource(R.string.room_health_no_errors), color = HealthMuted)
        } else {
            errors.forEach { error ->
                Text(
                    text = stringResource(R.string.room_health_error_line, error.statusCode, error.path),
                    color = HealthBad,
                )
            }
        }
    }
}

@Composable
private fun HealthLine(
    ok: Boolean,
    text: String,
) {
    Text(
        text = text,
        color = if (ok) HealthOk else HealthBad,
        fontWeight = FontWeight.SemiBold,
        modifier =
            Modifier
                .fillMaxWidth()
                .clip(RoundedCornerShape(12.dp))
                .background(HealthCard)
                .padding(12.dp),
    )
}

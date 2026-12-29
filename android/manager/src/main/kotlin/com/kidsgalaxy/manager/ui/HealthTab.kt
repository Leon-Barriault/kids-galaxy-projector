package com.kidsgalaxy.manager.ui

import android.text.format.DateFormat
import androidx.annotation.DrawableRes
import androidx.compose.foundation.background
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.WindowInsets
import androidx.compose.foundation.layout.WindowInsetsSides
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.only
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.safeDrawing
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.layout.widthIn
import androidx.compose.foundation.layout.windowInsetsPadding
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.foundation.verticalScroll
import androidx.compose.material3.Icon
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.res.painterResource
import androidx.compose.ui.res.stringResource
import androidx.compose.ui.unit.Dp
import androidx.compose.ui.unit.dp
import com.kidsgalaxy.look.GalaxyColors
import com.kidsgalaxy.manager.ManagerUiState
import com.kidsgalaxy.manager.R
import com.kidsgalaxy.manager.data.RoomHealthDto
import com.kidsgalaxy.manager.data.RoomHealthErrorDto
import java.util.Date
import com.kidsgalaxy.look.R as LookR

/** A page of one column that scrolls. */
@Composable
internal fun OneColumn(
    layout: ManagerLayout,
    maxWidth: Dp = 760.dp,
    content: @Composable () -> Unit,
) {
    Column(
        modifier =
            Modifier
                .fillMaxSize()
                .verticalScroll(rememberScrollState())
                .windowInsetsPadding(
                    WindowInsets.safeDrawing.only(WindowInsetsSides.Vertical + WindowInsetsSides.End),
                ).padding(start = layout.edge, top = 24.dp, end = layout.edge, bottom = 92.dp),
    ) {
        Column(
            verticalArrangement = Arrangement.spacedBy(12.dp),
            modifier = Modifier.widthIn(max = maxWidth),
        ) {
            content()
        }
    }
}

/** Whether the computer, the wall and the tablets talk to each other. */
@Composable
internal fun HealthTab(
    layout: ManagerLayout,
    state: ManagerUiState,
) {
    OneColumn(layout) {
        ScreenTitle(layout, stringResource(R.string.room_health_title))
        Hint(stringResource(R.string.room_health_subtitle), Modifier.padding(bottom = 6.dp))
        val health = state.roomHealth
        if (state.lookError != null) {
            // Without the computer nobody knows about the wall and the tablets.
            HealthLine(isGood = false, stringResource(R.string.room_health_server_down))
        } else if (health != null) {
            HealthLine(isGood = true, stringResource(R.string.room_health_server_ok))
            RoomLines(health)
        }
    }
}

@Composable
private fun RoomLines(health: RoomHealthDto) {
    HealthLine(
        isGood = health.wallConnected,
        words =
            stringResource(
                if (health.wallConnected) R.string.room_health_wall_ok else R.string.room_health_wall_down,
            ),
    )
    IconLine(R.drawable.ic_tab_tablets, stringResource(R.string.room_health_kid_tablets, health.kidTablets))
    IconLine(R.drawable.ic_tab_tablets, stringResource(R.string.room_health_manager_tablets, health.managerTablets))
    if (health.recentErrors.isEmpty()) {
        Hint(stringResource(R.string.room_health_no_errors), Modifier.padding(top = 10.dp))
    } else {
        PanelTitle(stringResource(R.string.room_health_errors), Modifier.padding(top = 10.dp))
        health.recentErrors.forEach { ErrorLine(it) }
    }
}

@Composable
private fun ErrorLine(error: RoomHealthErrorDto) {
    val clock = DateFormat.getTimeFormat(LocalContext.current)
    val time = clock.format(Date((error.recordedAt * 1_000).toLong()))
    Hint(stringResource(R.string.room_health_error_line, time, error.statusCode, error.path))
}

@Composable
private fun HealthLine(
    isGood: Boolean,
    words: String,
) {
    IconLine(
        icon = if (isGood) LookR.drawable.look_good else LookR.drawable.look_bad,
        words = words,
        color = if (isGood) GalaxyColors.good else GalaxyColors.warning,
    )
}

@Composable
private fun IconLine(
    @DrawableRes icon: Int,
    words: String,
    color: Color = GalaxyColors.text,
) {
    Row(
        verticalAlignment = Alignment.CenterVertically,
        horizontalArrangement = Arrangement.spacedBy(14.dp),
        modifier =
            Modifier
                .fillMaxWidth()
                .background(GalaxyColors.panel, RoundedCornerShape(22.dp))
                .padding(horizontal = 18.dp, vertical = 16.dp),
    ) {
        Icon(
            painter = painterResource(icon),
            contentDescription = null,
            tint = color,
            modifier = Modifier.size(26.dp),
        )
        Text(text = words, style = MaterialTheme.typography.titleSmall, color = color)
    }
}

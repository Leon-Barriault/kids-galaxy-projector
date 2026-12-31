package com.kidsgalaxy.manager.ui

import androidx.activity.compose.BackHandler
import androidx.annotation.StringRes
import androidx.compose.foundation.BorderStroke
import androidx.compose.foundation.background
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.ExperimentalLayoutApi
import androidx.compose.foundation.layout.FlowRow
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.heightIn
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material3.ButtonDefaults
import androidx.compose.material3.Icon
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.OutlinedButton
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.collectAsState
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.platform.LocalConfiguration
import androidx.compose.ui.platform.testTag
import androidx.compose.ui.res.painterResource
import androidx.compose.ui.res.stringResource
import androidx.compose.ui.semantics.contentDescription
import androidx.compose.ui.semantics.semantics
import androidx.compose.ui.unit.dp
import com.kidsgalaxy.look.GalaxyColors
import com.kidsgalaxy.look.GoldButton
import com.kidsgalaxy.look.QuietButton
import com.kidsgalaxy.look.TOUCH_TARGET
import com.kidsgalaxy.manager.QrMintError
import com.kidsgalaxy.manager.R
import com.kidsgalaxy.manager.TabletsUiState
import com.kidsgalaxy.manager.TabletsViewModel
import com.kidsgalaxy.manager.data.TabletDto
import java.time.OffsetDateTime
import java.time.ZoneId
import java.time.format.DateTimeFormatter
import java.time.format.FormatStyle

/** The tablets of the room by kind: add one, link one again, remove one, clear the removed ones. */
@Composable
internal fun TabletsTab(
    layout: ManagerLayout,
    viewModel: TabletsViewModel,
) {
    val state by viewModel.uiState.collectAsState()
    val sharing by viewModel.sharing.state.collectAsState()
    var leaving by remember { mutableStateOf<TabletDto?>(null) }
    val minted = state.minted
    val error = state.mintError
    val role = sharing.role
    BackHandler(enabled = role != null || minted != null || error != null, onBack = viewModel::backToList)

    if (role != null) {
        AddTablet(layout, role, sharing, state, viewModel)
    } else {
        OneColumn(layout) {
            when {
                minted != null ->
                    TabletCode(
                        layout = layout,
                        minted = minted,
                        secondsLeft = viewModel::secondsLeft,
                        isMinting = state.minting,
                        onNewCode = viewModel::renewCode,
                        onCancel = viewModel::backToList,
                    )
                error != null ->
                    CodeTrouble(error, state.minting, onRetry = viewModel::retry, onCancel = viewModel::backToList)
                else ->
                    TabletList(
                        layout = layout,
                        state = state,
                        onAdd = viewModel.sharing::open,
                        onRemove = { leaving = it },
                        onLinkAgain = { viewModel.relink(it.tabletId, it.role) },
                        onClearRemoved = viewModel::clearRemoved,
                    )
            }
        }
    }

    leaving?.let { tablet ->
        QuestionDialog(
            title = stringResource(R.string.tablet_remove_title),
            sentence = stringResource(R.string.tablet_remove_body, tablet.name),
            yes = stringResource(R.string.tablet_remove),
            no = stringResource(R.string.tablet_remove_keep),
            onYes = {
                viewModel.remove(tablet)
                leaving = null
            },
            onNo = { leaving = null },
        )
    }
}

@OptIn(ExperimentalLayoutApi::class)
@Composable
private fun TabletList(
    layout: ManagerLayout,
    state: TabletsUiState,
    onAdd: () -> Unit,
    onRemove: (TabletDto) -> Unit,
    onLinkAgain: (TabletDto) -> Unit,
    onClearRemoved: () -> Unit,
) {
    val tablets = state.tablets ?: return
    FlowRow(
        horizontalArrangement = Arrangement.SpaceBetween,
        verticalArrangement = Arrangement.spacedBy(10.dp),
        itemVerticalAlignment = Alignment.CenterVertically,
        modifier = Modifier.fillMaxWidth().padding(bottom = 8.dp),
    ) {
        ScreenTitle(layout, stringResource(R.string.tablets_title))
        GoldButton(
            onClick = onAdd,
            enabled = !state.minting,
            minHeight = 54.dp,
            textStyle = MaterialTheme.typography.titleMedium,
        ) {
            Text(stringResource(R.string.tablets_add))
        }
    }
    if (state.minting) Hint(stringResource(R.string.qr_minting))
    if (tablets.isEmpty()) Hint(stringResource(R.string.tablets_empty))
    val row: @Composable (TabletDto) -> Unit = { tablet ->
        TabletRow(
            tablet = tablet,
            isMinting = state.minting,
            onRemove = { onRemove(tablet) },
            onLinkAgain = { onLinkAgain(tablet) },
        )
    }
    val (linked, removed) = tablets.partition { it.isLinked }
    val (managers, others) = linked.partition { it.role == "manager" }
    TabletGroup(R.string.tablets_managers, R.string.tablets_managers_why, managers, row)
    TabletGroup(R.string.tablets_kids, R.string.tablets_kids_why, others, row)
    TabletGroup(R.string.tablets_removed, R.string.tablets_removed_why, removed, row)
    if (removed.isNotEmpty()) {
        QuietButton(onClick = onClearRemoved, textStyle = MaterialTheme.typography.titleSmall) {
            Text(stringResource(R.string.tablets_clear_removed))
        }
    }
}

@Composable
private fun TabletGroup(
    @StringRes title: Int,
    @StringRes why: Int,
    tablets: List<TabletDto>,
    row: @Composable (TabletDto) -> Unit,
) {
    if (tablets.isEmpty()) return
    Column(modifier = Modifier.padding(top = 10.dp)) {
        PanelTitle(stringResource(title))
        Hint(stringResource(why))
    }
    tablets.forEach { row(it) }
}

@Composable
private fun statusOf(tablet: TabletDto): String {
    if (!tablet.isLinked) return stringResource(R.string.tablet_status_removed)
    if (tablet.inUse == false) return stringResource(R.string.tablet_status_not_used)
    val lastSeen = tablet.lastSeenAt ?: return stringResource(R.string.tablet_status_linked)
    val locale = LocalConfiguration.current.locales[0]
    val whenOpened =
        remember(lastSeen, locale) {
            runCatching {
                OffsetDateTime
                    .parse(lastSeen)
                    .atZoneSameInstant(ZoneId.systemDefault())
                    .format(
                        DateTimeFormatter.ofLocalizedDateTime(FormatStyle.MEDIUM, FormatStyle.SHORT).withLocale(locale),
                    )
            }.getOrNull()
        } ?: return stringResource(R.string.tablet_status_linked)
    return stringResource(R.string.tablet_status_last_opened, whenOpened)
}

@Composable
private fun TabletRow(
    tablet: TabletDto,
    isMinting: Boolean,
    onRemove: () -> Unit,
    onLinkAgain: () -> Unit,
) {
    val isLinked = tablet.isLinked
    Row(
        verticalAlignment = Alignment.CenterVertically,
        horizontalArrangement = Arrangement.spacedBy(14.dp),
        modifier =
            Modifier
                .fillMaxWidth()
                .background(GalaxyColors.panel, RoundedCornerShape(22.dp))
                .padding(horizontal = 18.dp, vertical = 14.dp),
    ) {
        Icon(
            painter = painterResource(R.drawable.ic_tab_tablets),
            contentDescription = null,
            tint = GalaxyColors.softText,
            modifier = Modifier.size(26.dp),
        )
        Column(modifier = Modifier.weight(1f)) {
            Text(text = tablet.name, style = MaterialTheme.typography.titleMedium)
            tablet.deviceName?.let { Text(text = it, style = MaterialTheme.typography.bodyMedium) }
            Text(
                text = statusOf(tablet),
                style = MaterialTheme.typography.bodyMedium,
                color = if (isLinked) GalaxyColors.good else GalaxyColors.warning,
            )
        }
        // A list has many of these buttons. A screen reader says which tablet each one is for.
        if (isLinked) {
            val description = stringResource(R.string.tablet_remove_named, tablet.name)
            OutlinedButton(
                onClick = onRemove,
                colors = ButtonDefaults.outlinedButtonColors(contentColor = GalaxyColors.rose),
                border = BorderStroke(1.5.dp, GalaxyColors.rose.copy(alpha = 0.55f)),
                modifier = Modifier.heightIn(min = TOUCH_TARGET).semantics { contentDescription = description },
            ) {
                Text(text = stringResource(R.string.tablet_remove), style = MaterialTheme.typography.titleSmall)
            }
        } else {
            val description = stringResource(R.string.tablet_relink_named, tablet.name)
            QuietButton(
                onClick = onLinkAgain,
                enabled = !isMinting,
                textStyle = MaterialTheme.typography.titleSmall,
                modifier = Modifier.semantics { contentDescription = description },
            ) {
                Text(stringResource(R.string.tablet_relink))
            }
        }
    }
}

@Composable
internal fun CancelButton(onCancel: () -> Unit) {
    QuietButton(onClick = onCancel, textStyle = MaterialTheme.typography.titleSmall) {
        Text(stringResource(R.string.cancel))
    }
}

/** The code could not be made. Trying again asks for the same code. */
@Composable
private fun CodeTrouble(
    error: QrMintError,
    isMinting: Boolean,
    onRetry: () -> Unit,
    onCancel: () -> Unit,
) {
    Column(
        verticalArrangement = Arrangement.spacedBy(14.dp),
        modifier = Modifier.testTag(ManagerTestTags.QR_ERROR),
    ) {
        PanelTitle(mintErrorText(error))
        GoldButton(
            onClick = onRetry,
            enabled = !isMinting,
            minHeight = 54.dp,
            textStyle = MaterialTheme.typography.titleMedium,
        ) {
            Text(stringResource(R.string.qr_mint_retry))
        }
        CancelButton(onCancel)
    }
}

@Composable
internal fun mintErrorText(error: QrMintError): String =
    stringResource(
        when (error) {
            QrMintError.CertificateExpired -> R.string.qr_room_certificate_expired
            QrMintError.CertificatesUnavailable -> R.string.qr_certs_unavailable
            QrMintError.Network, is QrMintError.Server -> R.string.qr_mint_failed
        },
    )

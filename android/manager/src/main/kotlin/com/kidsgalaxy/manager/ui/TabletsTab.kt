package com.kidsgalaxy.manager.ui

import androidx.activity.compose.BackHandler
import androidx.compose.foundation.BorderStroke
import androidx.compose.foundation.background
import androidx.compose.foundation.clickable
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
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.collectAsState
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.saveable.rememberSaveable
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.platform.testTag
import androidx.compose.ui.res.painterResource
import androidx.compose.ui.res.stringResource
import androidx.compose.ui.semantics.Role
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

/** The tablets of the room: see them, add one with a code, link one again, remove one. */
@Composable
internal fun TabletsTab(
    layout: ManagerLayout,
    viewModel: TabletsViewModel,
) {
    val state by viewModel.uiState.collectAsState()
    var isChoosing by rememberSaveable { mutableStateOf(false) }
    var leaving by remember { mutableStateOf<TabletDto?>(null) }
    val minted = state.minted
    val error = state.mintError
    val goBack = {
        isChoosing = false
        viewModel.clearError()
        viewModel.cancelCode()
    }
    BackHandler(enabled = isChoosing || minted != null || error != null, onBack = goBack)
    LaunchedEffect(minted, error) {
        if (minted != null || error != null) isChoosing = false
    }

    OneColumn(layout) {
        when {
            minted != null ->
                TabletCode(
                    layout = layout,
                    minted = minted,
                    secondsLeft = viewModel::secondsLeft,
                    isMinting = state.minting,
                    onNewCode = viewModel::renewCode,
                    onCancel = goBack,
                )
            error != null -> CodeTrouble(error, state.minting, onRetry = viewModel::retry, onCancel = goBack)
            isChoosing ->
                WhichTablet(
                    layout = layout,
                    isMinting = state.minting,
                    onChoose = viewModel::mint,
                    onCancel = goBack,
                )
            else ->
                TabletList(
                    layout = layout,
                    state = state,
                    onAdd = { isChoosing = true },
                    onRemove = { leaving = it },
                    onLinkAgain = { viewModel.relink(it.tabletId, it.role) },
                )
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
    tablets.forEach { tablet ->
        TabletRow(
            tablet = tablet,
            isMinting = state.minting,
            onRemove = { onRemove(tablet) },
            onLinkAgain = { onLinkAgain(tablet) },
        )
    }
}

@Composable
private fun TabletRow(
    tablet: TabletDto,
    isMinting: Boolean,
    onRemove: () -> Unit,
    onLinkAgain: () -> Unit,
) {
    val isLinked = tablet.status == "linked"
    Row(
        verticalAlignment = Alignment.CenterVertically,
        horizontalArrangement = Arrangement.spacedBy(14.dp),
        modifier =
            Modifier
                .fillMaxWidth()
                .background(GalaxyColors.panel, RoundedCornerShape(22.dp))
                .padding(horizontal = 18.dp, vertical = 14.dp),
    ) {
        TabletIcon(Modifier.size(26.dp))
        Column(modifier = Modifier.weight(1f)) {
            Text(text = tablet.name, style = MaterialTheme.typography.titleMedium)
            Text(
                text = stringResource(if (isLinked) R.string.tablet_status_linked else R.string.tablet_status_removed),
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
private fun TabletIcon(modifier: Modifier) {
    Icon(
        painter = painterResource(R.drawable.ic_tab_tablets),
        contentDescription = null,
        tint = GalaxyColors.softText,
        modifier = modifier,
    )
}

/** One large button for each kind of tablet. */
@Composable
private fun WhichTablet(
    layout: ManagerLayout,
    isMinting: Boolean,
    onChoose: (role: String) -> Unit,
    onCancel: () -> Unit,
) {
    ScreenTitle(layout, stringResource(R.string.add_tablet_choose_title), Modifier.padding(bottom = 8.dp))
    KindOfTablet(
        name = stringResource(R.string.tablet_role_kid),
        sentence = stringResource(R.string.add_tablet_kid_hint),
        isEnabled = !isMinting,
        onChoose = { onChoose("kid") },
    )
    KindOfTablet(
        name = stringResource(R.string.tablet_role_manager),
        sentence = stringResource(R.string.add_tablet_manager_hint),
        isEnabled = !isMinting,
        onChoose = { onChoose("manager") },
    )
    if (isMinting) Hint(stringResource(R.string.qr_minting))
    CancelButton(onCancel)
}

@Composable
private fun KindOfTablet(
    name: String,
    sentence: String,
    isEnabled: Boolean,
    onChoose: () -> Unit,
) {
    Row(
        verticalAlignment = Alignment.CenterVertically,
        horizontalArrangement = Arrangement.spacedBy(18.dp),
        modifier =
            Modifier
                .fillMaxWidth()
                .clip(RoundedCornerShape(26.dp))
                .background(GalaxyColors.raised)
                .clickable(enabled = isEnabled, role = Role.Button, onClick = onChoose)
                .padding(horizontal = 22.dp, vertical = 20.dp),
    ) {
        TabletIcon(Modifier.size(38.dp))
        Column {
            Text(text = name, style = MaterialTheme.typography.titleMedium)
            Hint(sentence)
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
        PanelTitle(
            stringResource(
                when (error) {
                    QrMintError.CertificateExpired -> R.string.qr_room_certificate_expired
                    QrMintError.CertificatesUnavailable -> R.string.qr_certs_unavailable
                    QrMintError.Network, is QrMintError.Server -> R.string.qr_mint_failed
                },
            ),
        )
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

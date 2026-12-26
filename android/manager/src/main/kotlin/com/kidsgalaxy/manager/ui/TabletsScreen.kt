package com.kidsgalaxy.manager.ui

import android.graphics.BitmapFactory
import android.util.Base64
import androidx.compose.foundation.Image
import androidx.compose.foundation.background
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.BoxWithConstraints
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.heightIn
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.layout.widthIn
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.foundation.verticalScroll
import androidx.compose.material3.AlertDialog
import androidx.compose.material3.Button
import androidx.compose.material3.ButtonDefaults
import androidx.compose.material3.OutlinedButton
import androidx.compose.material3.Text
import androidx.compose.material3.TextButton
import androidx.compose.runtime.Composable
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.collectAsState
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableIntStateOf
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.rememberCoroutineScope
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.asImageBitmap
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.platform.testTag
import androidx.compose.ui.res.stringResource
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import androidx.lifecycle.viewmodel.compose.viewModel
import com.kidsgalaxy.connection.keepScreenSecure
import com.kidsgalaxy.manager.QrMintError
import com.kidsgalaxy.manager.R
import com.kidsgalaxy.manager.TabletsViewModel
import com.kidsgalaxy.manager.data.ApiFactory
import com.kidsgalaxy.manager.data.MintedTokenDto
import com.kidsgalaxy.manager.data.TabletDto
import kotlinx.coroutines.delay
import kotlinx.coroutines.launch

private val Card = Color(0xFF141A3A)
private val Cta = Color(0xFF4FC3F7)
private val OnCta = Color(0xFF00243A)
private val Linked = Color(0xFF81C784)
private val Removed = Color(0xFFE57373)
private val Warn = Color(0xFFFFB74D)
private val Muted = Color(0xFFB0BEC5)

@Composable
fun TabletsScreen(baseUrl: String) {
    val context = LocalContext.current
    val api = remember(baseUrl) { ApiFactory.create(context, baseUrl) }
    val tabletsViewModel: TabletsViewModel =
        viewModel(
            key = "tablets:$baseUrl",
            factory = TabletsViewModel.factory(api),
        )
    val tabletsState by tabletsViewModel.uiState.collectAsState()
    val minted = tabletsState.minted
    val scope = rememberCoroutineScope()
    var tablets by remember { mutableStateOf<List<TabletDto>>(emptyList()) }
    var choosing by remember { mutableStateOf(false) }
    var pendingRemove by remember { mutableStateOf<TabletDto?>(null) }
    var remaining by remember { mutableIntStateOf(0) }

    fun refresh() {
        scope.launch {
            val response = api.tablets()
            if (response.isSuccessful) {
                tablets = response.body()?.tablets.orEmpty()
            }
        }
    }

    LaunchedEffect(baseUrl) {
        refresh()
        while (true) {
            delay(2000)
            refresh()
        }
    }

    LaunchedEffect(minted) {
        val token = minted ?: return@LaunchedEffect
        remaining = token.ttlSeconds
        (context as? androidx.activity.ComponentActivity)?.keepScreenSecure(true)
        while (remaining > 0) {
            delay(1000)
            remaining -= 1
        }
    }

    TabletsScreenBody(
        tablets = tablets,
        minted = minted,
        mintError = tabletsState.mintError,
        minting = tabletsState.minting,
        remainingSeconds = remaining,
        choosing = choosing,
        pendingRemove = pendingRemove,
        onAdd = { if (!tabletsState.minting) choosing = true },
        onChooseKid = {
            choosing = false
            tabletsViewModel.mint("kid")
        },
        onChooseManager = {
            choosing = false
            tabletsViewModel.mint("manager")
        },
        onDismissChoose = { choosing = false },
        onRemove = { pendingRemove = it },
        onConfirmRemove = { tablet ->
            scope.launch {
                api.removeTablet(tablet.tabletId)
                pendingRemove = null
                refresh()
            }
        },
        onDismissRemove = { pendingRemove = null },
        onRelink = { tabletId, role -> tabletsViewModel.relink(tabletId, role) },
        onRetry = { tabletsViewModel.retry() },
        onDismissError = { tabletsViewModel.clearError() },
        onNewCode = { role -> tabletsViewModel.mint(role) },
        onCancelQr = { role ->
            scope.launch {
                api.cancelEnrollTokens(role)
                tabletsViewModel.clearMinted()
                (context as? androidx.activity.ComponentActivity)?.keepScreenSecure(false)
                refresh()
            }
        },
    )
}

@Composable
internal fun TabletsScreenBody(
    tablets: List<TabletDto>,
    minted: MintedTokenDto?,
    mintError: QrMintError?,
    minting: Boolean,
    remainingSeconds: Int,
    choosing: Boolean,
    pendingRemove: TabletDto?,
    onAdd: () -> Unit,
    onChooseKid: () -> Unit,
    onChooseManager: () -> Unit,
    onDismissChoose: () -> Unit,
    onRemove: (TabletDto) -> Unit,
    onConfirmRemove: (TabletDto) -> Unit,
    onDismissRemove: () -> Unit,
    onRelink: (String, String) -> Unit,
    onRetry: () -> Unit,
    onDismissError: () -> Unit,
    onNewCode: (String) -> Unit,
    onCancelQr: (String) -> Unit,
) {
    Box(Modifier.fillMaxSize()) {
        Column(
            modifier =
                Modifier
                    .fillMaxSize()
                    .padding(16.dp)
                    .verticalScroll(rememberScrollState()),
        ) {
            Column(Modifier.fillMaxWidth()) {
                Text(
                    stringResource(R.string.tablets_title),
                    color = Color.White,
                    fontSize = 22.sp,
                    fontWeight = FontWeight.Bold,
                )
                Spacer(Modifier.height(8.dp))
                Button(
                    onClick = onAdd,
                    enabled = !minting,
                    modifier =
                        Modifier
                            .fillMaxWidth()
                            .heightIn(min = 48.dp),
                    colors = ButtonDefaults.buttonColors(containerColor = Cta, contentColor = OnCta),
                ) {
                    Text(stringResource(R.string.tablets_add))
                }
            }
            Spacer(Modifier.height(12.dp))
            if (minting) {
                Text(stringResource(R.string.qr_minting), color = Muted)
                Spacer(Modifier.height(8.dp))
            }
            if (tablets.isEmpty()) {
                Text(stringResource(R.string.tablets_empty), color = Muted)
            }
            tablets.forEach { tablet ->
                Column(
                    modifier =
                        Modifier
                            .fillMaxWidth()
                            .padding(vertical = 6.dp)
                            .background(Card, RoundedCornerShape(16.dp))
                            .padding(16.dp),
                ) {
                    Text(tablet.name, color = Color.White, fontSize = 18.sp, fontWeight = FontWeight.Bold)
                    Text(
                        if (tablet.status == "linked") {
                            stringResource(R.string.tablet_status_linked)
                        } else {
                            stringResource(R.string.tablet_status_removed)
                        },
                        color = if (tablet.status == "linked") Linked else Removed,
                    )
                    Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                        if (tablet.status == "linked") {
                            OutlinedButton(
                                onClick = { onRemove(tablet) },
                                modifier = Modifier.heightIn(min = 48.dp),
                            ) {
                                Text(stringResource(R.string.tablet_remove), color = Removed)
                            }
                        } else {
                            Button(
                                onClick = { onRelink(tablet.tabletId, tablet.role) },
                                enabled = !minting,
                                modifier = Modifier.heightIn(min = 48.dp),
                                colors = ButtonDefaults.buttonColors(containerColor = Cta, contentColor = OnCta),
                            ) {
                                Text(stringResource(R.string.tablet_relink))
                            }
                        }
                    }
                }
            }
        }

        if (choosing) {
            AlertDialog(
                onDismissRequest = onDismissChoose,
                title = { Text(stringResource(R.string.add_tablet_choose_title)) },
                text = {
                    Column {
                        Text(stringResource(R.string.add_tablet_kid_hint), color = Muted)
                        Spacer(Modifier.height(8.dp))
                        Text(stringResource(R.string.add_tablet_manager_hint), color = Muted)
                    }
                },
                confirmButton = {
                    TextButton(onClick = onChooseKid, enabled = !minting) {
                        Text(stringResource(R.string.tablet_role_kid))
                    }
                },
                dismissButton = {
                    TextButton(onClick = onChooseManager, enabled = !minting) {
                        Text(stringResource(R.string.tablet_role_manager))
                    }
                },
            )
        }

        pendingRemove?.let { tablet ->
            AlertDialog(
                onDismissRequest = onDismissRemove,
                title = { Text(stringResource(R.string.tablet_remove_title)) },
                text = { Text(stringResource(R.string.tablet_remove_body)) },
                confirmButton = {
                    TextButton(onClick = { onConfirmRemove(tablet) }) {
                        Text(stringResource(R.string.tablet_remove_confirm))
                    }
                },
                dismissButton = {
                    TextButton(onClick = onDismissRemove) {
                        Text(stringResource(R.string.tablet_remove_keep))
                    }
                },
            )
        }

        mintError?.let { error ->
            Column(
                modifier =
                    Modifier
                        .fillMaxSize()
                        .background(Color(0xFF0A0E2A))
                        .padding(24.dp)
                        .testTag("qr-error-panel"),
                horizontalAlignment = Alignment.CenterHorizontally,
                verticalArrangement = Arrangement.Center,
            ) {
                Text(
                    stringResource(qrMintErrorMessage(error)),
                    color = Color.White,
                    fontSize = 20.sp,
                    fontWeight = FontWeight.Bold,
                )
                Spacer(Modifier.height(16.dp))
                Button(
                    onClick = onRetry,
                    enabled = !minting,
                    modifier = Modifier.heightIn(min = 56.dp).widthIn(min = 200.dp),
                    colors = ButtonDefaults.buttonColors(containerColor = Cta, contentColor = OnCta),
                ) {
                    Text(stringResource(R.string.qr_mint_retry))
                }
                Spacer(Modifier.height(8.dp))
                OutlinedButton(
                    onClick = onDismissError,
                    modifier = Modifier.heightIn(min = 48.dp),
                ) {
                    Text(stringResource(R.string.cancel), color = Color.White)
                }
            }
        }

        minted?.let { token ->
            val expired = remainingSeconds <= 0
            BoxWithConstraints(
                modifier =
                    Modifier
                        .fillMaxSize()
                        .background(Color(0xFF0A0E2A))
                        .testTag("qr-overlay"),
            ) {
                val qrSize = minOf(280.dp, maxWidth - 64.dp)
                Column(
                    modifier =
                        Modifier
                            .fillMaxSize()
                            .verticalScroll(rememberScrollState())
                            .padding(16.dp),
                    horizontalAlignment = Alignment.CenterHorizontally,
                ) {
                    Text(
                        if (token.role == "kid") {
                            stringResource(R.string.qr_title_kid)
                        } else {
                            stringResource(R.string.qr_title_manager)
                        },
                        color = Color.White,
                        fontSize = 22.sp,
                        fontWeight = FontWeight.Bold,
                    )
                    Spacer(Modifier.height(16.dp))
                    if (expired) {
                        Column(
                            modifier =
                                Modifier
                                    .size(qrSize)
                                    .background(Card, RoundedCornerShape(24.dp)),
                            verticalArrangement = Arrangement.Center,
                            horizontalAlignment = Alignment.CenterHorizontally,
                        ) {
                            Text("🕒", fontSize = 48.sp)
                            Text(stringResource(R.string.qr_expired_short), color = Color.White, fontSize = 22.sp)
                            Text(stringResource(R.string.qr_expired_body), color = Muted)
                        }
                    } else {
                        val bytes = Base64.decode(token.qrPngBase64, Base64.DEFAULT)
                        val bitmap = BitmapFactory.decodeByteArray(bytes, 0, bytes.size)
                        if (bitmap != null) {
                            Image(
                                bitmap = bitmap.asImageBitmap(),
                                contentDescription = stringResource(R.string.qr_single_use),
                                modifier =
                                    Modifier
                                        .background(Color.White, RoundedCornerShape(24.dp))
                                        .size(qrSize)
                                        .padding(16.dp),
                            )
                        } else {
                            Text(stringResource(R.string.qr_expired_body), color = Muted)
                        }
                    }
                    Spacer(Modifier.height(12.dp))
                    val minutes = remainingSeconds / 60
                    val seconds = (remainingSeconds % 60).toString().padStart(2, '0')
                    Text(
                        stringResource(R.string.qr_expires_in, "$minutes:$seconds"),
                        color = if (remainingSeconds <= 60) Warn else Color(0xFFFFD54F),
                    )
                    Text(stringResource(R.string.qr_single_use), color = Muted)
                    Spacer(Modifier.height(16.dp))
                    Button(
                        onClick = { onNewCode(token.role) },
                        enabled = !minting,
                        modifier = Modifier.heightIn(min = 56.dp).widthIn(min = 200.dp),
                        colors = ButtonDefaults.buttonColors(containerColor = Cta, contentColor = OnCta),
                    ) {
                        Text(stringResource(R.string.qr_new_code))
                    }
                    OutlinedButton(
                        onClick = { onCancelQr(token.role) },
                        modifier = Modifier.heightIn(min = 48.dp),
                    ) {
                        Text(stringResource(R.string.cancel), color = Color.White)
                    }
                }
            }
        }
    }
}

private fun qrMintErrorMessage(error: QrMintError): Int =
    when (error) {
        QrMintError.CertificateExpired -> R.string.qr_room_certificate_expired
        QrMintError.CertificatesUnavailable -> R.string.qr_certs_unavailable
        QrMintError.Network, is QrMintError.Server -> R.string.qr_mint_failed
    }

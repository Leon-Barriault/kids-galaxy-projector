package com.kidsgalaxy.connection

import android.Manifest
import android.content.Context
import android.content.Intent
import android.content.pm.PackageManager
import android.net.Uri
import android.provider.Settings
import android.view.WindowManager
import androidx.activity.ComponentActivity
import androidx.activity.compose.BackHandler
import androidx.activity.compose.rememberLauncherForActivityResult
import androidx.activity.result.contract.ActivityResultContracts
import androidx.compose.foundation.Image
import androidx.compose.foundation.background
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.safeDrawingPadding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.layout.widthIn
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.foundation.verticalScroll
import androidx.compose.material3.CircularProgressIndicator
import androidx.compose.material3.Icon
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.DisposableEffect
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.platform.testTag
import androidx.compose.ui.res.painterResource
import androidx.compose.ui.res.stringResource
import androidx.compose.ui.semantics.heading
import androidx.compose.ui.semantics.semantics
import androidx.compose.ui.text.style.TextAlign
import androidx.compose.ui.unit.dp
import androidx.core.content.ContextCompat
import androidx.lifecycle.compose.LifecycleResumeEffect
import com.kidsgalaxy.look.GalaxyColors
import com.kidsgalaxy.look.GalaxySky
import com.kidsgalaxy.look.GoldButton
import com.kidsgalaxy.look.QuietButton
import kotlinx.coroutines.CancellationException
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.withContext
import com.kidsgalaxy.look.R as LookR

private sealed class EnrollUi {
    data object Welcome : EnrollUi()

    /** The adult compares this number with the one on the manager page. */
    data class Compare(
        val number: String,
    ) : EnrollUi()

    data object Scan : EnrollUi()

    data object CameraNeeded : EnrollUi()

    data object CameraSettings : EnrollUi()

    data object Linking : EnrollUi()

    data object Linked : EnrollUi()

    data class Message(
        val titleRes: Int,
        val bodyRes: Int = 0,
        val bodyArg: String? = null,
        val primaryRes: Int = R.string.scan_again,
        val secondaryRes: Int = 0,
        val retryable: Boolean = false,
        val startOver: Boolean = false,
    ) : EnrollUi()

    data class ConfirmReplace(
        val payload: QrPayload,
    ) : EnrollUi()
}

/**
 * Links this tablet to the room with the code on the manager tablet or on the computer.
 *
 * [removed] is a tablet that the room refuses. A tablet that is linked and works has [onKeep]: it
 * looks for the new code at once, and goes back to its room when nobody wants to replace the link.
 * With [otherRoom] it says first that the room here is not its own, and looks for this room as well.
 * A tablet without a link also looks for its room by itself: [roomJoin] finds it, and an adult compares a
 * number. [scanner] looks for the code. The tests use ones that need no network and no camera.
 */
@Composable
fun TabletEnrollmentFlow(
    expectedRole: String,
    wifiName: String = "KidsGalaxy",
    removed: Boolean = false,
    otherRoom: Boolean = false,
    onKeep: (() -> Unit)? = null,
    onLinked: () -> Unit,
    roomJoin: RoomJoin? = null,
    scanner: @Composable (onCancel: () -> Unit, onCode: (String) -> Unit) -> Unit = { onCancel, onCode ->
        QrScanPane(onCancel, onCode)
    },
) {
    val context = LocalContext.current
    DisposableEffect(Unit) {
        (context as? ComponentActivity)?.keepScreenSecure(true)
        onDispose { (context as? ComponentActivity)?.keepScreenSecure(false) }
    }
    var ui by remember {
        mutableStateOf<EnrollUi>(if (onKeep == null || otherRoom) EnrollUi.Welcome else context.lookForCode())
    }
    var lastPayload by remember { mutableStateOf<QrPayload?>(null) }
    val leave: () -> Unit = onKeep?.takeUnless { otherRoom } ?: { ui = EnrollUi.Welcome }
    val keepButton: @Composable () -> Unit = {
        if (onKeep != null) SecondaryButton(stringResource(R.string.cancel), onKeep)
    }
    if (onKeep != null) BackHandler(onBack = onKeep)
    val permission =
        rememberLauncherForActivityResult(ActivityResultContracts.RequestPermission()) { granted ->
            ui = if (granted) EnrollUi.Scan else EnrollUi.CameraSettings
        }
    // Whoever allowed the camera in the settings goes on with the code.
    LifecycleResumeEffect(Unit) {
        if (ui == EnrollUi.CameraSettings && context.mayUseCamera()) ui = EnrollUi.Scan
        onPauseOrDispose {}
    }
    val isKid = expectedRole == "kid"
    val finder = remember { roomJoin ?: AndroidRoomJoin(context) }
    val looksForRoom = (onKeep == null || otherRoom) && (ui == EnrollUi.Welcome || ui is EnrollUi.Compare)
    LaunchedEffect(looksForRoom) {
        if (!looksForRoom) return@LaunchedEffect
        ui =
            try {
                when (finder.join(expectedRole) { number -> ui = EnrollUi.Compare(number) }) {
                    JoinAnswer.LINKED -> EnrollUi.Linked
                    JoinAnswer.REFUSED -> startOver(R.string.join_refused_title, R.string.join_refused_body)
                    else -> startOver(R.string.join_gone_title, R.string.join_gone_body)
                }
            } catch (stopped: CancellationException) {
                throw stopped
            } catch (_: Exception) {
                startOver(R.string.linking_interrupted_title, R.string.join_gone_body)
            }
    }

    Box(Modifier.fillMaxSize()) {
        GalaxySky()
        when (val state = ui) {
            EnrollUi.Welcome ->
                LinkingCard(
                    title =
                        stringResource(
                            when {
                                otherRoom -> R.string.other_room_title
                                removed -> R.string.removed_title
                                else -> R.string.welcome_title
                            },
                        ),
                    sentence =
                        stringResource(
                            when {
                                otherRoom -> R.string.other_room_body
                                !removed && isKid -> R.string.welcome_find_kid
                                !removed -> R.string.welcome_find_manager
                                isKid -> R.string.removed_body_kid
                                else -> R.string.removed_body_manager
                            },
                        ),
                    sign = { PlanetSign() },
                ) {
                    PrimaryButton(
                        stringResource(if (removed && isKid) R.string.removed_relink_adult else R.string.scan_qr),
                    ) {
                        ui = context.lookForCode()
                    }
                    if (otherRoom && onKeep != null) {
                        SecondaryButton(stringResource(R.string.other_room_keep), onKeep)
                    }
                }
            is EnrollUi.Compare ->
                LinkingCard(
                    title = stringResource(R.string.join_compare_title),
                    sentence = stringResource(R.string.join_compare_body),
                    sign = { JoinDigits(state.number) },
                ) {
                    SecondaryButton(stringResource(R.string.join_use_code)) { ui = context.lookForCode() }
                }
            EnrollUi.CameraNeeded ->
                LinkingCard(
                    title = stringResource(R.string.camera_needed_title),
                    sentence = stringResource(R.string.camera_needed_body),
                ) {
                    PrimaryButton(stringResource(R.string.camera_allow)) {
                        permission.launch(Manifest.permission.CAMERA)
                    }
                    keepButton()
                }
            EnrollUi.CameraSettings ->
                LinkingCard(
                    title = stringResource(R.string.camera_needed_title),
                    sentence = stringResource(R.string.camera_settings_body),
                ) {
                    PrimaryButton(stringResource(R.string.camera_open_settings)) {
                        context.startActivity(
                            Intent(Settings.ACTION_APPLICATION_DETAILS_SETTINGS).apply {
                                data = Uri.fromParts("package", context.packageName, null)
                            },
                        )
                    }
                    keepButton()
                }
            EnrollUi.Scan ->
                scanner(
                    leave,
                    { raw ->
                        val payload = QrPayload.parse(raw)
                        if (payload == null) {
                            ui = EnrollUi.Message(titleRes = R.string.qr_unknown_title)
                        } else if (payload.role != expectedRole) {
                            ui = codeFor(payload.role)
                        } else if (onKeep != null) {
                            ui = EnrollUi.ConfirmReplace(payload)
                        } else {
                            lastPayload = payload
                            ui = EnrollUi.Linking
                        }
                    },
                )
            is EnrollUi.ConfirmReplace ->
                LinkingCard(
                    title = stringResource(R.string.already_linked_title),
                    sentence = stringResource(R.string.already_linked_body),
                ) {
                    PrimaryButton(stringResource(R.string.already_linked_replace)) {
                        lastPayload = state.payload
                        ui = EnrollUi.Linking
                    }
                    SecondaryButton(stringResource(R.string.already_linked_keep), onKeep ?: leave)
                }
            EnrollUi.Linking -> {
                LinkingCard(
                    title = stringResource(R.string.linking_progress),
                    sign = { CircularProgressIndicator(Modifier.size(SignSize)) },
                )
                LaunchedEffect(lastPayload) {
                    val payload = lastPayload ?: return@LaunchedEffect
                    val result =
                        withContext(Dispatchers.IO) {
                            runCatching {
                                EnrollmentClient(context).enroll(
                                    payload = payload,
                                    expectedRole = expectedRole,
                                    replaceExisting = EnrollmentStore(context).isEnrolled(),
                                )
                            }
                        }
                    ui =
                        result.fold(
                            onSuccess = { EnrollUi.Linked },
                            onFailure = { error ->
                                whyNotLinked((error as? EnrollmentException)?.failure, isKid, wifiName)
                            },
                        )
                }
            }
            EnrollUi.Linked ->
                LinkingCard(
                    title = stringResource(R.string.linked_title),
                    sentence =
                        stringResource(if (isKid) R.string.linked_body_kid else R.string.linked_body_manager),
                    sign = { GoodSign() },
                ) {
                    PrimaryButton(stringResource(R.string.linked_start), onClick = onLinked)
                }
            is EnrollUi.Message ->
                LinkingCard(
                    title = stringResource(state.titleRes),
                    sentence =
                        when {
                            state.bodyRes == 0 -> null
                            state.bodyArg == null -> stringResource(state.bodyRes)
                            else -> stringResource(state.bodyRes, state.bodyArg)
                        },
                    sign = { WarningSign() },
                ) {
                    PrimaryButton(stringResource(state.primaryRes)) {
                        ui =
                            when {
                                state.startOver -> EnrollUi.Welcome
                                state.retryable && lastPayload != null -> EnrollUi.Linking
                                else -> EnrollUi.Scan
                            }
                    }
                    if (state.secondaryRes != 0) {
                        SecondaryButton(stringResource(state.secondaryRes)) { ui = EnrollUi.Scan }
                    }
                    keepButton()
                }
        }
    }
}

private fun Context.mayUseCamera(): Boolean =
    ContextCompat.checkSelfPermission(this, Manifest.permission.CAMERA) == PackageManager.PERMISSION_GRANTED

private fun Context.lookForCode(): EnrollUi = if (mayUseCamera()) EnrollUi.Scan else EnrollUi.CameraNeeded

private fun startOver(
    titleRes: Int,
    bodyRes: Int,
) = EnrollUi.Message(titleRes, bodyRes, primaryRes = R.string.retry, startOver = true)

/** The code is a good one, but it belongs to the other kind of tablet. */
private fun codeFor(role: String): EnrollUi.Message =
    if (role == "manager") {
        EnrollUi.Message(R.string.wrong_role_manager_title, R.string.wrong_role_manager_body)
    } else {
        EnrollUi.Message(R.string.wrong_role_kid_title, R.string.wrong_role_kid_body)
    }

private fun whyNotLinked(
    failure: EnrollmentFailure?,
    isKid: Boolean,
    wifiName: String,
): EnrollUi.Message =
    when (failure) {
        EnrollmentFailure.EXPIRED ->
            EnrollUi.Message(R.string.qr_expired_title, R.string.qr_scan_expired_body)
        EnrollmentFailure.USED ->
            EnrollUi.Message(R.string.qr_used_title, R.string.qr_used_body)
        EnrollmentFailure.WRONG_ROLE -> codeFor(if (isKid) "manager" else "kid")
        EnrollmentFailure.CLOCK ->
            EnrollUi.Message(
                titleRes = R.string.clock_error_title,
                bodyRes = R.string.clock_error_body,
                primaryRes = R.string.retry,
                retryable = true,
            )
        EnrollmentFailure.UNKNOWN_CODE ->
            EnrollUi.Message(R.string.qr_rejected_title, R.string.qr_rejected_body)
        EnrollmentFailure.NETWORK ->
            EnrollUi.Message(
                titleRes = R.string.galaxy_not_found_title,
                bodyRes = R.string.galaxy_not_found_body,
                bodyArg = wifiName,
                primaryRes = R.string.retry,
                secondaryRes = R.string.scan_other_code,
                retryable = true,
            )
        else ->
            EnrollUi.Message(
                titleRes = R.string.linking_interrupted_title,
                bodyRes = R.string.linking_interrupted_body,
                primaryRes = R.string.retry,
                secondaryRes = R.string.scan_other_code,
                retryable = true,
            )
    }

internal object EnrollmentTestTags {
    const val PRIMARY_BUTTON = "enrollment_primary_button"
    const val SECONDARY_BUTTON = "enrollment_secondary_button"
}

/** One thing at a time, in the middle of the sky. */
@Composable
private fun LinkingCard(
    title: String,
    sentence: String? = null,
    sign: @Composable () -> Unit = {},
    buttons: @Composable () -> Unit = {},
) {
    Box(
        contentAlignment = Alignment.Center,
        modifier = Modifier.fillMaxSize().safeDrawingPadding().padding(16.dp),
    ) {
        Column(
            horizontalAlignment = Alignment.CenterHorizontally,
            verticalArrangement = Arrangement.spacedBy(14.dp),
            modifier =
                Modifier
                    .widthIn(max = 560.dp)
                    .fillMaxWidth()
                    .clip(RoundedCornerShape(32.dp))
                    .background(GalaxyColors.panel.copy(alpha = 0.9f))
                    .verticalScroll(rememberScrollState())
                    .padding(horizontal = 24.dp, vertical = 28.dp),
        ) {
            sign()
            Text(
                text = title,
                style = MaterialTheme.typography.headlineMedium,
                textAlign = TextAlign.Center,
                modifier = Modifier.semantics { heading() },
            )
            if (sentence != null) {
                Text(
                    text = sentence,
                    style = MaterialTheme.typography.bodyLarge,
                    color = GalaxyColors.softText,
                    textAlign = TextAlign.Center,
                    modifier = Modifier.padding(bottom = 8.dp),
                )
            }
            buttons()
        }
    }
}

private val SignSize = 72.dp

@Composable
private fun JoinDigits(number: String) {
    Text(
        text = "${number.take(3)} ${number.drop(3)}",
        style = MaterialTheme.typography.displayLarge,
        color = GalaxyColors.gold,
        textAlign = TextAlign.Center,
        maxLines = 1,
    )
}

@Composable
private fun PlanetSign() {
    Image(
        painter = painterResource(LookR.drawable.look_planet),
        contentDescription = null,
        modifier = Modifier.size(SignSize),
    )
}

@Composable
private fun GoodSign() {
    Icon(
        painter = painterResource(LookR.drawable.look_good),
        contentDescription = null,
        tint = GalaxyColors.good,
        modifier = Modifier.size(SignSize),
    )
}

@Composable
private fun WarningSign() {
    Icon(
        painter = painterResource(LookR.drawable.look_bad),
        contentDescription = null,
        tint = GalaxyColors.warning,
        modifier = Modifier.size(SignSize),
    )
}

@Composable
private fun PrimaryButton(
    label: String,
    onClick: () -> Unit,
) {
    GoldButton(
        onClick = onClick,
        textStyle = MaterialTheme.typography.titleLarge,
        modifier = Modifier.fillMaxWidth().testTag(EnrollmentTestTags.PRIMARY_BUTTON),
    ) {
        Text(label, textAlign = TextAlign.Center)
    }
}

@Composable
private fun SecondaryButton(
    label: String,
    onClick: () -> Unit,
) {
    QuietButton(
        onClick = onClick,
        minHeight = 56.dp,
        modifier = Modifier.fillMaxWidth().testTag(EnrollmentTestTags.SECONDARY_BUTTON),
    ) {
        Text(label, textAlign = TextAlign.Center)
    }
}

fun ComponentActivity.keepScreenSecure(enabled: Boolean) {
    if (enabled) {
        window.addFlags(WindowManager.LayoutParams.FLAG_SECURE)
    } else {
        window.clearFlags(WindowManager.LayoutParams.FLAG_SECURE)
    }
}

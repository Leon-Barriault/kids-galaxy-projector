package com.kidsgalaxy.connection

import android.Manifest
import android.content.Intent
import android.content.pm.PackageManager
import android.net.Uri
import android.provider.Settings
import android.view.WindowManager
import androidx.activity.ComponentActivity
import androidx.activity.compose.rememberLauncherForActivityResult
import androidx.activity.result.contract.ActivityResultContracts
import androidx.camera.core.CameraSelector
import androidx.camera.core.ImageAnalysis
import androidx.camera.core.ImageProxy
import androidx.camera.lifecycle.ProcessCameraProvider
import androidx.camera.view.PreviewView
import androidx.compose.foundation.Canvas
import androidx.compose.foundation.background
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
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
import androidx.compose.material3.Button
import androidx.compose.material3.ButtonDefaults
import androidx.compose.material3.OutlinedButton
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.geometry.Offset
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.platform.testTag
import androidx.compose.ui.res.stringResource
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.style.TextAlign
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import androidx.compose.ui.viewinterop.AndroidView
import androidx.core.content.ContextCompat
import androidx.lifecycle.compose.LocalLifecycleOwner
import com.google.zxing.BinaryBitmap
import com.google.zxing.MultiFormatReader
import com.google.zxing.PlanarYUVLuminanceSource
import com.google.zxing.common.HybridBinarizer
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.delay
import kotlinx.coroutines.withContext
import java.util.concurrent.Executors
import kotlin.random.Random

private val Card = Color(0xFF141A3A)
private val Cta = Color(0xFF4FC3F7)
private val OnCta = Color(0xFF00243A)
private val TextMain = Color(0xFFE8F0FF)
private val TextMuted = Color(0xFFB0BEC5)
private val Success = Color(0xFF81C784)
private val Warn = Color(0xFFFFB74D)

private sealed class EnrollUi {
    data object Welcome : EnrollUi()

    data object Scan : EnrollUi()

    data object CameraNeeded : EnrollUi()

    data object CameraSettings : EnrollUi()

    data object Linking : EnrollUi()

    data object Linked : EnrollUi()

    data class Message(
        val titleRes: Int,
        val bodyRes: Int = 0,
        val bodyArg: String? = null,
        val primaryRes: Int,
        val secondaryRes: Int = 0,
        val retryable: Boolean = false,
    ) : EnrollUi()

    data class ConfirmReplace(
        val payload: QrPayload,
    ) : EnrollUi()
}

@Composable
fun EnrollmentSpaceBackdrop(modifier: Modifier = Modifier) {
    val stars =
        remember {
            val random = Random(7)
            List(70) {
                Triple(random.nextFloat(), random.nextFloat(), 0.35f + random.nextFloat() * 0.55f)
            }
        }
    Canvas(modifier = modifier.fillMaxSize()) {
        drawRect(Color(0xFF070B22))
        stars.forEach { star ->
            drawCircle(
                color = Color.White.copy(alpha = star.third),
                radius = 2.2f,
                center = Offset(star.first * size.width, star.second * size.height),
            )
        }
    }
}

@Composable
fun TabletEnrollmentFlow(
    expectedRole: String,
    wifiName: String = "KidsGalaxy",
    removed: Boolean = false,
    onLinked: () -> Unit,
) {
    val context = LocalContext.current
    androidx.compose.runtime.DisposableEffect(Unit) {
        (context as? ComponentActivity)?.keepScreenSecure(true)
        onDispose { (context as? ComponentActivity)?.keepScreenSecure(false) }
    }
    var ui by remember { mutableStateOf<EnrollUi>(if (removed) EnrollUi.Welcome else EnrollUi.Welcome) }
    var lastPayload by remember { mutableStateOf<QrPayload?>(null) }
    val permission =
        rememberLauncherForActivityResult(ActivityResultContracts.RequestPermission()) { granted ->
            ui = if (granted) EnrollUi.Scan else EnrollUi.CameraSettings
        }

    Box(Modifier.fillMaxSize()) {
        EnrollmentSpaceBackdrop()
        when (val state = ui) {
            EnrollUi.Welcome ->
                CenterCard {
                    Text(
                        text =
                            if (removed) {
                                stringResource(R.string.removed_title)
                            } else {
                                stringResource(R.string.welcome_title)
                            },
                        color = TextMain,
                        fontSize = 28.sp,
                        fontWeight = FontWeight.Bold,
                        textAlign = TextAlign.Center,
                    )
                    Spacer(Modifier.height(12.dp))
                    Text(
                        text =
                            if (removed && expectedRole == "kid") {
                                stringResource(R.string.removed_body_kid)
                            } else if (removed) {
                                stringResource(R.string.removed_body_manager)
                            } else {
                                stringResource(R.string.welcome_body)
                            },
                        color = TextMuted,
                        fontSize = 16.sp,
                        textAlign = TextAlign.Center,
                    )
                    Spacer(Modifier.height(24.dp))
                    PrimaryButton(
                        label =
                            if (removed && expectedRole == "kid") {
                                stringResource(R.string.removed_relink_adult)
                            } else if (removed) {
                                stringResource(R.string.scan_qr)
                            } else {
                                stringResource(R.string.scan_qr)
                            },
                    ) {
                        val granted =
                            ContextCompat.checkSelfPermission(context, Manifest.permission.CAMERA) ==
                                PackageManager.PERMISSION_GRANTED
                        ui =
                            if (granted) {
                                EnrollUi.Scan
                            } else {
                                EnrollUi.CameraNeeded
                            }
                    }
                }
            EnrollUi.CameraNeeded ->
                CenterCard {
                    Text(
                        stringResource(R.string.camera_needed_title),
                        color = TextMain,
                        fontSize = 22.sp,
                        fontWeight = FontWeight.Bold,
                    )
                    Spacer(Modifier.height(12.dp))
                    Text(stringResource(R.string.camera_needed_body), color = TextMuted, fontSize = 16.sp)
                    Spacer(Modifier.height(24.dp))
                    PrimaryButton(stringResource(R.string.camera_allow)) {
                        permission.launch(Manifest.permission.CAMERA)
                    }
                }
            EnrollUi.CameraSettings ->
                CenterCard {
                    Text(
                        stringResource(R.string.camera_needed_title),
                        color = TextMain,
                        fontSize = 22.sp,
                        fontWeight = FontWeight.Bold,
                    )
                    Spacer(Modifier.height(12.dp))
                    Text(stringResource(R.string.camera_settings_body), color = TextMuted, fontSize = 16.sp)
                    Spacer(Modifier.height(24.dp))
                    PrimaryButton(stringResource(R.string.camera_open_settings)) {
                        context.startActivity(
                            Intent(Settings.ACTION_APPLICATION_DETAILS_SETTINGS).apply {
                                data = Uri.fromParts("package", context.packageName, null)
                            },
                        )
                    }
                }
            EnrollUi.Scan ->
                QrScanPane(
                    onCancel = { ui = EnrollUi.Welcome },
                    onCode = { raw ->
                        val payload = QrPayload.parse(raw)
                        if (payload == null) {
                            ui =
                                EnrollUi.Message(
                                    titleRes = R.string.qr_unknown_title,
                                    primaryRes = R.string.scan_again,
                                )
                        } else if (payload.role != expectedRole) {
                            ui =
                                if (payload.role == "manager") {
                                    EnrollUi.Message(
                                        titleRes = R.string.wrong_role_manager_title,
                                        bodyRes = R.string.wrong_role_manager_body,
                                        primaryRes = R.string.scan_again,
                                    )
                                } else {
                                    EnrollUi.Message(
                                        titleRes = R.string.wrong_role_kid_title,
                                        bodyRes = R.string.wrong_role_kid_body,
                                        primaryRes = R.string.scan_again,
                                    )
                                }
                        } else if (EnrollmentStore(context).isEnrolled()) {
                            ui = EnrollUi.ConfirmReplace(payload)
                        } else {
                            lastPayload = payload
                            ui = EnrollUi.Linking
                        }
                    },
                )
            is EnrollUi.ConfirmReplace ->
                CenterCard {
                    Text(
                        stringResource(R.string.already_linked_title),
                        color = TextMain,
                        fontSize = 22.sp,
                        fontWeight = FontWeight.Bold,
                    )
                    Spacer(Modifier.height(12.dp))
                    Text(stringResource(R.string.already_linked_body), color = TextMuted, fontSize = 16.sp)
                    Spacer(Modifier.height(24.dp))
                    PrimaryButton(stringResource(R.string.already_linked_replace)) {
                        lastPayload = state.payload
                        ui = EnrollUi.Linking
                    }
                    Spacer(Modifier.height(12.dp))
                    SecondaryButton(stringResource(R.string.already_linked_keep)) { ui = EnrollUi.Welcome }
                }
            EnrollUi.Linking -> {
                CenterCard {
                    Text(
                        stringResource(R.string.linking_progress),
                        color = TextMain,
                        fontSize = 22.sp,
                        fontWeight = FontWeight.Bold,
                    )
                }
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
                                val failure = (error as? EnrollmentException)?.failure
                                when (failure) {
                                    EnrollmentFailure.EXPIRED ->
                                        EnrollUi.Message(
                                            titleRes = R.string.qr_expired_title,
                                            bodyRes = R.string.qr_scan_expired_body,
                                            primaryRes = R.string.scan_again,
                                        )
                                    EnrollmentFailure.USED ->
                                        EnrollUi.Message(
                                            titleRes = R.string.qr_used_title,
                                            bodyRes = R.string.qr_used_body,
                                            primaryRes = R.string.scan_again,
                                        )
                                    EnrollmentFailure.WRONG_ROLE ->
                                        if (expectedRole == "manager") {
                                            EnrollUi.Message(
                                                titleRes = R.string.wrong_role_kid_title,
                                                bodyRes = R.string.wrong_role_kid_body,
                                                primaryRes = R.string.scan_again,
                                            )
                                        } else {
                                            EnrollUi.Message(
                                                titleRes = R.string.wrong_role_manager_title,
                                                bodyRes = R.string.wrong_role_manager_body,
                                                primaryRes = R.string.scan_again,
                                            )
                                        }
                                    EnrollmentFailure.CLOCK ->
                                        EnrollUi.Message(
                                            titleRes = R.string.clock_error_title,
                                            bodyRes = R.string.clock_error_body,
                                            primaryRes = R.string.retry,
                                            retryable = true,
                                        )
                                    EnrollmentFailure.UNKNOWN_CODE ->
                                        EnrollUi.Message(
                                            titleRes = R.string.qr_rejected_title,
                                            bodyRes = R.string.qr_rejected_body,
                                            primaryRes = R.string.scan_again,
                                        )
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
                            },
                        )
                }
            }
            EnrollUi.Linked ->
                CenterCard {
                    Text("✓", color = Success, fontSize = 64.sp)
                    Text(
                        stringResource(R.string.linked_title),
                        color = TextMain,
                        fontSize = 28.sp,
                        fontWeight = FontWeight.Bold,
                    )
                    Spacer(Modifier.height(12.dp))
                    Text(
                        if (expectedRole == "kid") {
                            stringResource(R.string.linked_body_kid)
                        } else {
                            stringResource(R.string.linked_body_manager)
                        },
                        color = TextMuted,
                        fontSize = 16.sp,
                        textAlign = TextAlign.Center,
                    )
                    Spacer(Modifier.height(24.dp))
                    PrimaryButton(stringResource(R.string.linked_start), onClick = onLinked)
                }
            is EnrollUi.Message ->
                CenterCard {
                    Text(
                        stringResource(state.titleRes),
                        color = TextMain,
                        fontSize = 28.sp,
                        fontWeight = FontWeight.Bold,
                        textAlign = TextAlign.Center,
                    )
                    if (state.bodyRes != 0) {
                        Spacer(Modifier.height(12.dp))
                        Text(
                            if (state.bodyArg != null) {
                                stringResource(state.bodyRes, state.bodyArg)
                            } else {
                                stringResource(state.bodyRes)
                            },
                            color = TextMuted,
                            fontSize = 16.sp,
                            textAlign = TextAlign.Center,
                        )
                    }
                    Spacer(Modifier.height(24.dp))
                    PrimaryButton(stringResource(state.primaryRes)) {
                        ui =
                            if (state.retryable && lastPayload != null) {
                                EnrollUi.Linking
                            } else {
                                EnrollUi.Scan
                            }
                    }
                    if (state.secondaryRes != 0) {
                        Spacer(Modifier.height(12.dp))
                        SecondaryButton(stringResource(state.secondaryRes)) { ui = EnrollUi.Scan }
                    }
                }
        }
    }
}

internal object EnrollmentTestTags {
    const val WELCOME_CARD = "enrollment_welcome_card"
    const val PRIMARY_BUTTON = "enrollment_primary_button"
}

@Composable
private fun CenterCard(content: @Composable () -> Unit) {
    Column(
        modifier =
            Modifier
                .fillMaxSize()
                .verticalScroll(rememberScrollState())
                .padding(16.dp)
                .testTag(EnrollmentTestTags.WELCOME_CARD),
        verticalArrangement = Arrangement.Center,
        horizontalAlignment = Alignment.CenterHorizontally,
    ) {
        Column(
            modifier =
                Modifier
                    .fillMaxWidth()
                    .widthIn(max = 640.dp)
                    .background(Card, RoundedCornerShape(16.dp))
                    .padding(16.dp),
            horizontalAlignment = Alignment.CenterHorizontally,
        ) {
            content()
        }
    }
}

@Composable
private fun PrimaryButton(
    label: String,
    onClick: () -> Unit,
) {
    Button(
        onClick = onClick,
        modifier =
            Modifier
                .fillMaxWidth()
                .heightIn(min = 56.dp)
                .testTag(EnrollmentTestTags.PRIMARY_BUTTON),
        colors = ButtonDefaults.buttonColors(containerColor = Cta, contentColor = OnCta),
        shape = RoundedCornerShape(999.dp),
    ) {
        Text(
            label,
            fontSize = 18.sp,
            fontWeight = FontWeight.Bold,
            textAlign = TextAlign.Center,
        )
    }
}

@Composable
private fun SecondaryButton(
    label: String,
    onClick: () -> Unit,
) {
    OutlinedButton(
        onClick = onClick,
        modifier =
            Modifier
                .fillMaxWidth()
                .heightIn(min = 56.dp),
        shape = RoundedCornerShape(999.dp),
    ) {
        Text(
            label,
            fontSize = 18.sp,
            fontWeight = FontWeight.Bold,
            color = TextMain,
            textAlign = TextAlign.Center,
        )
    }
}

@Composable
private fun QrScanPane(
    onCancel: () -> Unit,
    onCode: (String) -> Unit,
) {
    val context = LocalContext.current
    val lifecycleOwner = LocalLifecycleOwner.current
    var hintSlow by remember { mutableStateOf(false) }
    var cameraControl by remember { mutableStateOf<androidx.camera.core.CameraControl?>(null) }
    var torchOn by remember { mutableStateOf(false) }
    LaunchedEffect(Unit) {
        delay(8000)
        hintSlow = true
    }
    Box(Modifier.fillMaxSize()) {
        AndroidView(
            modifier = Modifier.fillMaxSize(),
            factory = { ctx ->
                PreviewView(ctx).also { previewView ->
                    val cameraProviderFuture = ProcessCameraProvider.getInstance(ctx)
                    cameraProviderFuture.addListener(
                        {
                            val cameraProvider = cameraProviderFuture.get()
                            val preview =
                                androidx.camera.core.Preview
                                    .Builder()
                                    .build()
                                    .also { it.surfaceProvider = previewView.surfaceProvider }
                            val analysis =
                                ImageAnalysis
                                    .Builder()
                                    .setBackpressureStrategy(ImageAnalysis.STRATEGY_KEEP_ONLY_LATEST)
                                    .build()
                            analysis.setAnalyzer(Executors.newSingleThreadExecutor()) { image ->
                                decodeQr(image)?.let { value ->
                                    previewView.post { onCode(value) }
                                }
                                image.close()
                            }
                            cameraProvider.unbindAll()
                            val camera =
                                cameraProvider.bindToLifecycle(
                                    lifecycleOwner,
                                    CameraSelector.DEFAULT_BACK_CAMERA,
                                    preview,
                                    analysis,
                                )
                            previewView.post { cameraControl = camera.cameraControl }
                        },
                        ContextCompat.getMainExecutor(ctx),
                    )
                }
            },
        )
        Column(
            modifier = Modifier.fillMaxSize().padding(24.dp),
            horizontalAlignment = Alignment.CenterHorizontally,
        ) {
            Text(stringResource(R.string.scan_title), color = TextMain, fontSize = 28.sp, fontWeight = FontWeight.Bold)
            Text(
                if (hintSlow) stringResource(R.string.scan_hint_slow) else stringResource(R.string.scan_hint),
                color = TextMuted,
                fontSize = 16.sp,
            )
            Spacer(Modifier.weight(1f))
            Row(
                Modifier.fillMaxWidth(),
                horizontalArrangement = Arrangement.spacedBy(8.dp),
            ) {
                Box(Modifier.weight(1f)) {
                    SecondaryButton(stringResource(R.string.scan_torch)) {
                        torchOn = !torchOn
                        cameraControl?.enableTorch(torchOn)
                    }
                }
                Box(Modifier.weight(1f)) {
                    SecondaryButton(stringResource(R.string.cancel), onCancel)
                }
            }
        }
    }
}

private fun decodeQr(image: ImageProxy): String? {
    val plane = image.planes.firstOrNull() ?: return null
    val buffer = plane.buffer
    val bytes = ByteArray(buffer.remaining())
    buffer.get(bytes)
    val source =
        PlanarYUVLuminanceSource(
            bytes,
            image.width,
            image.height,
            0,
            0,
            image.width,
            image.height,
            false,
        )
    return try {
        MultiFormatReader().decode(BinaryBitmap(HybridBinarizer(source))).text
    } catch (_: Exception) {
        null
    }
}

fun ComponentActivity.keepScreenSecure(enabled: Boolean) {
    if (enabled) {
        window.addFlags(WindowManager.LayoutParams.FLAG_SECURE)
    } else {
        window.clearFlags(WindowManager.LayoutParams.FLAG_SECURE)
    }
}

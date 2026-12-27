package com.kidsgalaxy.connection

import androidx.camera.core.CameraControl
import androidx.camera.core.CameraSelector
import androidx.camera.core.ImageAnalysis
import androidx.camera.core.ImageProxy
import androidx.camera.core.Preview
import androidx.camera.lifecycle.ProcessCameraProvider
import androidx.camera.view.PreviewView
import androidx.compose.foundation.background
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.WindowInsets
import androidx.compose.foundation.layout.WindowInsetsSides
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.only
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.safeDrawing
import androidx.compose.foundation.layout.widthIn
import androidx.compose.foundation.layout.windowInsetsPadding
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.DisposableEffect
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.rememberUpdatedState
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.drawBehind
import androidx.compose.ui.geometry.CornerRadius
import androidx.compose.ui.geometry.Rect
import androidx.compose.ui.geometry.RoundRect
import androidx.compose.ui.geometry.toRect
import androidx.compose.ui.graphics.ClipOp
import androidx.compose.ui.graphics.Path
import androidx.compose.ui.graphics.PathFillType
import androidx.compose.ui.graphics.drawscope.DrawScope
import androidx.compose.ui.graphics.drawscope.Stroke
import androidx.compose.ui.graphics.drawscope.clipRect
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.res.stringResource
import androidx.compose.ui.text.style.TextAlign
import androidx.compose.ui.unit.dp
import androidx.compose.ui.viewinterop.AndroidView
import androidx.core.content.ContextCompat
import androidx.lifecycle.compose.LocalLifecycleOwner
import com.kidsgalaxy.look.GalaxyColors
import com.kidsgalaxy.look.QuietButton
import kotlinx.coroutines.delay
import java.util.concurrent.Executors

/** After this long without a code, the words say what helps. */
private const val SLOW_MILLIS = 8_000L

/** Shows what the camera sees, with a frame for the code. */
@Composable
internal fun QrScanPane(
    onCancel: () -> Unit,
    onCode: (String) -> Unit,
) {
    var isSlow by remember { mutableStateOf(false) }
    var camera by remember { mutableStateOf<CameraControl?>(null) }
    var isLampOn by remember { mutableStateOf(false) }
    LaunchedEffect(Unit) {
        delay(SLOW_MILLIS)
        isSlow = true
    }
    Box(Modifier.fillMaxSize()) {
        QrCamera(onReady = { camera = it }, onCode = onCode)
        ScanFrame(
            isSlow = isSlow,
            onLamp = {
                isLampOn = !isLampOn
                camera?.enableTorch(isLampOn)
            },
            onCancel = onCancel,
        )
    }
}

/** The camera is on only while this is on the screen. */
@Composable
private fun QrCamera(
    onReady: (CameraControl) -> Unit,
    onCode: (String) -> Unit,
) {
    val context = LocalContext.current
    val lifecycleOwner = LocalLifecycleOwner.current
    val view = remember { PreviewView(context) }
    val currentOnCode by rememberUpdatedState(onCode)
    DisposableEffect(lifecycleOwner) {
        val reader = Executors.newSingleThreadExecutor()
        val cameras = ProcessCameraProvider.getInstance(context)
        var provider: ProcessCameraProvider? = null
        var isGone = false
        cameras.addListener(
            {
                if (!isGone) {
                    val found = cameras.get()
                    provider = found
                    val preview = Preview.Builder().build().also { it.surfaceProvider = view.surfaceProvider }
                    val pictures =
                        ImageAnalysis
                            .Builder()
                            .setBackpressureStrategy(ImageAnalysis.STRATEGY_KEEP_ONLY_LATEST)
                            .build()
                    pictures.setAnalyzer(reader) { picture ->
                        picture.use { readQrCode(it) }?.let { code -> view.post { currentOnCode(code) } }
                    }
                    found.unbindAll()
                    onReady(found.bindToLifecycle(lifecycleOwner, found.eye(), preview, pictures).cameraControl)
                }
            },
            ContextCompat.getMainExecutor(context),
        )
        onDispose {
            isGone = true
            provider?.unbindAll()
            reader.shutdown()
        }
    }
    AndroidView(factory = { view }, modifier = Modifier.fillMaxSize())
}

/** The camera at the back. Some tablets have only the one at the front. */
private fun ProcessCameraProvider.eye(): CameraSelector {
    val back = CameraSelector.DEFAULT_BACK_CAMERA
    return if (hasCamera(back)) back else CameraSelector.DEFAULT_FRONT_CAMERA
}

private fun readQrCode(picture: ImageProxy): String? {
    val plane = picture.planes.firstOrNull() ?: return null
    val buffer = plane.buffer
    val brightness = ByteArray(buffer.remaining())
    buffer.get(brightness)
    return readQrCode(brightness, plane.rowStride, picture.width, picture.height)
}

private val Shade = GalaxyColors.night.copy(alpha = 0.66f)

/** What to do, and a clear window with golden corners in the dark. The code goes inside. */
@Composable
internal fun ScanFrame(
    isSlow: Boolean,
    onLamp: () -> Unit,
    onCancel: () -> Unit,
) {
    val sides = WindowInsetsSides.Horizontal
    Column(modifier = Modifier.fillMaxSize()) {
        Column(
            horizontalAlignment = Alignment.CenterHorizontally,
            modifier =
                Modifier
                    .fillMaxWidth()
                    .background(Shade)
                    .windowInsetsPadding(WindowInsets.safeDrawing.only(sides + WindowInsetsSides.Top))
                    .padding(horizontal = 24.dp, vertical = 14.dp),
        ) {
            Text(
                text = stringResource(R.string.scan_title),
                style = MaterialTheme.typography.headlineMedium,
                textAlign = TextAlign.Center,
            )
            Text(
                text = stringResource(if (isSlow) R.string.scan_hint_slow else R.string.scan_hint),
                style = MaterialTheme.typography.bodyLarge,
                color = GalaxyColors.softText,
                textAlign = TextAlign.Center,
            )
        }
        Spacer(Modifier.weight(1f).fillMaxWidth().drawBehind { drawWindow() })
        Row(
            horizontalArrangement = Arrangement.spacedBy(12.dp, Alignment.CenterHorizontally),
            modifier =
                Modifier
                    .fillMaxWidth()
                    .background(Shade)
                    .windowInsetsPadding(WindowInsets.safeDrawing.only(sides + WindowInsetsSides.Bottom))
                    .padding(horizontal = 24.dp, vertical = 16.dp),
        ) {
            val half = Modifier.weight(1f, fill = false).widthIn(max = 260.dp).fillMaxWidth()
            QuietButton(onClick = onLamp, modifier = half, minHeight = 56.dp) {
                Text(stringResource(R.string.scan_torch))
            }
            QuietButton(onClick = onCancel, modifier = half, minHeight = 56.dp) {
                Text(stringResource(R.string.cancel))
            }
        }
    }
}

private fun DrawScope.drawWindow() {
    val edge = 24.dp.toPx()
    val side = minOf(size.width - 2 * edge, size.height - edge, 460.dp.toPx())
    val window = Rect(center = center, radius = side / 2)
    val corner = CornerRadius(28.dp.toPx())
    val around =
        Path().apply {
            fillType = PathFillType.EvenOdd
            addRect(size.toRect())
            addRoundRect(RoundRect(window, corner))
        }
    drawPath(around, Shade)

    // The frame is there in the corners only.
    val reach = side * 0.2f
    clipRect(left = window.left + reach, right = window.right - reach, clipOp = ClipOp.Difference) {
        clipRect(top = window.top + reach, bottom = window.bottom - reach, clipOp = ClipOp.Difference) {
            drawRoundRect(
                color = GalaxyColors.gold,
                topLeft = window.topLeft,
                size = window.size,
                cornerRadius = corner,
                style = Stroke(width = 5.dp.toPx()),
            )
        }
    }
}

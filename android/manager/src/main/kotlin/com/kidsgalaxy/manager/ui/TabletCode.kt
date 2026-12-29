package com.kidsgalaxy.manager.ui

import android.graphics.BitmapFactory
import android.util.Base64
import androidx.activity.ComponentActivity
import androidx.compose.foundation.Image
import androidx.compose.foundation.background
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.ExperimentalLayoutApi
import androidx.compose.foundation.layout.FlowRow
import androidx.compose.foundation.layout.aspectRatio
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.layout.widthIn
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material3.Icon
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.DisposableEffect
import androidx.compose.runtime.getValue
import androidx.compose.runtime.produceState
import androidx.compose.runtime.remember
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.FilterQuality
import androidx.compose.ui.graphics.asImageBitmap
import androidx.compose.ui.keepScreenOn
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.platform.testTag
import androidx.compose.ui.res.painterResource
import androidx.compose.ui.res.stringResource
import androidx.compose.ui.unit.dp
import com.kidsgalaxy.connection.keepScreenSecure
import com.kidsgalaxy.look.GalaxyColors
import com.kidsgalaxy.look.GoldButton
import com.kidsgalaxy.manager.R
import com.kidsgalaxy.manager.data.MintedTokenDto
import kotlinx.coroutines.delay

private const val TICK_MILLIS = 500L

/** The code that links one tablet, what to do with it, and the time it has left. */
@OptIn(ExperimentalLayoutApi::class)
@Composable
internal fun TabletCode(
    layout: ManagerLayout,
    minted: MintedTokenDto,
    secondsLeft: () -> Int,
    isMinting: Boolean,
    onNewCode: () -> Unit,
    onCancel: () -> Unit,
) {
    KeepOutOfScreenshots()
    val left = rememberSecondsLeft(minted, secondsLeft)
    val isKid = minted.role == "kid"
    ScreenTitle(layout, stringResource(if (isKid) R.string.qr_title_kid else R.string.qr_title_manager))
    Hint(stringResource(if (isKid) R.string.qr_steps_kid else R.string.qr_steps_manager))
    FlowRow(
        horizontalArrangement = Arrangement.spacedBy(28.dp),
        verticalArrangement = Arrangement.spacedBy(18.dp),
        itemVerticalAlignment = Alignment.CenterVertically,
        modifier = Modifier.padding(top = 8.dp).testTag(ManagerTestTags.QR_CODE),
    ) {
        if (left > 0) {
            CodePicture(minted.qrPngBase64, stringResource(R.string.qr_code), Modifier.keepScreenOn())
        } else {
            ExpiredCode()
        }
        Column(
            verticalArrangement = Arrangement.spacedBy(10.dp),
            modifier = Modifier.widthIn(max = 320.dp),
        ) {
            if (left > 0) {
                Text(
                    text = stringResource(R.string.qr_expires_in, clockTime(left)),
                    style = MaterialTheme.typography.titleLarge,
                    color = GalaxyColors.gold,
                )
                Hint(stringResource(R.string.qr_single_use))
                Hint(stringResource(R.string.qr_waiting))
            }
            GoldButton(
                onClick = onNewCode,
                enabled = !isMinting,
                minHeight = 54.dp,
                textStyle = MaterialTheme.typography.titleMedium,
                modifier = Modifier.padding(top = 8.dp),
            ) {
                Text(stringResource(R.string.qr_new_code))
            }
            CancelButton(onCancel)
        }
    }
}

/** How long something still works. It ticks by itself, also while the room does not answer. */
@Composable
internal fun rememberSecondsLeft(
    code: Any,
    secondsLeft: () -> Int,
): Int {
    val left by produceState(initialValue = secondsLeft(), code) {
        value = secondsLeft()
        while (value > 0) {
            delay(TICK_MILLIS)
            value = secondsLeft()
        }
    }
    return left
}

internal fun clockTime(seconds: Int): String = "${seconds / 60}:${(seconds % 60).toString().padStart(2, '0')}"

/** A square code, as large as there is room for up to [CodeSize]. */
@Composable
internal fun CodePicture(
    pngBase64: String,
    description: String,
    modifier: Modifier = Modifier,
) {
    val picture =
        remember(pngBase64) {
            val bytes = Base64.decode(pngBase64, Base64.DEFAULT)
            BitmapFactory.decodeByteArray(bytes, 0, bytes.size)?.asImageBitmap()
        }
    if (picture == null) {
        ExpiredCode()
        return
    }
    Image(
        bitmap = picture,
        contentDescription = description,
        // Every square of the code keeps its sharp edges.
        filterQuality = FilterQuality.None,
        modifier =
            modifier
                .widthIn(max = CodeSize)
                .fillMaxWidth()
                .aspectRatio(1f)
                .background(Color.White, RoundedCornerShape(28.dp))
                .padding(18.dp),
    )
}

internal val CodeSize = 280.dp

@Composable
private fun ExpiredCode() {
    Box(
        contentAlignment = Alignment.Center,
        modifier = Modifier.size(CodeSize).background(GalaxyColors.panel, RoundedCornerShape(28.dp)),
    ) {
        Column(
            horizontalAlignment = Alignment.CenterHorizontally,
            verticalArrangement = Arrangement.spacedBy(10.dp, Alignment.CenterVertically),
            modifier = Modifier.fillMaxSize().padding(20.dp),
        ) {
            Icon(
                painter = painterResource(R.drawable.ic_clock),
                contentDescription = null,
                tint = GalaxyColors.softText,
                modifier = Modifier.size(52.dp),
            )
            PanelTitle(stringResource(R.string.qr_expired_short))
            Hint(stringResource(R.string.qr_expired_body))
        }
    }
}

/** Whoever has the code can link a tablet, so it does not go into a screenshot or a recording. */
@Composable
internal fun KeepOutOfScreenshots() {
    val activity = LocalContext.current.findActivity() as? ComponentActivity
    DisposableEffect(activity) {
        activity?.keepScreenSecure(true)
        onDispose { activity?.keepScreenSecure(false) }
    }
}

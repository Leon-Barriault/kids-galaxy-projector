package com.kidsgalaxy.manager.ui

import androidx.annotation.StringRes
import androidx.compose.foundation.Canvas
import androidx.compose.foundation.Image
import androidx.compose.foundation.layout.aspectRatio
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.runtime.Composable
import androidx.compose.ui.Modifier
import androidx.compose.ui.geometry.Offset
import androidx.compose.ui.geometry.Size
import androidx.compose.ui.graphics.Brush
import androidx.compose.ui.layout.ContentScale
import androidx.compose.ui.layout.ScaleFactor
import com.kidsgalaxy.look.GalaxyColors
import com.kidsgalaxy.manager.PlanetPhoto
import com.kidsgalaxy.manager.R

/** A planet without its ring and its friends takes this much of its picture. */
private const val PLANET_SHARE = 0.57f

/** The frame in a card is wider than it is high by this much. */
private const val CARD_FRAME = 1.34f

/** All planets of the gallery have the same size. A friend far out goes behind the edge of its card. */
@Composable
internal fun GalleryPicture(photo: PlanetPhoto?) {
    PlanetPicture(
        photo = photo,
        closer = 1.25f * CARD_FRAME,
        modifier = Modifier.fillMaxWidth().aspectRatio(CARD_FRAME),
    )
}

/** Alone, a planet is as large as its ring and its friends let it be. */
@Composable
internal fun Portrait(photo: PlanetPhoto?) {
    val shown = (1.06f * (photo?.reach ?: 0f)).coerceIn(0.76f, 1f)
    PlanetPicture(photo = photo, closer = 1 / shown, modifier = Modifier.fillMaxSize())
}

/** The planet as the wall shows it. Until its picture is here, a dim ball keeps the place. */
@Composable
private fun PlanetPicture(
    photo: PlanetPhoto?,
    closer: Float,
    modifier: Modifier,
) {
    if (photo != null) {
        Image(
            bitmap = photo.picture,
            contentDescription = null,
            contentScale = CloserThanFit(closer),
            modifier = modifier,
        )
    } else {
        Canvas(modifier = modifier) {
            val radius = size.minDimension * PLANET_SHARE * closer / 2
            drawCircle(
                brush =
                    Brush.radialGradient(
                        colors = listOf(GalaxyColors.raised, GalaxyColors.card),
                        center = Offset(center.x - radius * 0.35f, center.y - radius * 0.4f),
                        radius = radius * 1.5f,
                    ),
                radius = radius,
            )
        }
    }
}

private data class CloserThanFit(
    private val times: Float,
) : ContentScale {
    override fun computeScaleFactor(
        srcSize: Size,
        dstSize: Size,
    ): ScaleFactor = ContentScale.Fit.computeScaleFactor(srcSize, dstSize) * times
}

@StringRes
internal fun shapeName(style: String): Int =
    when (style.lowercase()) {
        "ringed" -> R.string.shape_ringed
        "cratered" -> R.string.shape_cratered
        "spiky" -> R.string.shape_spiky
        else -> R.string.shape_classic
    }

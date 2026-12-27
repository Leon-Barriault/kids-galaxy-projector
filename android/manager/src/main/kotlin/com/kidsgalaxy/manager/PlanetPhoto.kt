package com.kidsgalaxy.manager

import android.graphics.Bitmap
import android.graphics.BitmapFactory
import android.graphics.Color
import androidx.compose.ui.graphics.ImageBitmap
import androidx.compose.ui.graphics.asImageBitmap
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.withContext
import kotlin.math.abs

/** The wall leaves a lot of sky around a planet. This part of its picture holds every friend. */
private const val KEPT = 0.75f

/** So many steps from edge to edge are enough to see how far things reach. */
private const val STEPS = 75

/** The air around a planet is fainter than this. */
private const val FAINT = 40

/** The wall's picture of a planet. */
class PlanetPhoto(
    val picture: ImageBitmap,
    /** How far the planet, its ring and its friends reach from the middle. 1 is the edge of the picture. */
    val reach: Float,
)

internal suspend fun decodePlanetPhoto(bytes: ByteArray): PlanetPhoto? =
    withContext(Dispatchers.Default) { readPlanetPhoto(bytes) }

internal fun readPlanetPhoto(bytes: ByteArray): PlanetPhoto? {
    val whole = BitmapFactory.decodeByteArray(bytes, 0, bytes.size) ?: return null
    val width = (whole.width * KEPT).toInt()
    val height = (whole.height * KEPT).toInt()
    val middle = Bitmap.createBitmap(whole, (whole.width - width) / 2, (whole.height - height) / 2, width, height)
    return PlanetPhoto(middle.asImageBitmap(), reachOf(middle))
}

private fun reachOf(picture: Bitmap): Float {
    val points = IntArray(STEPS * STEPS)
    Bitmap
        .createScaledBitmap(picture, STEPS, STEPS, true)
        .getPixels(points, 0, STEPS, 0, 0, STEPS, STEPS)
    val middle = (STEPS - 1) / 2f
    return points.indices
        .filter { Color.alpha(points[it]) > FAINT }
        .maxOfOrNull { maxOf(abs(it % STEPS - middle), abs(it / STEPS - middle)) / middle }
        ?: 1f
}

package com.kidsgalaxy.ui

import androidx.compose.ui.geometry.Offset
import androidx.compose.ui.geometry.Rect
import androidx.compose.ui.graphics.Brush
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.Path
import androidx.compose.ui.graphics.StrokeCap
import androidx.compose.ui.graphics.StrokeJoin
import androidx.compose.ui.graphics.drawscope.DrawScope
import androidx.compose.ui.graphics.drawscope.Stroke
import androidx.compose.ui.graphics.drawscope.clipPath
import androidx.compose.ui.graphics.drawscope.withTransform
import androidx.compose.ui.graphics.lerp
import androidx.compose.ui.unit.dp
import com.kidsgalaxy.domain.model.PlanetDesign
import com.kidsgalaxy.domain.model.PlanetGuide
import com.kidsgalaxy.domain.model.PlanetStyle
import com.kidsgalaxy.domain.model.Point
import com.kidsgalaxy.domain.model.StrokePath
import com.kidsgalaxy.look.GalaxyColors
import kotlin.math.cos
import kotlin.math.sin

/** How far the ring of a planet reaches, in radii of the planet. */
internal const val RING_REACH = 1.8f

private const val RING_START = 1.22f
private const val RING_TURN = 14f
private const val RING_FLATNESS = 0.38f
private const val RING_IN_FRONT = 0.84f

/** How far the light around a planet reaches, in radii of the planet. */
private const val HALO_REACH = 1.24f

/** Across, down, and the size of the craters a child sees, in radii of the planet. */
private val CRATERS =
    listOf(
        Triple(-0.34f, -0.24f, 0.22f),
        Triple(0.30f, -0.30f, 0.16f),
        Triple(0.18f, 0.20f, 0.23f),
        Triple(-0.25f, 0.34f, 0.14f),
        Triple(0.43f, 0.30f, 0.11f),
    )

/** How thick the rim of a crater is, in radii of the crater. */
private const val RIM = 0.19f

/** Where the mountains stand around the edge, in degrees, and how high their two peaks are. */
private val MOUNTAINS =
    listOf(
        Triple(-90f, 1.20f, 1.11f),
        Triple(-23f, 1.13f, 1.18f),
        Triple(41f, 1.17f, 1.09f),
        Triple(104f, 1.10f, 1.15f),
        Triple(164f, 1.16f, 1.08f),
        Triple(225f, 1.11f, 1.17f),
    )
private const val MOUNTAIN_HALF_WIDTH = 17f
private const val MOUNTAIN_FOOT = 0.955f

/** A line of the child, ready to be drawn again and again. */
internal class PaintedStroke(
    val path: Path,
    val color: Color,
    val width: Float,
)

internal fun List<StrokePath>.painted(): List<PaintedStroke> =
    filter { it.isRenderable && !it.isBackgroundFill }
        .map { PaintedStroke(softPath(it.points), Color(it.colorArgb), it.strokeWidth) }

/** A finger is seen in jumps. Curves join them, so a fast line has no corners. */
internal fun softPath(points: List<Point>): Path =
    Path().apply {
        moveTo(points.first().x, points.first().y)
        for (index in 1 until points.lastIndex) {
            val (at, next) = points[index] to points[index + 1]
            quadraticTo(at.x, at.y, (at.x + next.x) / 2f, (at.y + next.y) / 2f)
        }
        lineTo(points.last().x, points.last().y)
    }

internal val PlanetGuide.centre: Offset get() = Offset(centreX, centreY)

private val PlanetGuide.disc: Path
    get() = Path().apply { addOval(Rect(center = centre, radius = radius)) }

/**
 * A planet with its shape, its light and what the child painted.
 *
 * While the child paints, the colours stay exactly as they were picked. The finished planet is
 * [shaped]: its lines are raised and its light falls on everything, as on the wall.
 */
internal fun DrawScope.drawPlanet(
    planet: PlanetGuide,
    design: PlanetDesign,
    body: Color,
    halo: Color,
    shaped: Boolean,
    drawStrokes: DrawScope.() -> Unit,
) {
    drawHalo(planet, halo)
    val ring = Color(design.ringColorArgb)
    if (design.style == PlanetStyle.RINGED) drawRing(planet, ring, onlyFront = false)
    drawCircle(color = body, radius = planet.radius, center = planet.centre)
    if (!shaped) drawRoundness(planet)
    clipPath(planet.disc) { drawStrokes() }
    if (shaped) drawRoundness(planet)
    drawCircle(
        color = GalaxyColors.line.copy(alpha = 0.6f),
        radius = planet.radius,
        center = planet.centre,
        style = Stroke(width = 1.5.dp.toPx()),
    )
    when (design.style) {
        PlanetStyle.CLASSIC -> Unit
        PlanetStyle.RINGED -> clipPath(planet.disc) { drawRing(planet, ring, onlyFront = true) }
        PlanetStyle.CRATERED -> drawCraters(planet, Color(design.craterColorArgb))
        PlanetStyle.SPIKY -> drawMountains(planet, Color(design.mountainColorArgb))
    }
}

internal fun DrawScope.drawFlat(stroke: PaintedStroke) = drawBrushLine(stroke.path, stroke.color, stroke.width)

/** A line as thick paint: it throws a shadow, and the light catches its shoulder. */
internal fun DrawScope.drawRaised(stroke: PaintedStroke) {
    val (color, width) = stroke.color to stroke.width

    fun layer(
        paint: Color,
        share: Float,
        shift: Float,
    ) = withTransform({ translate(left = shift * width * 0.8f, top = shift * width) }) {
        drawBrushLine(stroke.path, paint, width * share)
    }
    layer(Color.Black.copy(alpha = 0.10f), share = 1.36f, shift = 0.15f)
    layer(Color.Black.copy(alpha = 0.16f), share = 1.14f, shift = 0.13f)
    layer(lerp(color, Color.Black, 0.30f), share = 1f, shift = 0.05f)
    layer(color, share = 0.92f, shift = -0.02f)
    layer(lerp(color, Color.White, 0.55f).copy(alpha = 0.30f), share = 0.52f, shift = -0.12f)
    layer(lerp(color, Color.White, 0.80f).copy(alpha = 0.34f), share = 0.22f, shift = -0.17f)
}

internal fun DrawScope.drawBrushLine(
    path: Path,
    color: Color,
    width: Float,
) = drawPath(
    path = path,
    color = color,
    style = Stroke(width = width, cap = StrokeCap.Round, join = StrokeJoin.Round),
)

private fun DrawScope.drawHalo(
    planet: PlanetGuide,
    color: Color,
) {
    val reach = planet.radius * HALO_REACH
    val edge = 1f / HALO_REACH
    drawCircle(
        brush =
            Brush.radialGradient(
                edge * 0.97f to color.copy(alpha = 0.55f),
                edge + (1f - edge) * 0.35f to color.copy(alpha = 0.22f),
                1f to color.copy(alpha = 0f),
                center = planet.centre,
                radius = reach,
            ),
        radius = reach,
        center = planet.centre,
    )
}

/** The light comes over the left shoulder of the child, as on the wall. */
private fun DrawScope.drawRoundness(planet: PlanetGuide) {
    val radius = planet.radius
    val shine =
        Brush.radialGradient(
            0f to Color.White.copy(alpha = 0.34f),
            0.45f to Color.White.copy(alpha = 0.12f),
            1f to Color.White.copy(alpha = 0f),
            center = planet.centre + Offset(-0.36f * radius, -0.42f * radius),
            radius = 0.82f * radius,
        )
    val shade =
        Brush.radialGradient(
            0.52f to Color.Black.copy(alpha = 0f),
            0.80f to Color.Black.copy(alpha = 0.16f),
            1f to Color.Black.copy(alpha = 0.44f),
            center = planet.centre + Offset(-0.30f * radius, -0.34f * radius),
            radius = 1.5f * radius,
        )
    drawCircle(brush = shine, radius = radius, center = planet.centre)
    drawCircle(brush = shade, radius = radius, center = planet.centre)
}

/** A flat disc of dust with a gap, seen from the side. The planet shows through its front. */
private fun DrawScope.drawRing(
    planet: PlanetGuide,
    color: Color,
    onlyFront: Boolean,
) {
    val centre = planet.centre
    val reach = planet.radius * RING_REACH
    val (dark, light) = lerp(color, Color.Black, 0.22f) to lerp(color, Color.White, 0.30f)

    fun at(radii: Float) = radii / RING_REACH
    val dust =
        Brush.radialGradient(
            at(RING_START) to color.copy(alpha = 0f),
            at(1.25f) to dark.copy(alpha = 0.90f),
            at(1.34f) to color,
            at(1.44f) to light,
            at(1.51f) to dark,
            at(1.53f) to dark.copy(alpha = 0.08f),
            at(1.57f) to dark.copy(alpha = 0.08f),
            at(1.59f) to color,
            at(1.69f) to light.copy(alpha = 0.92f),
            at(1.77f) to color.copy(alpha = 0.62f),
            1f to color.copy(alpha = 0f),
            center = centre,
            radius = reach,
        )
    withTransform({
        rotate(degrees = RING_TURN, pivot = centre)
        scale(scaleX = 1f, scaleY = RING_FLATNESS, pivot = centre)
        clipRect(
            left = centre.x - reach,
            top = if (onlyFront) centre.y else centre.y - reach,
            right = centre.x + reach,
            bottom = centre.y + reach,
        )
    }) {
        drawCircle(brush = dust, radius = reach, center = centre, alpha = if (onlyFront) RING_IN_FRONT else 1f)
    }
}

/** A crater is a dent with a rim. What the child painted goes on inside it, as on the wall. */
private fun DrawScope.drawCraters(
    planet: PlanetGuide,
    color: Color,
) {
    val (lit, shaded) = lerp(color, Color.White, 0.45f) to lerp(color, Color.Black, 0.28f)
    CRATERS.forEach { (across, down, share) ->
        val size = planet.radius * share
        val centre = planet.centre + Offset(across * planet.radius, down * planet.radius)
        val towardsLight = Offset(-0.7f * size, -0.7f * size)
        val (bright, dark) = centre + towardsLight to centre - towardsLight
        val dent =
            Brush.linearGradient(
                0f to Color.Black.copy(alpha = 0.46f),
                0.55f to Color.Black.copy(alpha = 0.12f),
                0.75f to Color.White.copy(alpha = 0.06f),
                1f to Color.White.copy(alpha = 0.30f),
                start = bright,
                end = dark,
            )
        val rim = Stroke(width = size * RIM)
        drawCircle(brush = dent, radius = size, center = centre)
        drawCircle(Color.Black.copy(alpha = 0.26f), size, centre - towardsLight * 0.10f, style = rim)
        drawCircle(Brush.linearGradient(listOf(lit, shaded), bright, dark), size, centre, style = rim)
    }
}

/** Peaks around the edge. One side of each has the light. */
private fun DrawScope.drawMountains(
    planet: PlanetGuide,
    color: Color,
) {
    val (lit, shaded) = lerp(color, Color.White, 0.24f) to lerp(color, Color.Black, 0.30f)

    fun at(
        degrees: Float,
        radii: Float,
    ): Offset {
        val angle = Math.toRadians(degrees.toDouble())
        val direction = Offset(cos(angle).toFloat(), sin(angle).toFloat())
        return planet.centre + direction * (planet.radius * radii)
    }

    fun peak(
        from: Float,
        top: Float,
        to: Float,
        height: Float,
    ) {
        val (summit, foot) = at(top, height) to at(top + (to - from) * 0.10f, MOUNTAIN_FOOT)
        val (first, second) = at(from, MOUNTAIN_FOOT) to at(to, MOUNTAIN_FOOT)
        // The side whose foot lies nearer to the light, up on the left, is the bright one.
        val firstIsLit = first.x + first.y < second.x + second.y
        drawPath(triangle(first, summit, foot), if (firstIsLit) lit else shaded)
        drawPath(triangle(foot, summit, second), if (firstIsLit) shaded else lit)
    }
    MOUNTAINS.forEach { (middle, firstHeight, secondHeight) ->
        val half = MOUNTAIN_HALF_WIDTH
        val (left, right) = middle - half to middle + half
        // The lower one stands in front.
        val first = { peak(left, middle - 0.36f * half, middle + 0.34f * half, firstHeight) }
        val second = { peak(middle - 0.30f * half, middle + 0.42f * half, right, secondHeight) }
        val peaks = if (firstHeight > secondHeight) listOf(first, second) else listOf(second, first)
        peaks.forEach { it() }
    }
}

private fun triangle(
    a: Offset,
    b: Offset,
    c: Offset,
) = Path().apply {
    moveTo(a.x, a.y)
    lineTo(b.x, b.y)
    lineTo(c.x, c.y)
    close()
}

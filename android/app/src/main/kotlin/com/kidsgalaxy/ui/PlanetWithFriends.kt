package com.kidsgalaxy.ui

import androidx.annotation.DrawableRes
import androidx.compose.animation.core.LinearEasing
import androidx.compose.animation.core.animateFloat
import androidx.compose.animation.core.infiniteRepeatable
import androidx.compose.animation.core.rememberInfiniteTransition
import androidx.compose.animation.core.tween
import androidx.compose.foundation.Canvas
import androidx.compose.foundation.layout.Box
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.ui.Modifier
import androidx.compose.ui.geometry.Offset
import androidx.compose.ui.geometry.Size
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.CompositingStrategy
import androidx.compose.ui.graphics.ImageBitmap
import androidx.compose.ui.graphics.asAndroidBitmap
import androidx.compose.ui.graphics.drawscope.DrawScope
import androidx.compose.ui.graphics.drawscope.Stroke
import androidx.compose.ui.graphics.drawscope.rotate
import androidx.compose.ui.graphics.drawscope.withTransform
import androidx.compose.ui.graphics.graphicsLayer
import androidx.compose.ui.graphics.lerp
import androidx.compose.ui.res.imageResource
import androidx.compose.ui.unit.dp
import com.kidsgalaxy.R
import com.kidsgalaxy.domain.model.PlanetCompanion
import com.kidsgalaxy.domain.model.PlanetGuide
import com.kidsgalaxy.look.GalaxyColors
import com.kidsgalaxy.presentation.DrawingUiState
import kotlin.math.cos
import kotlin.math.sin

/** The path of the friends, in radii of the planet: long, flat, and higher on the right. */
private const val ORBIT_LENGTH = 1.8f
private const val ORBIT_WIDTH = 0.74f
private const val ORBIT_TURN = -22f

/** All that has to fit around the middle of the planet, in radii of the planet. */
private const val ROOM_ACROSS = 2.1f
private const val ROOM_UP = 1.42f

/** One calm turn. */
private const val TURN_MILLIS = 75_000

/** A friend as the wall shows it, how large it is beside the planet, and where it starts. */
internal enum class FriendPicture(
    val friend: PlanetCompanion,
    @DrawableRes val picture: Int,
    val size: Float,
    val start: Float,
) {
    MOON(PlanetCompanion.MOON, R.drawable.friend_moon, 0.66f, 152f),
    STARS(PlanetCompanion.STARS, R.drawable.friend_stars, 0.70f, 214f),
    SATELLITE(PlanetCompanion.SATELLITE, R.drawable.friend_satellite, 0.94f, 326f),
    ASTRONAUT(PlanetCompanion.ASTRONAUT, R.drawable.friend_astronaut, 0.74f, 42f),
}

/** The finished planet, and the friends that go round it. */
@Composable
internal fun PlanetWithFriends(
    state: DrawingUiState,
    modifier: Modifier = Modifier,
) {
    val turn by rememberInfiniteTransition(label = "friends").animateFloat(
        initialValue = 0f,
        targetValue = 360f,
        animationSpec = infiniteRepeatable(tween(durationMillis = TURN_MILLIS, easing = LinearEasing)),
        label = "one turn",
    )
    val friends =
        FriendPicture.entries
            .filter { it.friend in state.companions }
            .map { it to smallPicture(it.picture) }
    Box(modifier = modifier) {
        Canvas(modifier = Modifier.matchParentSize()) {
            val planet = planetIn(size)
            if (friends.isNotEmpty()) drawOrbit(planet)
            drawFriends(planet, friends, turn, inFront = false)
        }
        FinishedPlanet(state, Modifier.matchParentSize())
        Canvas(modifier = Modifier.matchParentSize()) {
            drawFriends(planetIn(size), friends, turn, inFront = true)
        }
    }
}

/** Drawn much smaller than it is. Without its small copies it would flicker while it moves. */
@Composable
private fun smallPicture(
    @DrawableRes id: Int,
) = ImageBitmap.imageResource(id).also { it.asAndroidBitmap().setHasMipMap(true) }

/** The planet and its friends fill the place they have. */
internal fun planetIn(place: Size) =
    PlanetGuide(
        centreX = place.width / 2f,
        centreY = place.height / 2f,
        radius = minOf(place.width / (2 * ROOM_ACROSS), place.height / (2 * ROOM_UP)),
    )

/** Painted once and kept as a picture, so the friends can move without painting it again. */
@Composable
private fun FinishedPlanet(
    state: DrawingUiState,
    modifier: Modifier,
) {
    val painting = PlanetGuide.forCanvas(state.drawing.canvasSize)
    val body = Color(state.drawing.backgroundColorArgb)
    val design = state.design
    Canvas(modifier = modifier.graphicsLayer { compositingStrategy = CompositingStrategy.Offscreen }) {
        val planet = planetIn(size)
        val strokes =
            if (painting.isValid) {
                state.drawing.strokes
                    .map { it.moved(painting, planet) }
                    .painted()
            } else {
                emptyList()
            }
        drawPlanet(planet, design, body, halo = lerp(body, Color.White, 0.25f), shaped = true) {
            strokes.forEach { drawRaised(it) }
        }
    }
}

private fun DrawScope.drawOrbit(planet: PlanetGuide) {
    val half = Size(planet.radius * ORBIT_LENGTH, planet.radius * ORBIT_WIDTH)
    rotate(degrees = ORBIT_TURN, pivot = planet.centre) {
        drawOval(
            color = GalaxyColors.line.copy(alpha = 0.7f),
            topLeft = planet.centre - Offset(half.width, half.height),
            size = half * 2f,
            style = Stroke(width = 2.dp.toPx()),
        )
    }
}

private fun DrawScope.drawFriends(
    planet: PlanetGuide,
    friends: List<Pair<FriendPicture, ImageBitmap>>,
    turn: Float,
    inFront: Boolean,
) {
    val slope = Math.toRadians(ORBIT_TURN.toDouble())
    friends.forEach { (friend, picture) ->
        val angle = Math.toRadians((friend.start + turn).toDouble())
        val (across, down) = cos(angle) * ORBIT_LENGTH to sin(angle) * ORBIT_WIDTH
        // The lower half of the path is the one nearer to the child.
        if ((down >= 0) != inFront) return@forEach
        val middle =
            planet.centre +
                Offset(
                    (across * cos(slope) - down * sin(slope)).toFloat() * planet.radius,
                    (across * sin(slope) + down * cos(slope)).toFloat() * planet.radius,
                )
        val side = planet.radius * friend.size * (1f + 0.10f * sin(angle).toFloat())
        withTransform({
            translate(left = middle.x - side / 2f, top = middle.y - side / 2f)
            scale(scaleX = side / picture.width, scaleY = side / picture.height, pivot = Offset.Zero)
        }) {
            drawImage(picture)
        }
    }
}

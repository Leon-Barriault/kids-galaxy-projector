package com.kidsgalaxy.ui

import androidx.compose.animation.core.Animatable
import androidx.compose.animation.core.CubicBezierEasing
import androidx.compose.animation.core.FastOutSlowInEasing
import androidx.compose.animation.core.RepeatMode
import androidx.compose.animation.core.animateFloat
import androidx.compose.animation.core.infiniteRepeatable
import androidx.compose.animation.core.rememberInfiniteTransition
import androidx.compose.animation.core.tween
import androidx.compose.foundation.BorderStroke
import androidx.compose.foundation.Canvas
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.PaddingValues
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.verticalScroll
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.derivedStateOf
import androidx.compose.runtime.getValue
import androidx.compose.runtime.remember
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.Brush
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.drawscope.DrawScope
import androidx.compose.ui.graphics.drawscope.withTransform
import androidx.compose.ui.graphics.graphicsLayer
import androidx.compose.ui.graphics.lerp
import androidx.compose.ui.platform.testTag
import androidx.compose.ui.res.stringResource
import androidx.compose.ui.semantics.LiveRegionMode
import androidx.compose.ui.semantics.liveRegion
import androidx.compose.ui.semantics.semantics
import androidx.compose.ui.text.style.TextAlign
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import com.kidsgalaxy.R
import com.kidsgalaxy.domain.model.PlanetGuide
import com.kidsgalaxy.look.GalaxyColors
import com.kidsgalaxy.look.QuietButton
import com.kidsgalaxy.presentation.DrawingUiState

/** The part of the screen for the planet. The words are under it. */
private const val SCENE = 0.56f

private const val FLIGHT_MILLIS = 2_600
private val SetOff = CubicBezierEasing(0.5f, 0f, 0.85f, 0.5f)

/** From here on one can go on. A child who still presses "Launch!" does not skip the message. */
private const val MOSTLY_GONE = 0.4f

/** The light under a planet that leaves, in radii of the planet. */
private const val BEAM_LENGTH = 3.6f
private const val BEAM_WIDTH = 1.15f

/** The planet waits for the wall. Then it leaves over the top of the tablet: the wall has it now. */
@Composable
internal fun LaunchScene(
    layout: KidLayout,
    state: DrawingUiState,
    planetName: String,
    onMakeAnother: () -> Unit,
) {
    val flight = remember { Animatable(0f) }
    LaunchedEffect(state.showSuccess) {
        if (state.showSuccess) flight.animateTo(1f, tween(FLIGHT_MILLIS, easing = SetOff))
    }
    val sway by rememberInfiniteTransition(label = "waiting").animateFloat(
        initialValue = -1f,
        targetValue = 1f,
        animationSpec = infiniteRepeatable(tween(1_600, easing = FastOutSlowInEasing), RepeatMode.Reverse),
        label = "sway",
    )
    val hasLeft by remember { derivedStateOf { flight.value > MOSTLY_GONE } }
    val light = lerp(Color(state.drawing.backgroundColorArgb), Color.White, 0.3f)

    Box(modifier = Modifier.fillMaxSize()) {
        Box(
            modifier =
                Modifier
                    .fillMaxWidth()
                    .height(layout.height * SCENE)
                    .graphicsLayer {
                        val risen = flight.value * size.height * 1.1f
                        translationY = sway * (1f - flight.value) * 6.dp.toPx() - risen
                    },
        ) {
            Canvas(modifier = Modifier.matchParentSize()) {
                drawBeam(planetIn(size), light, strength = beamStrength(flight.value))
            }
            PlanetWithFriends(state, Modifier.matchParentSize())
        }
        LaunchWords(
            layout = layout,
            planetName = planetName,
            hasArrived = state.showSuccess,
            canGoOn = hasLeft,
            onMakeAnother = onMakeAnother,
            modifier = Modifier.align(Alignment.BottomCenter),
        )
    }
}

@Composable
private fun LaunchWords(
    layout: KidLayout,
    planetName: String,
    hasArrived: Boolean,
    canGoOn: Boolean,
    onMakeAnother: () -> Unit,
    modifier: Modifier,
) {
    val type = MaterialTheme.typography
    val title =
        when {
            !hasArrived || layout.isNarrow -> type.headlineLarge
            layout.isRoomy -> type.displayLarge
            else -> type.displayMedium
        }
    val sentence =
        if (layout.isRoomy) type.titleMedium.copy(fontSize = 26.sp, lineHeight = 34.sp) else type.titleMedium
    Column(
        modifier =
            modifier
                .fillMaxWidth()
                .height(layout.height * (1f - SCENE))
                .verticalScroll(rememberScrollState())
                .padding(horizontal = layout.edge)
                .testTag(KidTestTags.LAUNCHED),
        horizontalAlignment = Alignment.CenterHorizontally,
        verticalArrangement = Arrangement.spacedBy(layout.gap),
    ) {
        Text(
            text = stringResource(if (hasArrived) R.string.launched_title else R.string.launching),
            style = title,
            textAlign = TextAlign.Center,
            modifier = Modifier.semantics { liveRegion = LiveRegionMode.Polite },
        )
        if (hasArrived) {
            Text(
                text = stringResource(R.string.launched_body, planetName),
                style = sentence,
                color = GalaxyColors.softText,
                textAlign = TextAlign.Center,
            )
            QuietButton(
                onClick = onMakeAnother,
                enabled = canGoOn,
                minHeight = layout.button,
                border = BorderStroke(2.dp, GalaxyColors.line),
                contentPadding = PaddingValues(horizontal = 40.dp, vertical = 8.dp),
                textStyle = type.titleLarge,
                modifier = Modifier.testTag(KidTestTags.MAKE_ANOTHER),
            ) {
                Text(text = stringResource(R.string.awesome), textAlign = TextAlign.Center)
            }
        }
    }
}

/** It comes with the planet and is gone before the planet is. */
private fun beamStrength(flight: Float) = minOf(flight * 8f, (1f - flight) * 3f, 1f)

/** The light the planet leaves behind: wide and bright near it, thin and golden far below. */
private fun DrawScope.drawBeam(
    planet: PlanetGuide,
    color: Color,
    strength: Float,
) {
    if (strength <= 0f) return
    val length = planet.radius * BEAM_LENGTH * strength
    val glow =
        Brush.radialGradient(
            0f to color.copy(alpha = 0.85f * strength),
            0.35f to color.copy(alpha = 0.50f * strength),
            0.62f to GalaxyColors.gold.copy(alpha = 0.20f * strength),
            1f to GalaxyColors.gold.copy(alpha = 0f),
            center = planet.centre,
            radius = length,
        )
    withTransform({
        clipRect(top = planet.centreY, bottom = planet.centreY + length)
        scale(scaleX = BEAM_WIDTH / BEAM_LENGTH, scaleY = 1f, pivot = planet.centre)
    }) {
        drawCircle(brush = glow, radius = length, center = planet.centre)
    }
}

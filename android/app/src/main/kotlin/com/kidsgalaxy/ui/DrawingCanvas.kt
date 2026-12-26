package com.kidsgalaxy.ui

import androidx.compose.foundation.Canvas
import androidx.compose.foundation.gestures.detectDragGestures
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateListOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.rememberUpdatedState
import androidx.compose.ui.Modifier
import androidx.compose.ui.geometry.Offset
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.input.pointer.pointerInput
import androidx.compose.ui.layout.onSizeChanged
import com.kidsgalaxy.domain.model.CanvasSize
import com.kidsgalaxy.domain.model.PlanetGuide
import com.kidsgalaxy.domain.model.Point
import com.kidsgalaxy.presentation.DrawingUiState

/** The air around the planet while it is painted. */
private val Atmosphere = Color(0xFF6C9BFF)

/** Bridges the domain's framework-free [Point] and Compose's [Offset]. */
private fun Offset.toPoint() = Point(x, y)

/** The planet as large as its place allows, with everything the child has painted on it. */
@Composable
internal fun DrawingCanvas(
    state: DrawingUiState,
    onStartStroke: (Point) -> Unit,
    onContinueStroke: (Point) -> Unit,
    onEndStroke: () -> Unit,
    onCanvasSizeChanged: (Float, Float) -> Unit,
    modifier: Modifier = Modifier,
) {
    val start by rememberUpdatedState(onStartStroke)
    val proceed by rememberUpdatedState(onContinueStroke)
    val finish by rememberUpdatedState(onEndStroke)
    val live = remember { mutableStateListOf<Point>() }
    val strokes = remember(state.drawing.strokes) { state.drawing.strokes.painted() }

    Canvas(
        modifier =
            modifier
                .onSizeChanged { onCanvasSizeChanged(it.width.toFloat(), it.height.toFloat()) }
                .pointerInput(Unit) {
                    detectDragGestures(
                        onDragStart = { offset ->
                            live.clear()
                            live.add(offset.toPoint())
                            start(offset.toPoint())
                        },
                        onDrag = { change, _ ->
                            change.consume()
                            live.add(change.position.toPoint())
                            proceed(change.position.toPoint())
                        },
                        onDragEnd = {
                            live.clear()
                            finish()
                        },
                        onDragCancel = {
                            live.clear()
                            finish()
                        },
                    )
                },
    ) {
        val planet = PlanetGuide.forCanvas(CanvasSize(size.width, size.height))
        if (!planet.isValid) return@Canvas
        drawPlanet(
            planet = planet,
            design = state.design,
            body = Color(state.drawing.backgroundColorArgb),
            halo = Atmosphere,
            shaped = false,
        ) {
            strokes.forEach { drawFlat(it) }
            if (live.size >= 2) {
                drawBrushLine(softPath(live), Color(state.currentColorArgb), state.brush.widthOn(planet))
            }
        }
    }
}

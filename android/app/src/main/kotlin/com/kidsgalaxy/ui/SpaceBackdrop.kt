package com.kidsgalaxy.ui

import androidx.compose.foundation.Canvas
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.runtime.Composable
import androidx.compose.runtime.remember
import androidx.compose.ui.Modifier
import androidx.compose.ui.geometry.Offset
import androidx.compose.ui.graphics.Brush
import androidx.compose.ui.graphics.Color
import com.kidsgalaxy.ui.theme.KidsGalaxyColors
import kotlin.random.Random

private data class BackdropStar(
    val x: Float,
    val y: Float,
    val radius: Float,
    val alpha: Float,
)

/** Soft night-sky wash behind the kid tablet screens. Stars stay still. */
@Composable
fun SpaceBackdrop(modifier: Modifier = Modifier) {
    val stars =
        remember {
            val random = Random(7)
            List(70) {
                BackdropStar(
                    x = random.nextFloat(),
                    y = random.nextFloat(),
                    radius = 1.2f + random.nextFloat() * 2.4f,
                    alpha = 0.35f + random.nextFloat() * 0.55f,
                )
            }
        }
    Canvas(modifier = modifier.fillMaxSize()) {
        drawRect(
            brush =
                Brush.verticalGradient(
                    colors =
                        listOf(
                            KidsGalaxyColors.spaceBackground,
                            KidsGalaxyColors.spaceMid,
                            KidsGalaxyColors.spaceDeep,
                        ),
                ),
        )
        drawCircle(
            brush =
                Brush.radialGradient(
                    colors = listOf(Color(0x554FC3F7), Color.Transparent),
                    center = Offset(size.width * 0.18f, size.height * 0.12f),
                    radius = size.minDimension * 0.55f,
                ),
            radius = size.minDimension * 0.55f,
            center = Offset(size.width * 0.18f, size.height * 0.12f),
        )
        drawCircle(
            brush =
                Brush.radialGradient(
                    colors = listOf(Color(0x33CE93D8), Color.Transparent),
                    center = Offset(size.width * 0.86f, size.height * 0.78f),
                    radius = size.minDimension * 0.5f,
                ),
            radius = size.minDimension * 0.5f,
            center = Offset(size.width * 0.86f, size.height * 0.78f),
        )
        stars.forEach { star ->
            drawCircle(
                color = Color.White.copy(alpha = star.alpha),
                radius = star.radius,
                center = Offset(star.x * size.width, star.y * size.height),
            )
        }
    }
}

package com.kidsgalaxy.ui

import android.view.View
import androidx.compose.ui.platform.LocalView
import androidx.compose.ui.test.junit4.ComposeContentTestRule
import com.kidsgalaxy.connection.GalaxyTarget
import com.kidsgalaxy.connection.UiLanguage
import com.kidsgalaxy.domain.model.Drawing
import com.kidsgalaxy.domain.model.PlanetGuide
import com.kidsgalaxy.domain.model.Point
import com.kidsgalaxy.domain.repository.PlanetRepository
import com.kidsgalaxy.domain.usecase.SendPlanetUseCase
import com.kidsgalaxy.look.GalaxyTheme
import com.kidsgalaxy.presentation.DrawingViewModel
import kotlinx.coroutines.CompletableDeferred
import kotlin.math.PI
import kotlin.math.cos
import kotlin.math.pow
import kotlin.math.sin

/** A wall that answers when the test wants it to. */
internal class WallInTheTest : PlanetRepository {
    val answer = CompletableDeferred<Result<Unit>>()
    var receivedName: String? = null

    override suspend fun sendPlanet(
        drawing: Drawing,
        name: String,
    ): Result<Unit> {
        receivedName = name
        return answer.await()
    }
}

/** The kid tablet on the whole screen, in front of [wall]. [onView] gets what holds the screen. */
internal fun ComposeContentTestRule.showKidTablet(
    wall: PlanetRepository,
    language: UiLanguage = UiLanguage.ENGLISH,
    onNotLinked: () -> Unit = {},
    onNoAnswer: () -> Unit = {},
    onView: (View) -> Unit = {},
): DrawingViewModel {
    val viewModel = DrawingViewModel(SendPlanetUseCase(wall))
    setContent {
        onView(LocalView.current)
        GalaxyTheme {
            PlanetDrawerScreen(
                galaxy = GalaxyTarget.create("Kids Galaxy", "http://10.0.2.2:8000/"),
                language = language,
                onConfigureGalaxy = {},
                onToggleLanguage = {},
                onNotLinked = onNotLinked,
                onNoAnswer = onNoAnswer,
                viewModel = viewModel,
            )
        }
    }
    waitForIdle()
    return viewModel
}

/** Paint a heart on the planet that is on the screen. Its place and size are in radii of the planet. */
internal fun DrawingViewModel.paintHeart(
    colorArgb: Int,
    across: Float,
    down: Float,
    size: Float,
) {
    val planet = PlanetGuide.forCanvas(uiState.value.drawing.canvasSize)
    changeColor(colorArgb)
    val heart =
        (0..HEART_STEPS).map { step ->
            val angle = 2 * PI * step / HEART_STEPS
            val x = 16 * sin(angle).pow(3)
            val y = -(13 * cos(angle) - 5 * cos(2 * angle) - 2 * cos(3 * angle) - cos(4 * angle))
            Point(
                x = planet.centreX + (across + (x / 16).toFloat() * size) * planet.radius,
                y = planet.centreY + (down + (y / 16).toFloat() * size) * planet.radius,
            )
        }
    startStroke(heart.first())
    heart.drop(1).forEach(::continueStroke)
    endStroke()
}

private const val HEART_STEPS = 48

package com.kidsgalaxy.ui

import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.requiredSize
import androidx.compose.runtime.key
import androidx.compose.ui.Modifier
import androidx.compose.ui.geometry.Offset
import androidx.compose.ui.test.DeviceConfigurationOverride
import androidx.compose.ui.test.ForcedSize
import androidx.compose.ui.test.assertIsDisplayed
import androidx.compose.ui.test.assertIsOn
import androidx.compose.ui.test.getBoundsInRoot
import androidx.compose.ui.test.hasClickAction
import androidx.compose.ui.test.hasContentDescription
import androidx.compose.ui.test.hasText
import androidx.compose.ui.test.junit4.createComposeRule
import androidx.compose.ui.test.onNodeWithContentDescription
import androidx.compose.ui.test.onNodeWithTag
import androidx.compose.ui.test.onNodeWithText
import androidx.compose.ui.test.performClick
import androidx.compose.ui.test.performScrollTo
import androidx.compose.ui.test.performTouchInput
import androidx.compose.ui.test.swipe
import androidx.compose.ui.unit.Dp
import androidx.compose.ui.unit.DpSize
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.height
import androidx.compose.ui.unit.width
import com.kidsgalaxy.connection.GalaxyTarget
import com.kidsgalaxy.connection.UiLanguage
import com.kidsgalaxy.domain.model.Drawing
import com.kidsgalaxy.domain.repository.PlanetRepository
import com.kidsgalaxy.domain.usecase.SendPlanetUseCase
import com.kidsgalaxy.look.GalaxyTheme
import com.kidsgalaxy.look.TOUCH_TARGET
import com.kidsgalaxy.presentation.DrawingViewModel
import org.junit.Assert.assertTrue
import org.junit.Rule
import org.junit.Test
import org.junit.runner.RunWith
import org.robolectric.RobolectricTestRunner
import org.robolectric.RuntimeEnvironment
import org.robolectric.annotation.Config

@RunWith(RobolectricTestRunner::class)
@Config(sdk = [35], qualifiers = "en-rUS")
class CompactKidLayoutTest {
    @get:Rule
    val composeRule = createComposeRule()

    private val galaxy = GalaxyTarget.create("Room Galaxy With A Long Name", "http://10.0.2.2:8000/")

    @Test
    fun `english phone and tablet layouts keep shape paint and friends usable`() {
        screens().forEach { screen ->
            render(screen, UiLanguage.ENGLISH)
            assertStyleStep("Classic", "Ringed", "Spiky mountains", "Next: Paint it!")
            composeRule.onNodeWithTag(KidTestTags.STYLE_NEXT).performClick()
            assertDrawStep(screen, "Name your planet", "Undo", "Clear", "Red")
            composeRule.onNodeWithTag(KidTestTags.DRAW_BACK).performClick()
            composeRule.onNodeWithText("Ringed").performScrollTo().performClick()
            composeRule.onNodeWithTag(KidTestTags.STYLE_NEXT).performClick()
            composeRule.onNodeWithText("Ring color").assertIsDisplayed()
            assertCanvasUsable(screen)
            composeRule.onNodeWithTag(KidTestTags.DRAW_BACK).performClick()
            composeRule.onNodeWithText("Craters").performScrollTo().performClick()
            composeRule.onNodeWithTag(KidTestTags.STYLE_NEXT).performClick()
            composeRule.onNodeWithText("Crater color").assertIsDisplayed()
            assertCanvasUsable(screen)
            composeRule.onNodeWithTag(KidTestTags.DRAW_BACK).performClick()
            composeRule.onNodeWithText("Spiky mountains").performScrollTo().performClick()
            composeRule.onNodeWithTag(KidTestTags.STYLE_NEXT).performClick()
            composeRule.onNodeWithText("Mountain color").assertIsDisplayed()
            assertCanvasUsable(screen)
            goToFriends()
            assertFriendsStep(
                title = "Add space friends",
                friends = listOf("Moon", "Stars", "Satellite", "Astronaut"),
                back = "Back to painting",
                launch = "Launch!",
            )
        }
    }

    @Test
    @Config(sdk = [35], qualifiers = "fr-rCA")
    fun `french phone and tablet layouts keep shape paint and friends usable`() {
        screens().forEach { screen ->
            render(screen, UiLanguage.FRENCH)
            assertStyleStep("Classique", "Avec anneau", "Pics montagneux", "Suivant")
            composeRule.onNodeWithTag(KidTestTags.STYLE_NEXT).performClick()
            assertDrawStep(screen, "Nomme ta planète", "Annuler", "Effacer", "Rouge")
            composeRule.onNodeWithTag(KidTestTags.DRAW_BACK).performClick()
            composeRule.onNodeWithText("Avec anneau").performScrollTo().performClick()
            composeRule.onNodeWithTag(KidTestTags.STYLE_NEXT).performClick()
            composeRule.onNodeWithText("Couleur de l’anneau").assertIsDisplayed()
            assertCanvasUsable(screen)
            composeRule.onNodeWithTag(KidTestTags.DRAW_BACK).performClick()
            composeRule.onNodeWithText("Avec cratères").performScrollTo().performClick()
            composeRule.onNodeWithTag(KidTestTags.STYLE_NEXT).performClick()
            composeRule.onNodeWithText("Couleur des cratères").assertIsDisplayed()
            assertCanvasUsable(screen)
            composeRule.onNodeWithTag(KidTestTags.DRAW_BACK).performClick()
            composeRule.onNodeWithText("Pics montagneux").performScrollTo().performClick()
            composeRule.onNodeWithTag(KidTestTags.STYLE_NEXT).performClick()
            composeRule.onNodeWithText("Couleur des montagnes").assertIsDisplayed()
            assertCanvasUsable(screen)
            goToFriends()
            assertFriendsStep(
                title = "Ajoute des amis",
                friends = listOf("Lune", "Étoiles", "Satellite", "Astronaute"),
                back = "Retour à la peinture",
                launch = "Lancer",
            )
        }
    }

    private fun screens(): List<ScreenSize> =
        listOf(
            ScreenSize("phone-360x640", 360.dp, 640.dp, compact = true),
            ScreenSize("phone-360x740", 360.dp, 740.dp, compact = true),
            ScreenSize("phone-412x915", 412.dp, 915.dp, compact = true),
            ScreenSize("tablet-800x1280", 800.dp, 1280.dp, compact = false),
            ScreenSize("tablet-1280x800", 1280.dp, 800.dp, compact = false),
            ScreenSize("tablet-1024x600", 1024.dp, 600.dp, compact = false),
            ScreenSize("tablet-960x600", 960.dp, 600.dp, compact = false),
        )

    private fun render(
        screen: ScreenSize,
        language: UiLanguage,
    ) {
        val viewModel = DrawingViewModel(SendPlanetUseCase(FakePlanetRepository()))
        val locale = if (language == UiLanguage.FRENCH) "fr-rCA" else "en-rUS"
        RuntimeEnvironment.setQualifiers(
            "$locale-w${screen.width.value.toInt()}dp-h${screen.height.value.toInt()}dp",
        )
        composeRule.setContent {
            DeviceConfigurationOverride(
                DeviceConfigurationOverride.ForcedSize(DpSize(screen.width, screen.height)),
            ) {
                GalaxyTheme {
                    key(screen.name, language) {
                        Box(modifier = Modifier.requiredSize(screen.width, screen.height)) {
                            PlanetDrawerScreen(
                                galaxy = galaxy,
                                language = language,
                                onConfigureGalaxy = {},
                                onToggleLanguage = {},
                                onNotLinked = {},
                                onNoAnswer = {},
                                viewModel = viewModel,
                            )
                        }
                    }
                }
            }
        }
        composeRule.waitForIdle()
    }

    private fun assertStyleStep(
        classic: String,
        ringed: String,
        spiky: String,
        next: String,
    ) {
        composeRule.onNodeWithTag(KidTestTags.STEP_HEADER).assertIsDisplayed()
        composeRule.onNodeWithTag(KidTestTags.LANGUAGE_HOLD).assertIsDisplayed()
        composeRule.onNodeWithTag(KidTestTags.GALAXY_HOLD).assertIsDisplayed()
        composeRule.onNodeWithText(classic).performScrollTo().assertIsDisplayed()
        composeRule.onNodeWithText(ringed).performScrollTo().assertIsDisplayed()
        composeRule.onNodeWithText(spiky).performScrollTo().assertIsDisplayed()
        composeRule.onNodeWithText(next, substring = true).performScrollTo().assertIsDisplayed()
        composeRule.onNodeWithTag(KidTestTags.STYLE_NEXT).performScrollTo().assertIsDisplayed()
        assertTouchTargets()
    }

    private fun assertDrawStep(
        screen: ScreenSize,
        nameLabel: String,
        undo: String,
        clear: String,
        red: String,
    ) {
        composeRule.onNodeWithText(nameLabel).assertIsDisplayed()
        composeRule.onNodeWithTag(KidTestTags.NAME_FIELD).assertIsDisplayed()
        composeRule.onNodeWithTag(KidTestTags.DRAWING_CANVAS).assertIsDisplayed()
        assertCanvasUsable(screen)
        // A phone has room for the pictures of the two, not for their words.
        listOf(undo, clear).forEach { tool ->
            val said = if (screen.compact) hasContentDescription(tool) else hasText(tool)
            composeRule.onNode(said and hasClickAction()).performScrollTo().assertIsDisplayed()
        }
        composeRule.onNodeWithTag(KidTestTags.DRAW_BACK).assertIsDisplayed()
        composeRule.onNodeWithTag(KidTestTags.DRAW_NEXT).assertIsDisplayed()
        composeRule.onNodeWithContentDescription(red).assertExists()
        assertTouchTargets()
    }

    private fun goToFriends() {
        composeRule.onNodeWithTag(KidTestTags.DRAWING_CANVAS).performTouchInput {
            swipe(
                start = Offset(center.x - 28f, center.y - 12f),
                end = Offset(center.x + 28f, center.y + 18f),
                durationMillis = 240,
            )
        }
        composeRule.waitForIdle()
        composeRule.onNodeWithTag(KidTestTags.DRAW_NEXT).performClick()
        composeRule.waitForIdle()
    }

    private fun assertFriendsStep(
        title: String,
        friends: List<String>,
        back: String,
        launch: String,
    ) {
        composeRule.onNodeWithText(title, substring = true).assertIsDisplayed()
        friends.forEach { composeRule.onNodeWithText(it).performScrollTo().assertIsDisplayed() }
        composeRule.onNodeWithText(friends.first()).performScrollTo().performClick()
        composeRule.onNodeWithText(friends.first()).assertIsOn()
        composeRule.onNodeWithContentDescription(back).assertIsDisplayed()
        composeRule.onNodeWithText(launch, substring = true).assertIsDisplayed()
        assertTouchTargets()
    }

    /** Small hands: nothing one can press is smaller than a fingertip. */
    private fun assertTouchTargets() {
        composeRule.onAllNodes(hasClickAction()).fetchSemanticsNodes().forEach { node ->
            // A side is a whole number of pixels, so it can be a part of a pixel short.
            val smallest = with(node.layoutInfo.density) { TOUCH_TARGET.toPx() } - 1f
            assertTrue(
                "${node.config} is ${node.size}, less than $smallest",
                node.size.width >= smallest && node.size.height >= smallest,
            )
        }
    }

    private fun assertCanvasUsable(screen: ScreenSize) {
        val bounds = composeRule.onNodeWithTag(KidTestTags.DRAWING_CANVAS).getBoundsInRoot()
        val minHeight = if (screen.compact) 140.dp else 180.dp
        val minWidth = if (screen.compact) 200.dp else 280.dp
        assertTrue(
            "${screen.name} canvas width ${bounds.width} < $minWidth",
            bounds.width >= minWidth,
        )
        assertTrue(
            "${screen.name} canvas height ${bounds.height} < $minHeight",
            bounds.height >= minHeight,
        )
    }

    private data class ScreenSize(
        val name: String,
        val width: Dp,
        val height: Dp,
        val compact: Boolean,
    )

    private class FakePlanetRepository : PlanetRepository {
        override suspend fun sendPlanet(
            drawing: Drawing,
            name: String,
        ): Result<Unit> = Result.success(Unit)
    }
}

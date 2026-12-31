package com.kidsgalaxy.ui

import androidx.compose.ui.test.assertIsDisplayed
import androidx.compose.ui.test.assertIsEnabled
import androidx.compose.ui.test.assertIsNotEnabled
import androidx.compose.ui.test.junit4.createComposeRule
import androidx.compose.ui.test.onNodeWithTag
import androidx.compose.ui.test.onNodeWithText
import androidx.compose.ui.test.performClick
import androidx.compose.ui.test.performTextInput
import com.kidsgalaxy.domain.model.PlanetStyle
import com.kidsgalaxy.domain.repository.UploadRejectedException
import com.kidsgalaxy.presentation.DrawingViewModel
import org.junit.Assert.assertEquals
import org.junit.Assert.assertTrue
import org.junit.Rule
import org.junit.Test
import org.junit.runner.RunWith
import org.robolectric.RobolectricTestRunner
import org.robolectric.annotation.Config
import java.io.IOException

/** From the last step to the wall, and back to the first step for the next child. */
@RunWith(RobolectricTestRunner::class)
@Config(sdk = [35], qualifiers = "en-rUS-w1280dp-h800dp")
class LaunchTest {
    @get:Rule
    val composeRule = createComposeRule()

    private val wall = WallInTheTest()

    @Test
    fun `the planet flies, the child is sent to the wall, and the next one starts again`() {
        val viewModel = finishPlanet(name = "Mia's hearts")
        composeRule.onNodeWithTag(KidTestTags.LAUNCH).assertIsEnabled().performClick()

        composeRule.onNodeWithText("Flying to the system…").assertIsDisplayed()
        composeRule.onNodeWithTag(KidTestTags.LAUNCH).assertDoesNotExist()

        composeRule.mainClock.autoAdvance = false
        wall.answer.complete(Result.success(Unit))
        composeRule.mainClock.advanceTimeBy(100)
        composeRule.onNodeWithText("Look at the wall!").assertIsDisplayed()
        composeRule.onNodeWithText("Mia's hearts is flying to its place in the sky.").assertIsDisplayed()
        composeRule.onNodeWithTag(KidTestTags.MAKE_ANOTHER).assertIsNotEnabled()

        composeRule.mainClock.autoAdvance = true
        composeRule.onNodeWithTag(KidTestTags.MAKE_ANOTHER).assertIsEnabled().performClick()
        composeRule.onNodeWithText("First, pick your planet shape!").assertIsDisplayed()
        assertEquals("Mia's hearts", wall.receivedName)
        assertTrue("the next child gets an empty planet", viewModel.uiState.value.drawing.isEmpty)
        assertEquals(PlanetStyle.CLASSIC, viewModel.uiState.value.planetStyle)
    }

    @Test
    fun `when the wall does not answer, the planet and its friends are still there`() {
        var asksAboutTheRoom = false
        val viewModel = finishPlanet(name = "", onNoAnswer = { asksAboutTheRoom = true })
        composeRule.onNodeWithText("Moon").performClick()
        composeRule.onNodeWithTag(KidTestTags.LAUNCH).performClick()

        wall.answer.complete(Result.failure(IOException("no Wi-Fi")))
        composeRule.onNodeWithText("Oops!").assertIsDisplayed()
        assertTrue("perhaps another room is here now", asksAboutTheRoom)
        composeRule.onNodeWithText("OK").performClick()

        composeRule.onNodeWithTag(KidTestTags.LAUNCH).assertIsDisplayed().assertIsEnabled()
        assertEquals("My Awesome Planet", wall.receivedName)
        assertEquals(1, viewModel.uiState.value.companions.size)
        assertTrue("the painting stays", !viewModel.uiState.value.drawing.isEmpty)
    }

    @Test
    fun `when the room does not know the tablet any more, an adult has to link it`() {
        var isNotLinked = false
        finishPlanet(name = "", onNotLinked = { isNotLinked = true })
        composeRule.onNodeWithTag(KidTestTags.LAUNCH).performClick()

        wall.answer.complete(Result.failure(UploadRejectedException(403)))
        composeRule.waitForIdle()
        assertTrue(isNotLinked)
        composeRule.onNodeWithText("Oops!").assertDoesNotExist()
    }

    private fun finishPlanet(
        name: String,
        onNotLinked: () -> Unit = {},
        onNoAnswer: () -> Unit = {},
    ): DrawingViewModel {
        val viewModel = composeRule.showKidTablet(wall, onNotLinked = onNotLinked, onNoAnswer = onNoAnswer)
        composeRule.onNodeWithTag(KidTestTags.STYLE_NEXT).performClick()
        composeRule.onNodeWithTag(KidTestTags.DRAW_NEXT).assertIsNotEnabled()
        if (name.isNotEmpty()) composeRule.onNodeWithTag(KidTestTags.NAME_FIELD).performTextInput(name)
        viewModel.paintHeart(KidColors.first(), across = 0f, down = 0f, size = 0.4f)
        composeRule.onNodeWithTag(KidTestTags.DRAW_NEXT).assertIsEnabled().performClick()
        return viewModel
    }
}

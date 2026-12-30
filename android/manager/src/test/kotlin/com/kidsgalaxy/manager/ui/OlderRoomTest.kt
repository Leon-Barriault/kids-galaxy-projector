package com.kidsgalaxy.manager.ui

import androidx.compose.ui.test.assertIsDisplayed
import androidx.compose.ui.test.junit4.createComposeRule
import androidx.compose.ui.test.onNodeWithText
import androidx.compose.ui.test.performClick
import org.junit.Assert.assertFalse
import org.junit.Rule
import org.junit.Test
import org.junit.runner.RunWith
import org.robolectric.RobolectricTestRunner
import org.robolectric.annotation.Config
import org.robolectric.annotation.GraphicsMode

/** The app can be newer than the room. It then offers only what the room can do. */
@RunWith(RobolectricTestRunner::class)
@Config(sdk = [35], qualifiers = "en-rUS-w1280dp-h800dp-land-mdpi")
@GraphicsMode(GraphicsMode.Mode.NATIVE)
class OlderRoomTest {
    @get:Rule
    val composeRule = createComposeRule()

    @Test
    fun `a room without dates keeps its calendar and has no sky for one day`() {
        val tablet = ManagerTablet(composeRule, roomInTheTest().apply { isOlder = true })
        tablet.show()
        tablet.open(ManagerTab.SKY)
        composeRule.onNodeWithText("Tap a holiday to turn it off or on.").assertIsDisplayed()
        composeRule.onNodeWithText("Today only").assertDoesNotExist()
        composeRule.onNodeWithText("Now: Christmas", substring = true).assertDoesNotExist()

        tablet.reach("Halloween").performClick()
        composeRule.waitForIdle()
        assertFalse("halloween" in tablet.room.behavior.enabledThemes)
    }
}

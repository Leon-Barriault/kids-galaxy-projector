package com.kidsgalaxy.connection

import androidx.compose.runtime.Composable
import androidx.compose.ui.test.DeviceConfigurationOverride
import androidx.compose.ui.test.ForcedSize
import androidx.compose.ui.test.assertIsDisplayed
import androidx.compose.ui.test.junit4.createComposeRule
import androidx.compose.ui.test.onNodeWithTag
import androidx.compose.ui.test.onNodeWithText
import androidx.compose.ui.unit.Dp
import androidx.compose.ui.unit.DpSize
import androidx.compose.ui.unit.dp
import com.kidsgalaxy.look.GalaxyTheme
import org.junit.Rule
import org.junit.Test
import org.junit.runner.RunWith
import org.robolectric.RobolectricTestRunner
import org.robolectric.annotation.Config

@RunWith(RobolectricTestRunner::class)
@Config(sdk = [35], qualifiers = "en-rUS")
class CompactEnrollmentLayoutTest {
    @get:Rule
    val composeRule = createComposeRule()

    @Test
    fun `english compact enrollment welcome keeps the scan action visible`() {
        render(360.dp, 640.dp) { Welcome() }
        composeRule.onNodeWithText("Welcome to Kids Galaxy").assertIsDisplayed()
        composeRule.onNodeWithText("Scan the QR code").assertIsDisplayed()
        composeRule.onNodeWithTag(EnrollmentTestTags.PRIMARY_BUTTON).assertIsDisplayed()
    }

    @Test
    @Config(sdk = [35], qualifiers = "fr-rCA")
    fun `french compact enrollment welcome keeps the scan action visible`() {
        render(360.dp, 640.dp) { Welcome() }
        composeRule.onNodeWithText("Bienvenue dans Kids Galaxy").assertIsDisplayed()
        composeRule.onNodeWithText("Scanner le code QR").assertIsDisplayed()
        composeRule.onNodeWithTag(EnrollmentTestTags.PRIMARY_BUTTON).assertIsDisplayed()
    }

    @Test
    fun `tablet enrollment welcome still shows the scan action`() {
        render(800.dp, 1280.dp) { Welcome() }
        composeRule.onNodeWithText("Welcome to Kids Galaxy").assertIsDisplayed()
        composeRule.onNodeWithTag(EnrollmentTestTags.PRIMARY_BUTTON).assertIsDisplayed()
    }

    @Test
    fun `the scanner says what to do on a phone held upright`() {
        render(360.dp, 640.dp) { ScanFrame(isSlow = false, onLamp = {}, onCancel = {}) }
        seeAll("Scan the QR code", "Place the QR code inside the frame.", "Lamp", "Cancel")
    }

    @Test
    @Config(sdk = [35], qualifiers = "fr-rCA")
    fun `the scanner says what helps on a phone that lies on its side`() {
        render(640.dp, 360.dp) { ScanFrame(isSlow = true, onLamp = {}, onCancel = {}) }
        seeAll(
            "Scanner le code QR",
            "Rapprochez la tablette du code, ou allumez la lampe.",
            "Lampe",
            "Annuler",
        )
    }

    private fun seeAll(vararg words: String) {
        words.forEach { composeRule.onNodeWithText(it).assertIsDisplayed() }
    }

    @Composable
    private fun Welcome() {
        TabletEnrollmentFlow(expectedRole = "kid", onLinked = {})
    }

    private fun render(
        width: Dp,
        height: Dp,
        content: @Composable () -> Unit,
    ) {
        composeRule.setContent {
            DeviceConfigurationOverride(
                DeviceConfigurationOverride.ForcedSize(DpSize(width, height)),
            ) {
                GalaxyTheme(content)
            }
        }
        composeRule.waitForIdle()
    }
}

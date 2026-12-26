package com.kidsgalaxy.connection

import androidx.compose.material3.MaterialTheme
import androidx.compose.ui.test.DeviceConfigurationOverride
import androidx.compose.ui.test.ForcedSize
import androidx.compose.ui.test.assertIsDisplayed
import androidx.compose.ui.test.junit4.createComposeRule
import androidx.compose.ui.test.onNodeWithTag
import androidx.compose.ui.test.onNodeWithText
import androidx.compose.ui.unit.DpSize
import androidx.compose.ui.unit.dp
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
        render(360.dp, 640.dp)
        composeRule.onNodeWithText("Welcome to Kids Galaxy").assertIsDisplayed()
        composeRule.onNodeWithText("Scan the QR code").assertIsDisplayed()
        composeRule.onNodeWithTag(EnrollmentTestTags.PRIMARY_BUTTON).assertIsDisplayed()
    }

    @Test
    @Config(sdk = [35], qualifiers = "fr-rCA")
    fun `french compact enrollment welcome keeps the scan action visible`() {
        render(360.dp, 640.dp)
        composeRule.onNodeWithText("Bienvenue dans Kids Galaxy").assertIsDisplayed()
        composeRule.onNodeWithText("Scanner le code QR").assertIsDisplayed()
        composeRule.onNodeWithTag(EnrollmentTestTags.PRIMARY_BUTTON).assertIsDisplayed()
    }

    @Test
    fun `tablet enrollment welcome still shows the scan action`() {
        render(800.dp, 1280.dp)
        composeRule.onNodeWithText("Welcome to Kids Galaxy").assertIsDisplayed()
        composeRule.onNodeWithTag(EnrollmentTestTags.PRIMARY_BUTTON).assertIsDisplayed()
    }

    private fun render(
        width: androidx.compose.ui.unit.Dp,
        height: androidx.compose.ui.unit.Dp,
    ) {
        composeRule.setContent {
            DeviceConfigurationOverride(
                DeviceConfigurationOverride.ForcedSize(DpSize(width, height)),
            ) {
                MaterialTheme {
                    TabletEnrollmentFlow(
                        expectedRole = "kid",
                        onLinked = {},
                    )
                }
            }
        }
        composeRule.waitForIdle()
    }
}

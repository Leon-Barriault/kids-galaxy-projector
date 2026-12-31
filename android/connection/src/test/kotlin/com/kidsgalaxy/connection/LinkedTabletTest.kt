package com.kidsgalaxy.connection

import android.Manifest
import android.app.Application
import androidx.compose.material3.Text
import androidx.compose.ui.test.assertIsDisplayed
import androidx.compose.ui.test.junit4.createComposeRule
import androidx.compose.ui.test.onNodeWithText
import androidx.compose.ui.test.performClick
import androidx.test.core.app.ApplicationProvider
import com.kidsgalaxy.look.GalaxyTheme
import org.junit.Before
import org.junit.Rule
import org.junit.Test
import org.junit.runner.RunWith
import org.robolectric.RobolectricTestRunner
import org.robolectric.Shadows.shadowOf
import org.robolectric.annotation.Config

/** A tablet shows its app while the room knows it. After that it always shows the way back. */
@RunWith(RobolectricTestRunner::class)
@Config(sdk = [35], qualifiers = "en-rUS")
class LinkedTabletTest {
    @get:Rule
    val composeRule = createComposeRule()

    private lateinit var link: TabletLink
    private var answer = LinkCheck.FINE
    private var readCode: (String) -> Unit = {}
    private var cancel: () -> Unit = {}

    @Before
    fun allowTheCamera() {
        shadowOf(ApplicationProvider.getApplicationContext<Application>())
            .grantPermissions(Manifest.permission.CAMERA)
    }

    private fun show(
        hasCard: Boolean = true,
        check: LinkCheck = LinkCheck.FINE,
    ) {
        answer = check
        composeRule.setContent {
            GalaxyTheme {
                LinkedTablet(
                    expectedRole = "kid",
                    hasCard = hasCard,
                    baseUrl = "https://10.0.0.5:8443/",
                    check = { answer },
                    onLinked = {},
                    scanner = { onCancel, onCode ->
                        cancel = onCancel
                        readCode = onCode
                        Text("the camera looks")
                    },
                ) { tablet ->
                    link = tablet
                    Text("the app")
                }
            }
        }
    }

    private fun press(words: String) {
        composeRule.onNodeWithText(words).performClick()
    }

    private fun see(words: String) {
        composeRule.waitForIdle()
        composeRule.onNodeWithText(words).assertIsDisplayed()
    }

    @Test
    fun `a linked tablet shows its app`() {
        show()
        see("the app")
    }

    @Test
    fun `a new tablet shows how to link it`() {
        show(hasCard = false)
        see("Welcome to Kids Galaxy")
    }

    @Test
    fun `a tablet that was removed while it was off hears it at the start`() {
        show(check = LinkCheck.REFUSED)
        see("This tablet is no longer linked")
    }

    @Test
    fun `a room that does not answer changes nothing`() {
        show(check = LinkCheck.NO_ANSWER)
        see("the app")
    }

    @Test
    fun `a room that is erased while the app runs is another room, until somebody keeps the link`() {
        show()
        answer = LinkCheck.NO_ANSWER
        composeRule.runOnIdle { link.onNoAnswer() }
        see("the app")
        answer = LinkCheck.OTHER_ROOM
        composeRule.runOnIdle { link.onNoAnswer() }
        see("This tablet belongs to another room.")
        press("Keep this link")
        composeRule.runOnIdle { link.onNoAnswer() }
        see("the app")
    }

    @Test
    fun `a tablet in another room says so, and may keep its link`() {
        show(check = LinkCheck.OTHER_ROOM)
        see("This tablet belongs to another room.")
        press("Scan the QR code")
        see("the camera looks")
        composeRule.runOnIdle { cancel() }
        see("This tablet belongs to another room.")
        press("Keep this link")
        see("the app")
    }

    @Test
    fun `a tablet that is removed while the app runs is linked again with one code`() {
        show()
        composeRule.runOnIdle { link.onRefused() }
        see("This tablet is no longer linked")

        press("Link again (adult)")
        see("the camera looks")
        composeRule.runOnIdle { cancel() }
        see("This tablet is no longer linked")
    }

    @Test
    fun `an adult can take a linked tablet to another room, or change nothing`() {
        show()
        composeRule.runOnIdle { link.onLinkAgain() }
        see("the camera looks")
        composeRule.runOnIdle { cancel() }
        see("the app")

        composeRule.runOnIdle { link.onLinkAgain() }
        composeRule.runOnIdle { readCode("https://example.com") }
        see("This QR code is not a Kids Galaxy code.")
        press("Scan again")
        composeRule.runOnIdle { readCode("KG1|10.0.0.9|8443|${"ab".repeat(32)}|kid|token-value-123456") }
        see("This tablet is already linked.")
        press("Keep")
        see("the app")
    }
}

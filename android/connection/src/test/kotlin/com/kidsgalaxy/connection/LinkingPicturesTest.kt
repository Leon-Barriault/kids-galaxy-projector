package com.kidsgalaxy.connection

import android.Manifest
import android.app.Application
import android.graphics.Bitmap
import android.view.View
import androidx.compose.runtime.getValue
import androidx.compose.runtime.key
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.setValue
import androidx.compose.ui.platform.LocalView
import androidx.compose.ui.test.junit4.createComposeRule
import androidx.compose.ui.test.onNodeWithTag
import androidx.compose.ui.test.performClick
import androidx.core.view.drawToBitmap
import androidx.test.core.app.ApplicationProvider
import com.kidsgalaxy.look.GalaxyTheme
import com.kidsgalaxy.look.PictureBook
import kotlinx.coroutines.awaitCancellation
import org.junit.Rule
import org.junit.Test
import org.junit.runner.RunWith
import org.robolectric.RobolectricTestRunner
import org.robolectric.Shadows.shadowOf
import org.robolectric.annotation.Config
import org.robolectric.annotation.GraphicsMode

/** Keeps a picture of the screens that link a tablet to the room. */
@RunWith(RobolectricTestRunner::class)
@Config(sdk = [35])
@GraphicsMode(GraphicsMode.Mode.NATIVE)
class LinkingPicturesTest {
    @get:Rule
    val composeRule = createComposeRule()

    @Test
    @Config(qualifiers = "en-rUS-w1280dp-h800dp-land-mdpi")
    fun `a tablet on a stand`() = link("1 Tablet 1280 x 800")

    @Test
    @Config(qualifiers = "fr-rCA-w800dp-h1280dp-port-mdpi")
    fun `a tablet held upright`() = link("2 Upright 800 x 1280")

    @Test
    @Config(qualifiers = "fr-rCA-w360dp-h640dp-port-xhdpi")
    fun `a phone`() = link("3 Phone 360 x 640")

    private fun link(device: String) {
        shadowOf(ApplicationProvider.getApplicationContext<Application>())
            .grantPermissions(Manifest.permission.CAMERA)
        val pictures = mutableListOf<Pair<String, Bitmap>>()
        lateinit var view: View
        var readCode: (String) -> Unit = {}
        var showNumber: (String) -> Unit = {}
        var tablet by mutableStateOf(NEW)

        fun keep(screen: String) {
            composeRule.waitForIdle()
            pictures += screen to view.drawToBitmap()
        }
        composeRule.setContent {
            view = LocalView.current
            GalaxyTheme {
                key(tablet) {
                    TabletEnrollmentFlow(
                        expectedRole = "kid",
                        removed = tablet == REMOVED,
                        otherRoom = tablet == OTHER_ROOM,
                        onKeep = if (tablet == LINKED || tablet == OTHER_ROOM) ({}) else null,
                        onLinked = {},
                        roomJoin = { _, onNumber ->
                            showNumber = onNumber
                            awaitCancellation()
                        },
                        scanner = { onCancel, onCode ->
                            readCode = onCode
                            ScanFrame(isSlow = false, onLamp = {}, onCancel = onCancel)
                        },
                    )
                }
            }
        }
        keep("a new tablet looks for its room")
        composeRule.runOnIdle { showNumber("482913") }
        keep("the number that the manager page shows too")
        composeRule.onNodeWithTag(EnrollmentTestTags.SECONDARY_BUTTON).performClick()
        keep("the frame for the code, without a camera")
        readCode(codeFor("manager"))
        keep("a code for the other tablet")
        tablet = REMOVED
        keep("a tablet that was removed")
        tablet = OTHER_ROOM
        keep("a tablet that belongs to another room")
        tablet = LINKED
        composeRule.waitForIdle()
        readCode(codeFor("kid"))
        keep("a linked tablet reads the code of another room")

        PictureBook(page = "linking", title = "Linking a tablet").add(device, pictures)
    }

    private fun codeFor(role: String) = "KG1|kids-galaxy.local|8443|${"ab".repeat(32)}|$role|token-value-123456"

    private companion object {
        const val NEW = "new"
        const val REMOVED = "removed"
        const val LINKED = "linked"
        const val OTHER_ROOM = "other room"
    }
}

package com.kidsgalaxy.connection

import android.Manifest
import android.app.Application
import androidx.activity.compose.LocalActivityResultRegistryOwner
import androidx.activity.result.ActivityResultRegistry
import androidx.activity.result.ActivityResultRegistryOwner
import androidx.activity.result.contract.ActivityResultContract
import androidx.compose.material3.Text
import androidx.compose.runtime.CompositionLocalProvider
import androidx.compose.ui.test.assertIsDisplayed
import androidx.compose.ui.test.junit4.createComposeRule
import androidx.compose.ui.test.onNodeWithText
import androidx.compose.ui.test.performClick
import androidx.core.app.ActivityOptionsCompat
import androidx.lifecycle.Lifecycle
import androidx.lifecycle.LifecycleOwner
import androidx.lifecycle.LifecycleRegistry
import androidx.lifecycle.compose.LocalLifecycleOwner
import androidx.test.core.app.ApplicationProvider
import com.kidsgalaxy.look.GalaxyTheme
import kotlinx.coroutines.CompletableDeferred
import kotlinx.coroutines.awaitCancellation
import org.junit.Assert.assertTrue
import org.junit.Rule
import org.junit.Test
import org.junit.runner.RunWith
import org.robolectric.RobolectricTestRunner
import org.robolectric.Shadows.shadowOf
import org.robolectric.annotation.Config

/** From the first screen to a code, with a scanner that needs no camera. */
@RunWith(RobolectricTestRunner::class)
@Config(sdk = [35], qualifiers = "en-rUS")
class EnrollmentFlowTest {
    @get:Rule
    val composeRule = createComposeRule()

    private val application = shadowOf(ApplicationProvider.getApplicationContext<Application>())
    private var readCode: (String) -> Unit = {}
    private var cancel: () -> Unit = {}

    private val screen =
        object : LifecycleOwner {
            override val lifecycle = LifecycleRegistry(this)
        }

    /** Nobody allows the camera when the tablet asks. */
    private val refusal =
        object : ActivityResultRegistryOwner {
            override val activityResultRegistry =
                object : ActivityResultRegistry() {
                    override fun <I, O> onLaunch(
                        requestCode: Int,
                        contract: ActivityResultContract<I, O>,
                        input: I,
                        options: ActivityOptionsCompat?,
                    ) {
                        dispatchResult(requestCode, false)
                    }
                }
        }

    private fun show(
        role: String = "kid",
        removed: Boolean = false,
        otherRoom: Boolean = false,
        onKeep: (() -> Unit)? = null,
        roomJoin: RoomJoin = RoomJoin { _, _ -> awaitCancellation() },
    ) {
        screen.lifecycle.currentState = Lifecycle.State.RESUMED
        composeRule.setContent {
            CompositionLocalProvider(
                LocalLifecycleOwner provides screen,
                LocalActivityResultRegistryOwner provides refusal,
            ) {
                GalaxyTheme {
                    TabletEnrollmentFlow(
                        expectedRole = role,
                        removed = removed,
                        otherRoom = otherRoom,
                        onKeep = onKeep,
                        onLinked = {},
                        roomJoin = roomJoin,
                        scanner = { onCancel, onCode ->
                            cancel = onCancel
                            readCode = onCode
                            Text("the camera looks")
                        },
                    )
                }
            }
        }
    }

    private fun press(words: String) {
        composeRule.onNodeWithText(words).performClick()
        composeRule.waitForIdle()
    }

    private fun see(words: String) {
        composeRule.waitForIdle()
        composeRule.onNodeWithText(words).assertIsDisplayed()
    }

    @Test
    fun `a new tablet shows a number and is linked once an adult allows it`() {
        val adult = CompletableDeferred<JoinAnswer>()
        show(
            roomJoin = { _, onNumber ->
                onNumber("482913")
                adult.await()
            },
        )
        see("482 913")
        see("Is this number on the manager page too?")
        adult.complete(JoinAnswer.LINKED)
        see("Tablet linked!")
    }

    @Test
    fun `a tablet of another room looks for this room until somebody keeps the link`() {
        var isKept = false
        lateinit var showNumber: (String) -> Unit
        show(
            otherRoom = true,
            onKeep = { isKept = true },
            roomJoin = { _, onNumber ->
                showNumber = onNumber
                awaitCancellation()
            },
        )
        see("This tablet belongs to another room.")
        see("Ask an adult to open Add a tablet on the manager page.")
        press("Keep this link")
        assertTrue(isKept)
        composeRule.runOnIdle { showNumber("482913") }
        see("482 913")
    }

    @Test
    fun `a refused tablet can ask again`() {
        var asked = 0
        show(
            roomJoin = { _, _ ->
                asked += 1
                if (asked == 1) JoinAnswer.REFUSED else awaitCancellation()
            },
        )
        see("This tablet was not allowed in.")
        press("Try again")
        see("Welcome to Kids Galaxy")
        assertTrue(asked == 2)
    }

    @Test
    fun `a code of something else can be scanned again`() {
        application.grantPermissions(Manifest.permission.CAMERA)
        show()
        press("Scan the QR code")
        readCode("https://example.com")
        see("This QR code is not a Kids Galaxy code.")

        press("Scan again")
        see("the camera looks")
        cancel()
        see("Welcome to Kids Galaxy")
    }

    @Test
    fun `a code for the other tablet names the app to open`() {
        application.grantPermissions(Manifest.permission.CAMERA)
        show(role = "kid")
        press("Scan the QR code")
        readCode("KG1|kids-galaxy.local|8443|${"ab".repeat(32)}|manager|token-value-123456")
        see("This code is for a manager tablet.")
        see("Open the Kids Galaxy Manager app on this tablet, or create a code for a kid tablet.")
    }

    @Test
    fun `a camera that is allowed in the settings looks for the code at once`() {
        application.denyPermissions(Manifest.permission.CAMERA)
        show()
        press("Scan the QR code")
        see("Kids Galaxy uses the camera only to read this code. No photo is kept.")
        press("Allow the camera")
        see("Allow the camera in the tablet settings.")

        screen.lifecycle.currentState = Lifecycle.State.STARTED
        application.grantPermissions(Manifest.permission.CAMERA)
        screen.lifecycle.currentState = Lifecycle.State.RESUMED
        see("the camera looks")
    }

    @Test
    fun `a linked tablet keeps its link when nobody allows the camera`() {
        var isKept = false
        application.denyPermissions(Manifest.permission.CAMERA)
        show(onKeep = { isKept = true })
        press("Allow the camera")
        see("Allow the camera in the tablet settings.")
        press("Cancel")
        assertTrue(isKept)
    }

    @Test
    fun `a removed tablet is not asked whether to replace the link that it lost`() {
        EnrollmentStore(ApplicationProvider.getApplicationContext()).save("card", "room", "signer")
        application.grantPermissions(Manifest.permission.CAMERA)
        show(removed = true)
        press("Link again (adult)")
        readCode("KG1|10.0.0.9|8443|${"ab".repeat(32)}|kid|token-value-123456")
        composeRule.waitForIdle()
        composeRule.onNodeWithText("This tablet is already linked.").assertDoesNotExist()
    }
}

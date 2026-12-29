package com.kidsgalaxy.manager

import com.kidsgalaxy.manager.data.SharedAppDto
import com.kidsgalaxy.manager.data.WifiDto
import kotlinx.coroutines.ExperimentalCoroutinesApi
import kotlinx.coroutines.delay
import kotlinx.coroutines.test.TestScope
import kotlinx.coroutines.test.advanceUntilIdle
import kotlinx.coroutines.test.runTest
import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertNotNull
import org.junit.Assert.assertNull
import org.junit.Assert.assertTrue
import org.junit.Test

/** The Wi-Fi and the app for a new tablet, with a room that answers, refuses or is silent. */
@OptIn(ExperimentalCoroutinesApi::class)
class SharingTest {
    private val room = FakeManagerApi()
    private var now = 1_000L

    /** Somebody has pressed "Add a tablet", and the room has answered. */
    private fun withNewTablet(test: suspend TestScope.(Sharing) -> Unit) =
        runTest {
            val sharing = Sharing(room, this) { now }
            sharing.open()
            advanceUntilIdle()
            test(sharing)
        }

    private val Sharing.shown get() = state.value

    @Test
    fun `a new tablet is for a child until somebody chooses`() =
        withNewTablet { sharing ->
            assertEquals("kid", sharing.shown.role)
            assertEquals("1.3.0", sharing.shown.app?.version)
            assertNull(sharing.shown.wifi)

            sharing.choose("manager")
            assertEquals(room.apps["manager"], sharing.shown.app)
            assertEquals(emptyList<String>(), room.stoppedRoles)
        }

    @Test
    fun `an older room has no app to share`() {
        room.isOlder = true
        withNewTablet { sharing ->
            assertTrue(sharing.shown.hasLooked)
            assertEquals(listOf(AddStep.LINK), sharing.shown.steps)
            assertEquals(AddStep.LINK, sharing.shown.next)
        }
    }

    @Test
    fun `nobody asks for the apps while nobody adds a tablet`() =
        withNewTablet { sharing ->
            sharing.close()
            sharing.look()
            assertEquals(SharingState(), sharing.shown)
        }

    @Test
    fun `the Wi-Fi is typed once and changed when it is wrong`() =
        withNewTablet { sharing ->
            sharing.rememberWifi("KidsGalaxy", "first")
            advanceUntilIdle()
            assertEquals("KidsGalaxy", sharing.shown.wifi?.name)

            sharing.typeWifi()
            assertTrue(sharing.shown.isTypingWifi)
            sharing.rememberWifi("Room 12", "second")
            advanceUntilIdle()
            assertEquals(WifiDto("Room 12", "second"), room.wifi)
            assertEquals("Room 12", sharing.shown.wifi?.name)
            assertFalse(sharing.shown.isTypingWifi)

            sharing.close()
            sharing.open()
            advanceUntilIdle()
            assertEquals("Room 12", sharing.shown.wifi?.name)
        }

    @Test
    fun `one step after the other is the next one`() =
        withNewTablet { sharing ->
            assertEquals(AddStep.WIFI, sharing.shown.next)
            sharing.rememberWifi("KidsGalaxy", "")
            advanceUntilIdle()
            assertEquals(AddStep.APP, sharing.shown.next)
            sharing.shareApp()
            advanceUntilIdle()
            assertEquals(AddStep.LINK, sharing.shown.next)

            // An app that cannot be shared does not stop a tablet that has it.
            room.apps += "manager" to SharedAppDto(problem = "The file is missing.")
            sharing.choose("manager")
            sharing.look()
            assertEquals(AddStep.entries, sharing.shown.steps)
            assertEquals(AddStep.LINK, sharing.shown.next)
        }

    @Test
    fun `a link counts its downloads and closes with its time`() =
        withNewTablet { sharing ->
            sharing.shareApp()
            advanceUntilIdle()
            assertNotNull(sharing.shown.link)
            assertEquals(600, sharing.secondsLeft())

            room.download("kid")
            sharing.look()
            assertEquals(1, sharing.shown.downloads)

            now += 600_000
            assertEquals(0, sharing.secondsLeft())
            sharing.linkIsOver()
            assertNull(sharing.shown.link)
            assertTrue(sharing.shown.wasClosed)
        }

    @Test
    fun `a link that somebody closed on the computer leaves this tablet`() =
        withNewTablet { sharing ->
            sharing.shareApp()
            advanceUntilIdle()
            room.setLink("kid", null)
            sharing.look()
            assertNull(sharing.shown.link)
            assertTrue(sharing.shown.wasClosed)
        }

    @Test
    fun `nobody can get an app over a link that nobody looks at`() =
        withNewTablet { sharing ->
            sharing.shareApp()
            advanceUntilIdle()
            sharing.choose("manager")
            advanceUntilIdle()
            assertEquals(listOf("kid"), room.stoppedRoles)
            assertFalse(sharing.shown.wasClosed)

            sharing.shareApp()
            advanceUntilIdle()
            sharing.stopSharing()
            advanceUntilIdle()
            assertEquals(listOf("kid", "manager"), room.stoppedRoles)
            assertTrue(sharing.shown.wasClosed)

            sharing.shareApp()
            advanceUntilIdle()
            sharing.close()
            advanceUntilIdle()
            assertEquals(listOf("kid", "manager", "manager"), room.stoppedRoles)
        }

    @Test
    fun `a link that opens after the person went on is closed again`() =
        withNewTablet { sharing ->
            room.beforeLinkAnswer = { sharing.choose("manager") }
            sharing.shareApp()
            advanceUntilIdle()
            assertNull(sharing.shown.link)
            assertEquals(listOf("kid"), room.stoppedRoles)
        }

    @Test
    fun `what the room said before a link was opened does not close it`() =
        withNewTablet { sharing ->
            room.beforeAppsAnswer = {
                sharing.shareApp()
                delay(1)
            }
            sharing.look()
            assertNotNull(sharing.shown.link)
            assertFalse(sharing.shown.wasClosed)
        }

    @Test
    fun `the step of the press says why it did not work`() =
        withNewTablet { sharing ->
            room.refusal = "This app file was not made for sharing."
            sharing.shareApp()
            advanceUntilIdle()
            assertEquals(StepTrouble(AddStep.APP, "This app file was not made for sharing."), sharing.shown.trouble)

            room.refusal = null
            room.throwOnSharing = true
            sharing.rememberWifi("KidsGalaxy", "")
            advanceUntilIdle()
            assertEquals(StepTrouble(AddStep.WIFI, null), sharing.shown.trouble)

            room.throwOnSharing = false
            sharing.shareApp()
            advanceUntilIdle()
            assertNull(sharing.shown.trouble)
            assertNotNull(sharing.shown.link)
        }

    @Test
    fun `what is known stays while the room does not answer`() =
        withNewTablet { sharing ->
            room.throwOnSharing = true
            sharing.look()
            assertEquals("1.3.0", sharing.shown.app?.version)
        }
}

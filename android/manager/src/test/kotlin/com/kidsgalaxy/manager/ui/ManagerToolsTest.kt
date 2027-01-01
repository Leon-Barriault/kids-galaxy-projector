package com.kidsgalaxy.manager.ui

import androidx.compose.ui.test.assert
import androidx.compose.ui.test.assertIsDisplayed
import androidx.compose.ui.test.assertIsOff
import androidx.compose.ui.test.assertIsOn
import androidx.compose.ui.test.assertIsSelected
import androidx.compose.ui.test.hasAnyAncestor
import androidx.compose.ui.test.hasStateDescription
import androidx.compose.ui.test.hasText
import androidx.compose.ui.test.isDialog
import androidx.compose.ui.test.junit4.createComposeRule
import androidx.compose.ui.test.onNodeWithContentDescription
import androidx.compose.ui.test.onNodeWithTag
import androidx.compose.ui.test.onNodeWithText
import androidx.compose.ui.test.performClick
import androidx.compose.ui.test.performTextInput
import androidx.compose.ui.test.performTextReplacement
import com.kidsgalaxy.manager.MintFailure
import com.kidsgalaxy.manager.data.JoinRequestDto
import com.kidsgalaxy.manager.data.OneDaySkyDto
import com.kidsgalaxy.manager.data.SharedAppDto
import com.kidsgalaxy.manager.data.TabletDto
import com.kidsgalaxy.manager.data.WifiDto
import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertNull
import org.junit.Assert.assertTrue
import org.junit.Before
import org.junit.Rule
import org.junit.Test
import org.junit.runner.RunWith
import org.robolectric.RobolectricTestRunner
import org.robolectric.annotation.Config
import org.robolectric.annotation.GraphicsMode

/** What an adult presses on the tablet reaches the room, and nothing leaves without a question. */
@RunWith(RobolectricTestRunner::class)
@Config(sdk = [35], qualifiers = "en-rUS-w1280dp-h800dp-land-mdpi")
@GraphicsMode(GraphicsMode.Mode.NATIVE)
class ManagerToolsTest {
    @get:Rule
    val composeRule = createComposeRule()

    private lateinit var tablet: ManagerTablet
    private val room get() = tablet.room

    @Before
    fun showTheTablet() {
        tablet = ManagerTablet(composeRule)
        tablet.show()
    }

    private fun press(words: String) {
        tablet.reach(words).performClick()
        composeRule.waitForIdle()
    }

    private fun answer(words: String) {
        composeRule.onNode(hasText(words) and hasAnyAncestor(isDialog())).performClick()
        composeRule.waitForIdle()
    }

    @Test
    fun `a planet leaves only after a question that names it`() {
        press("Lave")
        press("Remove this planet")
        composeRule
            .onNodeWithText("“Lave” will leave Kids Galaxy and be deleted from the server. This cannot be undone.")
            .assertIsDisplayed()
        answer("Cancel")
        assertNull(room.lastDeletedId)

        press("Remove this planet")
        answer("Remove")
        assertEquals("lave", room.lastDeletedId)
        composeRule.onNodeWithText("Removed “Lave”").assertIsDisplayed()
        composeRule.onNodeWithText("10 planets on the wall").assertIsDisplayed()
    }

    @Test
    fun `the names are erased only after a question and the planets stay`() {
        press("Erase the names")
        answer("Cancel")
        assertEquals("Océana", room.planets.first().name)

        press("Erase the names")
        answer("Erase the names")
        assertTrue(room.planets.all { it.name.isEmpty() })
        composeRule.onNodeWithText("11 planets on the wall").assertIsDisplayed()
    }

    @Test
    fun `clear all empties the wall after a question`() {
        press("Clear all")
        answer("Keep them")
        assertEquals(11, room.planets.size)

        press("Clear all")
        answer("Clear all")
        assertTrue(room.planets.isEmpty())
        composeRule.onNodeWithText("No planets yet — kids can start drawing!").assertIsDisplayed()
    }

    @Test
    fun `planets the wall no longer shows have their own place`() {
        room.placesOnWall = 9
        tablet.look()
        composeRule.waitForIdle()

        composeRule.onNodeWithText("9 planets on the wall").assertIsDisplayed()
        tablet.reach("The wall shows the 9 newest planets. The computer keeps these ones too.").assertIsDisplayed()
        tablet.reach("Jungle").assertIsDisplayed()
    }

    @Test
    fun `the card and the 3D file are asked for the chosen planet`() {
        press("Dino Land")
        press("Print the card")
        assertEquals("dino-land", tablet.exports.lastPrintId)
        press("Save for 3D printing")
        assertEquals("dino-land", tablet.exports.lastStlId)
    }

    @Test
    fun `the calendar says what is on the wall, what comes next and when`() {
        tablet.open(ManagerTab.SKY)
        composeRule.onNodeWithText(WHAT_COMES).assertIsDisplayed()
        tablet.reach("Christmas").assert(hasText("Dec 1–26"))
        tablet.reach("Halloween").assert(hasText("Oct 15 – Nov 1"))
    }

    @Test
    fun `a holiday can be turned off and on again`() {
        tablet.open(ManagerTab.SKY)
        composeRule.onNodeWithText("Tap a holiday to turn it off or on.").assertIsDisplayed()

        press("Halloween")
        assertFalse("halloween" in room.behavior.enabledThemes)
        tablet.reach("Halloween").assertIsOff()

        press("Halloween")
        assertTrue("halloween" in room.behavior.enabledThemes)
        tablet.reach("Halloween").assertIsOn()
    }

    @Test
    fun `by hand the sky is the one that is pressed`() {
        tablet.open(ManagerTab.SKY)
        press("Manual")
        press("Night sky")

        assertEquals("manual", room.behavior.mode)
        assertEquals("night-sky", room.behavior.manualTheme)
    }

    @Test
    fun `a birthday has the sky for one day, with a few words`() {
        tablet.open(ManagerTab.SKY)
        press("Today only")
        composeRule
            .onNodeWithText("Choose the sky for today. At midnight the wall goes on as before.")
            .assertIsDisplayed()
        tablet.reach("Words on the wall").performTextInput("Happy birthday, Léa!")
        press("Birthday")

        assertEquals(OneDaySkyDto("birthday", "Happy birthday, Léa!"), room.behavior.todayOnly)
        assertEquals("auto", room.behavior.mode)
        tablet.reach("Birthday").assertIsSelected()
        tablet.reach("Birthday stays until midnight. Then the wall goes on as before.").assertIsDisplayed()
    }

    @Test
    fun `other words need a button and the calendar ends the day early`() {
        room.behavior = room.behavior.copy(todayOnly = OneDaySkyDto("birthday", "Happy birthday, Léa!"))
        tablet.look()
        tablet.open(ManagerTab.SKY)
        tablet.reach("Words on the wall").performTextReplacement("Happy birthday, Noé!")
        press("Show these words")
        assertEquals("Happy birthday, Noé!", room.behavior.todayOnly?.words)
        composeRule.onNodeWithText("Show these words").assertDoesNotExist()

        press("Automatic")
        assertNull(room.behavior.todayOnly)
        composeRule.onNodeWithText(WHAT_COMES).assertIsDisplayed()
    }

    @Test
    fun `the clean wall hides the words, and the tablet says so`() {
        room.behavior = room.behavior.copy(cleanWall = true)
        tablet.look()
        tablet.open(ManagerTab.SKY)
        press("Today only")
        composeRule
            .onNodeWithText("The clean wall is on, so nobody sees these words.", useUnmergedTree = true)
            .assertIsDisplayed()
    }

    @Test
    fun `the province is chosen from a list`() {
        tablet.open(ManagerTab.SKY)
        press("Québec")
        composeRule.onNodeWithText("Ontario").performClick()
        composeRule.waitForIdle()

        assertEquals("ca-on", room.behavior.region)
    }

    @Test
    fun `the manager chooses how long the newest planet is named`() {
        tablet.open(ManagerTab.SKY)
        press("1 min")
        assertEquals(60, room.behavior.newestNameSeconds)
        press("Always")
        assertEquals(0, room.behavior.newestNameSeconds)
    }

    @Test
    fun `a wall that is off is seen from every tab`() {
        room.roomHealth = room.roomHealth.copy(wallConnected = false)
        tablet.look()
        composeRule.waitForIdle()

        composeRule.onNodeWithText("Health").assert(hasStateDescription("Needs a look"))
        tablet.open(ManagerTab.HEALTH)
        composeRule.onNodeWithText("The wall is not connected").assertIsDisplayed()
    }

    @Test
    fun `a silent room is said until it answers again`() {
        val notice = "The system server does not answer. This tablet keeps trying."
        room.throwOnList = true
        tablet.look()
        composeRule.onNodeWithText(notice).assertIsDisplayed()
        composeRule.onNodeWithText("11 planets on the wall").assertIsDisplayed()

        room.throwOnList = false
        tablet.look()
        composeRule.onNodeWithText(notice).assertDoesNotExist()
    }

    @Test
    fun `a new tablet gets the Wi-Fi, its app and a code that links it`() {
        tablet.open(ManagerTab.TABLETS)
        press("Add a tablet")
        tablet.reach("Wi-Fi password").performTextInput("planets for all")
        press("Show the code")
        assertEquals(WifiDto("KidsGalaxy", "planets for all"), room.wifi)
        composeRule.onNodeWithContentDescription("QR code that joins the Wi-Fi").assertIsDisplayed()

        press("Share the app")
        composeRule.onNodeWithContentDescription("QR code that gets the app").assertIsDisplayed()
        composeRule.onNodeWithText("Closes in 10:00").assertIsDisplayed()
        assertTrue(tablet.view.keepScreenOn)
        room.download("kid")
        tablet.look()
        composeRule.onNodeWithText("Downloads started: 1").assertIsDisplayed()

        press("Show the code")
        assertEquals("kid", room.lastMintRole)
        composeRule.onNodeWithContentDescription("QR code that links one tablet").assertIsDisplayed()
        composeRule.onNodeWithText("This code expires in 5:00").assertIsDisplayed()

        room.tablets += TabletDto("t4", role = "kid", name = "Kid tablet 3", status = "linked", serial = "04")
        tablet.look()
        composeRule.onNodeWithText("Kid tablet 3 is linked").assertIsDisplayed()
        composeRule.onNodeWithText("Room tablets").assertIsDisplayed()
        assertEquals(listOf("kid"), room.stoppedRoles)
        assertFalse(tablet.view.keepScreenOn)
    }

    @Test
    fun `a new tablet is let in once an adult has compared its number`() {
        tablet.open(ManagerTab.TABLETS)
        press("Add a tablet")
        tablet.reach("Waiting for the tablet…").assertIsDisplayed()

        room.asking = mapOf("kid" to listOf(JoinRequestDto(id = "q1", number = "482913")))
        tablet.look()
        tablet.reach("482 913").assertIsDisplayed()
        tablet.reach("Does the tablet show this number?").assertIsDisplayed()
        assertTrue(tablet.view.keepScreenOn)
        press("Allow")
        assertEquals(listOf("q1"), room.allowed)
        tablet.reach("Allowed. The tablet is joining.").assertIsDisplayed()
        composeRule.onNodeWithText("482 913").assertDoesNotExist()

        room.tablets += TabletDto("t4", role = "kid", name = "Kid tablet 3", status = "linked", serial = "04")
        tablet.look()
        composeRule.onNodeWithText("Kid tablet 3 is linked").assertIsDisplayed()
        assertFalse(tablet.view.keepScreenOn)
    }

    @Test
    fun `a tablet with another number is refused`() {
        room.asking = mapOf("kid" to listOf(JoinRequestDto(id = "q1", number = "482913")))
        tablet.open(ManagerTab.TABLETS)
        press("Add a tablet")
        press("No, refuse")
        assertEquals(listOf("q1"), room.refused)
        assertEquals(emptyList<String>(), room.allowed)
        tablet.reach("Waiting for the tablet…").assertIsDisplayed()
    }

    @Test
    fun `removed tablets can be cleared from the list`() {
        tablet.open(ManagerTab.TABLETS)
        tablet.reach("Manager tablets").assertIsDisplayed()
        tablet.reach("Kid tablets").assertIsDisplayed()
        tablet.reach("Tablette de Mia").assertIsDisplayed()
        press("Clear this list")
        assertEquals(listOf("t1", "t3"), room.tablets.map { it.tabletId })
        composeRule.onNodeWithText("Removed tablets").assertDoesNotExist()
    }

    @Test
    fun `each step says why its code is not there`() {
        tablet.open(ManagerTab.TABLETS)
        press("Add a tablet")
        press("Manager tablet or phone")
        room.refusal = "This app file was not made for sharing."
        press("Share the app")
        composeRule.onNodeWithText("This app file was not made for sharing.").assertIsDisplayed()

        room.wifi = WifiDto("KidsGalaxy", "")
        room.mintFailure = MintFailure.Network
        tablet.look()
        press("Show the code")
        val noCode = "The QR code could not be created. Check the system computer, then try again."
        composeRule.onNodeWithText(noCode).assertIsDisplayed()

        room.mintFailure = null
        press("Show the code")
        assertEquals("manager", room.lastMintRole)
        composeRule.onNodeWithText(noCode).assertDoesNotExist()

        press("Back to the tablets")
        assertEquals(listOf<String?>("manager"), room.cancelledRoles)
        composeRule.onNodeWithText("Room tablets").assertIsDisplayed()
    }

    @Test
    fun `an app file that cannot be shared is explained before anybody presses`() {
        room.apps += "kid" to SharedAppDto(problem = "Put the kid app in the folder “apps”.")
        tablet.open(ManagerTab.TABLETS)
        press("Add a tablet")
        composeRule.onNodeWithText("Put the kid app in the folder “apps”.").assertIsDisplayed()
        composeRule.onNodeWithText("Share the app").assertDoesNotExist()
    }

    @Test
    fun `an older room still links a tablet`() {
        room.isOlder = true
        tablet.open(ManagerTab.TABLETS)
        press("Add a tablet")
        composeRule.onNodeWithText("Join the Wi-Fi").assertDoesNotExist()
        composeRule.onNodeWithText("Waiting for the tablet…").assertDoesNotExist()
        press("Show the code")
        composeRule.onNodeWithContentDescription("QR code that links one tablet").assertIsDisplayed()
    }

    @Test
    fun `a tablet is removed after a question and can be linked again`() {
        tablet.open(ManagerTab.TABLETS)
        composeRule.onNodeWithContentDescription("Remove Kid tablet 1").performClick()
        answer("Remove")
        assertEquals("removed", room.tablets.first().status)

        room.mintFailure = MintFailure.Network
        composeRule.onNodeWithContentDescription("Link Kid tablet 1 again").performClick()
        composeRule.waitForIdle()
        composeRule.onNodeWithTag(ManagerTestTags.QR_ERROR).assertIsDisplayed()

        room.mintFailure = null
        press("Try again")
        assertEquals("t1", room.lastRelinkId)
        composeRule.onNodeWithTag(ManagerTestTags.QR_CODE).assertIsDisplayed()

        press("Cancel")
        assertEquals(listOf<String?>("kid"), room.cancelledRoles)
        composeRule.onNodeWithText("Room tablets").assertIsDisplayed()
    }

    private companion object {
        const val WHAT_COMES = "Now: Christmas, until December 26. Next: New Year, from December 27."
    }
}

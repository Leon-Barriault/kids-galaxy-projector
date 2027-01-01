package com.kidsgalaxy.manager.ui

import android.graphics.Bitmap
import androidx.compose.ui.test.junit4.createComposeRule
import androidx.compose.ui.test.performClick
import androidx.compose.ui.test.performTextInput
import androidx.core.view.drawToBitmap
import com.kidsgalaxy.connection.UiLanguage
import com.kidsgalaxy.look.PictureBook
import com.kidsgalaxy.manager.R
import com.kidsgalaxy.manager.data.JoinRequestDto
import org.junit.Assert.assertNotEquals
import org.junit.Rule
import org.junit.Test
import org.junit.runner.RunWith
import org.robolectric.RobolectricTestRunner
import org.robolectric.annotation.Config
import org.robolectric.annotation.GraphicsMode

/** Opens every tab on several tablets and keeps a picture of each. */
@RunWith(RobolectricTestRunner::class)
@Config(sdk = [35])
@GraphicsMode(GraphicsMode.Mode.NATIVE)
class ManagerTabletPicturesTest {
    @get:Rule
    val composeRule = createComposeRule()

    @Test
    @Config(qualifiers = "en-rUS-w1280dp-h800dp-land-mdpi")
    fun `a tablet on a stand`() = openAll("1 Tablet 1280 x 800", UiLanguage.ENGLISH)

    @Test
    @Config(qualifiers = "fr-rCA-w1024dp-h600dp-land-mdpi")
    fun `a small tablet`() = openAll("2 Small tablet 1024 x 600", UiLanguage.FRENCH)

    @Test
    @Config(qualifiers = "fr-rCA-w800dp-h1280dp-port-mdpi")
    fun `a tablet held upright`() = openAll("3 Upright 800 x 1280", UiLanguage.FRENCH)

    @Test
    @Config(qualifiers = "en-rUS-w360dp-h740dp-port-xhdpi")
    fun `a phone`() = openAll("4 Phone 360 x 740", UiLanguage.ENGLISH)

    private fun openAll(
        device: String,
        language: UiLanguage,
    ) {
        val tablet = ManagerTablet(composeRule)
        val pictures = mutableListOf<Pair<String, Bitmap>>()

        fun keep(screen: String) {
            composeRule.waitForIdle()
            pictures += screen to tablet.view.drawToBitmap()
        }

        tablet.show(language)
        keep("planets")
        tablet.reach("Planète Licorne").performClick()
        keep("a planet is chosen")
        assertNotEquals(pictures[0].second.pixels(), pictures[1].second.pixels())

        // The gallery is there again, also where the chosen planet had the screen to itself.
        tablet.open(ManagerTab.HEALTH)
        tablet.open(ManagerTab.PLANETS)
        tablet.reach("Cœurs de Mia").performClick()
        keep("a planet with a moon")

        tablet.open(ManagerTab.SKY)
        tablet.reach(R.string.theme_easter).performClick()
        keep("sky, with the calendar")
        tablet.reach(R.string.theme_manual).performClick()
        tablet.viewModel.setManualTheme("halloween")
        tablet.viewModel.setCometsEnabled(true)
        tablet.viewModel.setPlanetRendering("front-view")
        keep("sky, by hand")
        tablet.reach(R.string.projector_language)
        keep("the wall")
        tablet.reach(R.string.theme_today).performClick()
        tablet.reach(R.string.wall_words).performTextInput(say(R.string.wall_words_example))
        tablet.reach(R.string.theme_birthday).performClick()
        tablet.reach(R.string.theme_today)
        keep("sky, for one day")

        tablet.open(ManagerTab.HEALTH)
        keep("health")
        tablet.open(ManagerTab.TABLETS)
        keep("tablets")
        tablet.reach(R.string.tablets_add).performClick()
        keep("a new tablet")
        tablet.showAllCodes()
        keep("a new tablet, with its codes")
        tablet.room.asking = mapOf("kid" to listOf(JoinRequestDto(id = "q1", number = "482913")))
        tablet.look()
        tablet.reach(R.string.join_same)
        keep("a new tablet, with its number")
        tablet.reach(R.string.back_to_tablets).performClick()
        tablet.reach(R.string.tablet_relink).performClick()
        keep("a tablet is linked again")

        tablet.open(ManagerTab.PLANETS)
        tablet.room.roomHealth =
            tablet.room.roomHealth
                .copy(wallConnected = false)
        tablet.look()
        tablet.room.throwOnList = true
        tablet.look()
        keep("the computer does not answer")

        PictureBook(page = "manager-tablet", title = "Manager tablet").add(device, pictures)
    }

    private fun Bitmap.pixels(): Int {
        val pixels = IntArray(width * height)
        getPixels(pixels, 0, width, 0, 0, width, height)
        return pixels.contentHashCode()
    }
}

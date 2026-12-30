package com.kidsgalaxy.manager.ui

import androidx.compose.ui.test.assertIsDisplayed
import androidx.compose.ui.test.hasClickAction
import androidx.compose.ui.test.junit4.createComposeRule
import androidx.compose.ui.test.onNodeWithTag
import androidx.compose.ui.test.onNodeWithText
import androidx.compose.ui.test.performClick
import androidx.compose.ui.unit.DpSize
import androidx.compose.ui.unit.dp
import com.kidsgalaxy.connection.UiLanguage
import com.kidsgalaxy.look.TOUCH_TARGET
import com.kidsgalaxy.manager.R
import org.junit.Assert.assertEquals
import org.junit.Assert.assertTrue
import org.junit.Rule
import org.junit.Test
import org.junit.runner.RunWith
import org.robolectric.RobolectricTestRunner
import org.robolectric.RuntimeEnvironment
import org.robolectric.annotation.Config
import org.robolectric.annotation.GraphicsMode

/** Every tool is within reach on every screen, in both languages. */
@RunWith(RobolectricTestRunner::class)
@Config(sdk = [35], qualifiers = "en-rUS")
@GraphicsMode(GraphicsMode.Mode.NATIVE)
class CompactManagerLayoutTest {
    @get:Rule
    val composeRule = createComposeRule()

    private val screens =
        listOf(
            DpSize(360.dp, 640.dp),
            DpSize(360.dp, 740.dp),
            DpSize(412.dp, 915.dp),
            DpSize(800.dp, 1280.dp),
            DpSize(1280.dp, 800.dp),
            DpSize(1024.dp, 600.dp),
            DpSize(960.dp, 600.dp),
        )

    @Test
    fun `english tools are within reach`() {
        screens.forEach { screen ->
            useAllTools(screen, UiLanguage.ENGLISH, "en-rUS")
            assertEquals("Sky", say(R.string.tab_sky))
        }
    }

    @Test
    @Config(sdk = [35], qualifiers = "fr-rCA")
    fun `french tools are within reach`() {
        screens.forEach { screen ->
            useAllTools(screen, UiLanguage.FRENCH, "fr-rCA")
            assertEquals("Ciel", say(R.string.tab_sky))
        }
    }

    private fun useAllTools(
        screen: DpSize,
        language: UiLanguage,
        locale: String,
    ) {
        RuntimeEnvironment.setQualifiers(
            "$locale-w${screen.width.value.toInt()}dp-h${screen.height.value.toInt()}dp",
        )
        val tablet = ManagerTablet(composeRule)
        tablet.show(language, galaxyName = "Room Galaxy With A Long Name", size = screen)
        composeRule.onNodeWithTag(ManagerTestTags.LANGUAGE).assertIsDisplayed()
        composeRule.onNodeWithTag(ManagerTestTags.GALAXY).assertIsDisplayed()
        ManagerTab.entries.forEach { composeRule.onNodeWithText(say(it.title)).assertIsDisplayed() }

        planets(tablet, screen)
        sky(tablet, screen)
        tablet.open(ManagerTab.HEALTH)
        listOf(R.string.room_health_title, R.string.room_health_server_ok, R.string.room_health_wall_ok)
            .forEach { tablet.reach(it).assertIsDisplayed() }
        assertTouchTargets(screen)
        tablets(tablet, screen)
    }

    private fun planets(
        tablet: ManagerTablet,
        screen: DpSize,
    ) {
        composeRule.onNodeWithText(say(R.string.planets_on_wall, 11)).assertIsDisplayed()
        composeRule.onNodeWithText(say(R.string.clear_all)).assertIsDisplayed()
        assertTouchTargets(screen)
        tablet.reach(R.string.before_you_leave_why).assertIsDisplayed()
        tablet.reach(R.string.erase_names).assertIsDisplayed()
        tablet.reach("Jungle").performClick()
        listOf(R.string.print_card, R.string.save_model, R.string.remove_this_planet)
            .forEach { tablet.reach(it).assertIsDisplayed() }
        assertTouchTargets(screen)
    }

    private fun sky(
        tablet: ManagerTablet,
        screen: DpSize,
    ) {
        tablet.open(ManagerTab.SKY)
        listOf(R.string.theme, R.string.theme_auto, R.string.theme_manual, R.string.theme_new_year)
            .forEach { tablet.reach(it).assertIsDisplayed() }
        assertTouchTargets(screen)
        listOf(
            R.string.theme_christmas,
            R.string.canadian_region,
            R.string.planet_look_front_view,
            R.string.calm_sky,
            R.string.newest_name_always,
            R.string.flyby_asteroids,
            R.string.projector_french,
        ).forEach { tablet.reach(it).assertIsDisplayed() }
        assertTouchTargets(screen)
        tablet.reach(R.string.theme_today).performClick()
        listOf(R.string.today_choose, R.string.wall_words, R.string.theme_birthday)
            .forEach { tablet.reach(it).assertIsDisplayed() }
        assertTouchTargets(screen)
    }

    private fun tablets(
        tablet: ManagerTablet,
        screen: DpSize,
    ) {
        tablet.open(ManagerTab.TABLETS)
        listOf(R.string.tablets_title, R.string.tablets_add).forEach { tablet.reach(it).assertIsDisplayed() }
        tablet.reach("Manager tablet 1").assertIsDisplayed()
        assertTouchTargets(screen)
        addTablet(tablet, screen)

        tablet.reach(R.string.tablet_relink).performClick()
        composeRule.waitForIdle()
        composeRule.onNodeWithTag(ManagerTestTags.QR_CODE).assertExists()
        listOf(R.string.qr_steps_kid, R.string.qr_new_code, R.string.cancel)
            .forEach { tablet.reach(it).assertIsDisplayed() }
        assertTouchTargets(screen)
    }

    private fun addTablet(
        tablet: ManagerTablet,
        screen: DpSize,
    ) {
        tablet.reach(R.string.tablets_add).performClick()
        listOf(
            R.string.device_kid,
            R.string.device_manager,
            R.string.step_wifi,
            R.string.wifi_name,
            R.string.wifi_password,
            R.string.show_code,
            R.string.step_app,
            R.string.app_share,
            R.string.step_link,
        ).forEach { tablet.reach(it).assertIsDisplayed() }
        assertTouchTargets(screen)

        tablet.showAllCodes()
        listOf(R.string.step_wifi_scan, R.string.wifi_change, R.string.app_stop, R.string.step_link_why)
            .forEach { tablet.reach(it).assertIsDisplayed() }
        assertTouchTargets(screen)
        tablet.reach(R.string.back_to_tablets).performClick()
    }

    private fun assertTouchTargets(screen: DpSize) {
        composeRule.onAllNodes(hasClickAction()).fetchSemanticsNodes().forEach { node ->
            // A side is a whole number of pixels, so it can be a part of a pixel short.
            val smallest = with(node.layoutInfo.density) { TOUCH_TARGET.toPx() } - 1f
            assertTrue(
                "$screen: ${node.config} is ${node.size}, less than $smallest",
                node.size.width >= smallest && node.size.height >= smallest,
            )
        }
    }
}

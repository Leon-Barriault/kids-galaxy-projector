package com.kidsgalaxy.manager.ui

import android.content.Context
import android.view.View
import androidx.annotation.StringRes
import androidx.compose.runtime.Composable
import androidx.compose.runtime.key
import androidx.compose.ui.platform.LocalView
import androidx.compose.ui.test.DeviceConfigurationOverride
import androidx.compose.ui.test.ForcedSize
import androidx.compose.ui.test.SemanticsNodeInteraction
import androidx.compose.ui.test.hasScrollToNodeAction
import androidx.compose.ui.test.hasText
import androidx.compose.ui.test.junit4.ComposeContentTestRule
import androidx.compose.ui.test.onFirst
import androidx.compose.ui.test.onNodeWithText
import androidx.compose.ui.test.performClick
import androidx.compose.ui.test.performScrollTo
import androidx.compose.ui.test.performScrollToNode
import androidx.compose.ui.unit.DpSize
import androidx.test.core.app.ApplicationProvider
import com.kidsgalaxy.connection.GalaxyTarget
import com.kidsgalaxy.connection.UiLanguage
import com.kidsgalaxy.look.GalaxyTheme
import com.kidsgalaxy.manager.FakeManagerApi
import com.kidsgalaxy.manager.FakePlanetExports
import com.kidsgalaxy.manager.ManagerViewModel
import com.kidsgalaxy.manager.TabletsViewModel
import com.kidsgalaxy.manager.data.PlanetDto
import com.kidsgalaxy.manager.data.TabletDto
import com.kidsgalaxy.manager.readPlanetPhoto
import com.kidsgalaxy.manager.testFile
import kotlinx.coroutines.runBlocking
import java.util.Base64

/** The pictures in test/resources/planets come from the real wall. */
private val PlanetsInTheRoom =
    listOf(
        PlanetDto(id = "oceana", name = "Océana", url = "", style = "classic"),
        PlanetDto(id = "planete-licorne", name = "Planète Licorne", url = "", style = "ringed"),
        PlanetDto(id = "dino-land", name = "Dino Land", url = "", style = "spiky"),
        PlanetDto(id = "bonhomme-sourire", name = "Bonhomme Sourire", url = "", style = "classic"),
        PlanetDto(id = "glace-bleue", name = "Glace Bleue", url = "", style = "cratered"),
        PlanetDto(id = "coeurs-de-mia", name = "Cœurs de Mia", url = "", style = "classic"),
        PlanetDto(id = "lave", name = "Lave", url = "", style = "cratered"),
        PlanetDto(id = "tourbillon", name = "Tourbillon", url = "", style = "classic"),
        PlanetDto(id = "pois-pois", name = "Pois-Pois", url = "", style = "classic"),
        PlanetDto(id = "saturne-a-leo", name = "Saturne à Léo", url = "", style = "ringed"),
        PlanetDto(id = "jungle", name = "Jungle", url = "", style = "classic"),
    )

private val TabletsInTheRoom =
    listOf(
        TabletDto(
            tabletId = "t1",
            role = "kid",
            name = "Kid tablet 1",
            status = "linked",
            serial = "01",
            deviceName = "Tablette de Mia",
        ),
        TabletDto(tabletId = "t2", role = "kid", name = "Kid tablet 2", status = "removed", serial = "02"),
        TabletDto(tabletId = "t3", role = "manager", name = "Manager tablet 1", status = "linked", serial = "03"),
    )

/** A room with eleven planets, three tablets and a wall. */
internal fun roomInTheTest(): FakeManagerApi =
    FakeManagerApi().apply {
        planets = PlanetsInTheRoom
        tablets = TabletsInTheRoom
        finishedPictures = PlanetsInTheRoom.associate { it.id to testFile("planets/${it.id}.webp") }
        codePicture = Base64.getEncoder().encodeToString(testFile("example-code.png"))
    }

/** The manager tablet on the whole screen, with a look at [room] behind it. */
internal class ManagerTablet(
    private val composeRule: ComposeContentTestRule,
    val room: FakeManagerApi = roomInTheTest(),
) {
    val exports = FakePlanetExports()
    val viewModel =
        ManagerViewModel(
            api = room,
            exports = exports,
            decodePhoto = { readPlanetPhoto(it) },
        )
    val tabletsViewModel = TabletsViewModel(room)
    lateinit var view: View
        private set

    init {
        look()
    }

    /** What the activity does every few seconds. */
    fun look() =
        runBlocking {
            viewModel.look()
            tabletsViewModel.watchForTablets()
            tabletsViewModel.look()
        }

    /** With a [size], the screen of the test is made to have it. */
    fun show(
        language: UiLanguage = UiLanguage.ENGLISH,
        galaxyName: String = "Kids Galaxy",
        size: DpSize? = null,
    ) {
        composeRule.setContent {
            view = LocalView.current
            if (size == null) {
                Tools(language, galaxyName)
            } else {
                DeviceConfigurationOverride(DeviceConfigurationOverride.ForcedSize(size)) {
                    Tools(language, galaxyName)
                }
            }
        }
        composeRule.waitForIdle()
    }

    @Composable
    private fun Tools(
        language: UiLanguage,
        galaxyName: String,
    ) {
        GalaxyTheme {
            // Another tablet in the same test starts from its first screen.
            key(this) {
                ManagerTools(
                    viewModel = viewModel,
                    tabletsViewModel = tabletsViewModel,
                    galaxy = GalaxyTarget.create(galaxyName, "http://10.0.2.2:8000/"),
                    language = language,
                    onToggleLanguage = {},
                    onConfigureGalaxy = {},
                )
            }
        }
    }

    /** A new tablet can scan the Wi-Fi, its app and its link. */
    fun showAllCodes() {
        tabletsViewModel.sharing.rememberWifi("KidsGalaxy", "")
        tabletsViewModel.sharing.shareApp()
        tabletsViewModel.mint("kid")
        composeRule.waitForIdle()
    }

    fun open(tab: ManagerTab) {
        composeRule.onNodeWithText(say(tab.title)).performClick()
        composeRule.waitForIdle()
    }

    /** Bring [words] onto the screen: from far down in the pictures, or from the strip beside them. */
    fun reach(words: String): SemanticsNodeInteraction {
        val pictures = composeRule.onAllNodes(hasScrollToNodeAction())
        val isKnown = composeRule.onAllNodes(hasText(words)).fetchSemanticsNodes().isNotEmpty()
        if (!isKnown && pictures.fetchSemanticsNodes().isNotEmpty()) {
            pictures.onFirst().performScrollToNode(hasText(words))
        }
        return composeRule.onAllNodes(hasText(words)).onFirst().performScrollTo()
    }

    fun reach(
        @StringRes words: Int,
    ): SemanticsNodeInteraction = reach(say(words))
}

/** The words of the app in the language of the test. */
internal fun say(
    @StringRes words: Int,
    vararg values: Any,
): String = ApplicationProvider.getApplicationContext<Context>().getString(words, *values)

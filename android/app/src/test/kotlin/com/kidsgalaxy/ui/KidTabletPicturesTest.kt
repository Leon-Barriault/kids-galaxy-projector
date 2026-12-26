package com.kidsgalaxy.ui

import android.graphics.Bitmap
import android.view.View
import androidx.compose.ui.test.junit4.createComposeRule
import androidx.compose.ui.test.onNodeWithTag
import androidx.compose.ui.test.performClick
import androidx.compose.ui.test.performTextInput
import androidx.core.view.drawToBitmap
import com.kidsgalaxy.connection.UiLanguage
import com.kidsgalaxy.domain.model.PlanetGuide
import com.kidsgalaxy.domain.model.PlanetStyle
import com.kidsgalaxy.presentation.DrawingViewModel
import org.junit.Assert.assertEquals
import org.junit.Rule
import org.junit.Test
import org.junit.runner.RunWith
import org.robolectric.RobolectricTestRunner
import org.robolectric.annotation.Config
import org.robolectric.annotation.GraphicsMode
import java.io.ByteArrayOutputStream
import java.io.File
import java.util.Base64

/**
 * Plays a whole planet on several tablets and keeps a picture of every screen.
 *
 * GitHub puts them on one page beside the checks of a pull request, so everybody can see how the
 * tablet looks before it is merged. Here: build/pictures/kid-tablet.html.
 */
@RunWith(RobolectricTestRunner::class)
@Config(sdk = [35])
@GraphicsMode(GraphicsMode.Mode.NATIVE)
class KidTabletPicturesTest {
    @get:Rule
    val composeRule = createComposeRule()

    private val wall = WallInTheTest()

    @Test
    @Config(qualifiers = "en-rUS-w1280dp-h800dp-land-mdpi")
    fun `a tablet on the table`() = playAll("1 Tablet 1280 x 800", UiLanguage.ENGLISH, PlanetStyle.entries)

    @Test
    @Config(qualifiers = "fr-rCA-w1024dp-h600dp-land-mdpi")
    fun `a small tablet`() = playAll("2 Small tablet 1024 x 600", UiLanguage.FRENCH, classicAnd(PlanetStyle.RINGED))

    @Test
    @Config(qualifiers = "fr-rCA-w800dp-h1280dp-port-mdpi")
    fun `a tablet held upright`() = playAll("3 Upright 800 x 1280", UiLanguage.FRENCH, classicAnd(PlanetStyle.SPIKY))

    @Test
    @Config(qualifiers = "en-rUS-w360dp-h740dp-port-xhdpi")
    fun `a phone`() = playAll("4 Phone 360 x 740", UiLanguage.ENGLISH, classicAnd(PlanetStyle.CRATERED))

    private fun classicAnd(shape: PlanetStyle) = listOf(PlanetStyle.CLASSIC, shape)

    private fun playAll(
        device: String,
        language: UiLanguage,
        shapes: List<PlanetStyle>,
    ) {
        lateinit var tablet: View
        val viewModel = composeRule.showKidTablet(wall, language) { tablet = it }
        val pictures = mutableListOf<Pair<String, Bitmap>>()

        fun keep(screen: String) {
            composeRule.waitForIdle()
            pictures += screen to tablet.drawToBitmap()
        }

        viewModel.choosePlanetStyle(PlanetStyle.RINGED)
        keep("shape")
        composeRule.onNodeWithTag(KidTestTags.STYLE_NEXT).performClick()
        composeRule.onNodeWithTag(KidTestTags.NAME_FIELD).performTextInput("Cœurs de Mia")
        paint(viewModel)
        shapes.forEach { shape ->
            viewModel.choosePlanetStyle(shape)
            keep("paint, ${shape.wireValue}")
            // Only the classic planet has nothing in front of its lines.
            if (shape == PlanetStyle.CLASSIC) assertTheWhiteLineIsWhite(viewModel, pictures.last().second)
        }

        composeRule.onNodeWithTag(KidTestTags.DRAW_NEXT).performClick()
        FriendPicture.entries.filter { it != FriendPicture.STARS }.forEach { viewModel.toggleCompanion(it.friend) }
        shapes.forEach { shape ->
            viewModel.choosePlanetStyle(shape)
            keep("friends, ${shape.wireValue}")
        }

        composeRule.onNodeWithTag(KidTestTags.LAUNCH).performClick()
        keep("launch")
        composeRule.mainClock.autoAdvance = false
        wall.answer.complete(Result.success(Unit))
        composeRule.mainClock.advanceTimeBy(HALF_WAY_MILLIS)
        keep("on its way")

        PictureBook.add(device, pictures)
    }

    private fun paint(viewModel: DrawingViewModel) {
        viewModel.changeColor(BODY and 0x00FFFFFF)
        viewModel.paintHeart(ROSE, across = -0.24f, down = -0.24f, size = 0.26f)
        viewModel.paintHeart(ROSE, across = -0.24f, down = -0.24f, size = 0.12f)
        viewModel.paintHeart(WHITE, across = 0.30f, down = 0.26f, size = 0.20f)
        viewModel.paintHeart(GOLD, across = 0.28f, down = -0.40f, size = 0.14f)
        composeRule.waitForIdle()
    }

    /** Paint is flat while a child paints: the line has the colour of the ball. */
    private fun assertTheWhiteLineIsWhite(
        viewModel: DrawingViewModel,
        picture: Bitmap,
    ) {
        val drawing = viewModel.uiState.value.drawing
        val canvas =
            composeRule
                .onNodeWithTag(KidTestTags.DRAWING_CANVAS)
                .fetchSemanticsNode()
                .boundsInRoot
        val white = drawing.strokes.first { it.colorArgb == WHITE }
        val planet = PlanetGuide.forCanvas(drawing.canvasSize)
        val point = white.points.first { planet.contains(it) }
        val seen = picture.getPixel((canvas.left + point.x).toInt(), (canvas.top + point.y).toInt())
        assertEquals("ffffffff", Integer.toHexString(seen))
    }

    private companion object {
        const val BODY = 0xFFE91E63.toInt()
        const val ROSE = 0xFFFF80AB.toInt()
        const val GOLD = 0xFFFFD180.toInt()
        const val WHITE = 0xFFFFFFFF.toInt()
        const val HALF_WAY_MILLIS = 1_500L
    }
}

/** One page with all the pictures so far. Every test adds its own, in any order. */
private object PictureBook {
    private val folder = File("build/pictures")

    fun add(
        device: String,
        pictures: List<Pair<String, Bitmap>>,
    ) {
        val figures =
            pictures.joinToString("\n") { (screen, picture) ->
                val jpeg = ByteArrayOutputStream().also { picture.compress(Bitmap.CompressFormat.JPEG, 86, it) }
                val data = Base64.getEncoder().encodeToString(jpeg.toByteArray())
                "<figure><img src=\"data:image/jpeg;base64,$data\"><figcaption>$screen</figcaption></figure>"
            }
        val parts = File(folder, "parts").apply { mkdirs() }
        File(parts, "$device.html").writeText("<h2>${device.drop(2)}</h2>\n<section>\n$figures\n</section>\n")
        val tablets = parts.listFiles().orEmpty().sortedBy { it.name }
        File(folder, "kid-tablet.html").writeText(PAGE_START + tablets.joinToString("\n") { it.readText() })
    }

    private const val PAGE_START =
        """<!doctype html><meta charset="utf-8"><title>Kid tablet</title>
<style>
body { margin: 24px; background: #0e1538; color: #f4f7ff; font: 16px system-ui, sans-serif; }
section { display: flex; flex-wrap: wrap; gap: 20px; }
figure { margin: 0; } img { height: 460px; border-radius: 12px; display: block; }
figcaption { padding: 6px 2px; color: #c5d4f0; }
</style>
"""
}

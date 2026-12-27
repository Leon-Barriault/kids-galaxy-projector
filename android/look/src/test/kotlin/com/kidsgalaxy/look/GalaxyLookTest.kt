package com.kidsgalaxy.look

import android.content.Context
import android.graphics.Bitmap
import android.graphics.BitmapFactory
import androidx.compose.material3.LocalContentColor
import androidx.compose.material3.MaterialTheme
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.compositeOver
import androidx.compose.ui.graphics.luminance
import androidx.compose.ui.test.junit4.createComposeRule
import androidx.test.core.app.ApplicationProvider
import org.junit.Assert.assertEquals
import org.junit.Assert.assertTrue
import org.junit.Rule
import org.junit.Test
import org.junit.runner.RunWith
import org.robolectric.RobolectricTestRunner
import org.robolectric.annotation.Config
import org.robolectric.annotation.GraphicsMode

/** Everybody can read the tablets, on every colour behind the words. */
@RunWith(RobolectricTestRunner::class)
@Config(sdk = [35])
@GraphicsMode(GraphicsMode.Mode.NATIVE)
class GalaxyLookTest {
    @get:Rule
    val composeRule = createComposeRule()

    @Test
    fun `words can be read where the sky is brightest`() {
        val resources = ApplicationProvider.getApplicationContext<Context>().resources
        val sky = BitmapFactory.decodeResource(resources, R.drawable.look_sky)
        val brightest = patchesOf(sky).maxBy { it.luminance() }
        val behindTheWords = brightest.copy(alpha = SKY_STRENGTH).compositeOver(GalaxyColors.night)

        assertReadable(GalaxyColors.text, behindTheWords, enough = 7f)
        assertReadable(GalaxyColors.softText, behindTheWords)
        assertReadable(GalaxyColors.gold, behindTheWords)
    }

    @Test
    fun `words can be read on every surface and button`() {
        with(GalaxyColors) { listOf(night, side, panel, card, raised) }.forEach {
            assertReadable(GalaxyColors.text, it, enough = 7f)
            assertReadable(GalaxyColors.softText, it)
            assertReadable(GalaxyColors.gold, it)
            assertReadable(GalaxyColors.rose, it)
            assertReadable(GalaxyColors.good, it)
            assertReadable(GalaxyColors.warning, it)
        }
        listOf(GalaxyColors.lightGold, GalaxyColors.gold, GalaxyColors.deepGold).forEach {
            assertReadable(GalaxyColors.onGold, it, enough = 7f)
        }
    }

    @Test
    fun `what a screen writes without a colour of its own is light on dark`() {
        var written = Color.Black
        var surface = Color.White
        composeRule.setContent {
            GalaxyTheme {
                written = LocalContentColor.current
                surface = MaterialTheme.colorScheme.surface
            }
        }
        composeRule.waitForIdle()

        assertEquals(GalaxyColors.text, written)
        assertReadable(written, surface, enough = 7f)
    }

    private fun assertReadable(
        text: Color,
        background: Color,
        enough: Float = 4.5f,
    ) {
        val ratio = contrast(text, background)
        assertTrue("$text on $background has a contrast of $ratio, less than $enough", ratio >= enough)
    }

    /** The mean colour of every patch as large as a letter. A star is much smaller. */
    private fun patchesOf(picture: Bitmap): List<Color> {
        val pixels = IntArray(PATCH * PATCH)
        return (0..picture.height - PATCH step PATCH).flatMap { top ->
            (0..picture.width - PATCH step PATCH).map { left ->
                picture.getPixels(pixels, 0, PATCH, left, top, PATCH, PATCH)

                fun mean(channel: (Color) -> Float) = pixels.map { channel(Color(it)) }.average().toFloat()
                Color(mean { it.red }, mean { it.green }, mean { it.blue })
            }
        }
    }

    private companion object {
        const val PATCH = 20
    }
}

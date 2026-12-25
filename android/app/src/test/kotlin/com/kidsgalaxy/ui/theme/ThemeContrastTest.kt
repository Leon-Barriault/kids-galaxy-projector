package com.kidsgalaxy.ui.theme

import androidx.compose.material3.LocalContentColor
import androidx.compose.material3.MaterialTheme
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.test.junit4.createComposeRule
import org.junit.Assert.assertEquals
import org.junit.Assert.assertTrue
import org.junit.Rule
import org.junit.Test
import org.junit.runner.RunWith
import org.robolectric.RobolectricTestRunner
import org.robolectric.annotation.Config

@RunWith(RobolectricTestRunner::class)
@Config(sdk = [35])
class ThemeContrastTest {
    @get:Rule
    val composeRule = createComposeRule()

    private val backdropColors =
        listOf(
            KidsGalaxyColors.spaceBackground,
            KidsGalaxyColors.spaceMid,
            KidsGalaxyColors.spaceDeep,
        )

    @Test
    fun `starlight and slate text stay high contrast on every backdrop stop`() {
        val textColors =
            listOf(
                KidsGalaxyColors.starlight,
                KidsGalaxyColors.softSlate,
                KidsGalaxyColors.primary,
            )
        backdropColors.forEach { background ->
            textColors.forEach { foreground ->
                val ratio = Contrast.ratio(foreground, background)
                assertTrue(
                    "contrast $ratio for $foreground on $background is below WCAG AA",
                    ratio >= 4.5,
                )
            }
            assertTrue(
                "starlight on $background should meet WCAG AAA",
                Contrast.ratio(KidsGalaxyColors.starlight, background) >= 7.0,
            )
        }
    }

    @Test
    fun `theme content color stays starlight even if the host starts from black`() {
        var contentColor = Color.Black
        var onBackground = Color.Black
        var onSurface = Color.Black
        var onSurfaceVariant = Color.Black
        composeRule.setContent {
            KidsGalaxyTheme {
                contentColor = LocalContentColor.current
                onBackground = MaterialTheme.colorScheme.onBackground
                onSurface = MaterialTheme.colorScheme.onSurface
                onSurfaceVariant = MaterialTheme.colorScheme.onSurfaceVariant
            }
        }
        composeRule.waitForIdle()
        assertEquals(KidsGalaxyColors.starlight, contentColor)
        assertEquals(KidsGalaxyColors.starlight, onBackground)
        assertEquals(KidsGalaxyColors.starlight, onSurface)
        assertEquals(KidsGalaxyColors.softSlate, onSurfaceVariant)
        backdropColors.forEach { background ->
            assertTrue(Contrast.ratio(contentColor, background) >= 7.0)
            assertTrue(Contrast.ratio(onSurfaceVariant, background) >= 4.5)
        }
    }
}

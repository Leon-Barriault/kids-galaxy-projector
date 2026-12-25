package com.kidsgalaxy.ui.theme

import androidx.compose.material3.LocalContentColor
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Surface
import androidx.compose.material3.darkColorScheme
import androidx.compose.runtime.Composable
import androidx.compose.runtime.CompositionLocalProvider
import androidx.compose.ui.graphics.Color

/** Night-sky tokens shared by the kid theme, backdrop, and contrast tests. */
object KidsGalaxyColors {
    val spaceBackground = Color(0xFF070B22)
    val spaceMid = Color(0xFF10183A)
    val spaceDeep = Color(0xFF0A0E2A)
    val starlight = Color(0xFFF4F7FF)
    val softSlate = Color(0xFFC5D4F0)
    val outline = Color(0xFF9BB0D3)
    val surface = Color(0xFF12183A)
    val surfaceVariant = Color(0xFF1A2348)
    val primary = Color(0xFF4FC3F7)
    val onPrimary = Color(0xFF00344A)
    val secondary = Color(0xFFFFD54F)
    val onSecondary = Color(0xFF3E2F00)
    val error = Color(0xFFFF6B6B)
}

private val SpaceColorScheme =
    darkColorScheme(
        primary = KidsGalaxyColors.primary,
        onPrimary = KidsGalaxyColors.onPrimary,
        secondary = KidsGalaxyColors.secondary,
        onSecondary = KidsGalaxyColors.onSecondary,
        tertiary = Color(0xFFCE93D8),
        background = KidsGalaxyColors.spaceBackground,
        onBackground = KidsGalaxyColors.starlight,
        surface = KidsGalaxyColors.surface,
        onSurface = KidsGalaxyColors.starlight,
        surfaceVariant = KidsGalaxyColors.surfaceVariant,
        onSurfaceVariant = KidsGalaxyColors.softSlate,
        outline = KidsGalaxyColors.outline,
        error = KidsGalaxyColors.error,
        onError = Color(0xFF3A0000),
    )

@Composable
fun KidsGalaxyTheme(content: @Composable () -> Unit) {
    MaterialTheme(colorScheme = SpaceColorScheme) {
        CompositionLocalProvider(LocalContentColor provides KidsGalaxyColors.starlight) {
            Surface(
                color = KidsGalaxyColors.spaceBackground,
                contentColor = KidsGalaxyColors.starlight,
                content = content,
            )
        }
    }
}

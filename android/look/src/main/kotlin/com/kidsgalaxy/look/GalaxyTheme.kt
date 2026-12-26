package com.kidsgalaxy.look

import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Shapes
import androidx.compose.material3.Surface
import androidx.compose.material3.darkColorScheme
import androidx.compose.runtime.Composable
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.unit.dp

private val NightScheme =
    darkColorScheme(
        primary = GalaxyColors.gold,
        onPrimary = GalaxyColors.onGold,
        secondary = GalaxyColors.softText,
        onSecondary = GalaxyColors.night,
        tertiary = GalaxyColors.lightGold,
        onTertiary = GalaxyColors.onGold,
        background = GalaxyColors.night,
        onBackground = GalaxyColors.text,
        surface = GalaxyColors.panel,
        onSurface = GalaxyColors.text,
        surfaceVariant = GalaxyColors.raised,
        onSurfaceVariant = GalaxyColors.softText,
        surfaceContainerLowest = GalaxyColors.night,
        surfaceContainerLow = GalaxyColors.panel,
        surfaceContainer = GalaxyColors.panel,
        surfaceContainerHigh = GalaxyColors.card,
        surfaceContainerHighest = GalaxyColors.raised,
        outline = GalaxyColors.line,
        outlineVariant = Color(0xFF3A4A94),
        error = GalaxyColors.rose,
        onError = Color(0xFF3A0000),
    )

private val SoftShapes =
    Shapes(
        extraSmall = RoundedCornerShape(12.dp),
        small = RoundedCornerShape(16.dp),
        medium = RoundedCornerShape(20.dp),
        large = RoundedCornerShape(26.dp),
        extraLarge = RoundedCornerShape(32.dp),
    )

/** The look of the wall: night blue, gold, round letters and round corners. */
@Composable
fun GalaxyTheme(content: @Composable () -> Unit) {
    MaterialTheme(colorScheme = NightScheme, shapes = SoftShapes, typography = GalaxyType) {
        Surface(
            color = GalaxyColors.night,
            contentColor = GalaxyColors.text,
            content = content,
        )
    }
}

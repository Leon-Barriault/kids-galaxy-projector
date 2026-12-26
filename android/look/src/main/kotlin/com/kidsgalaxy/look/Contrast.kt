package com.kidsgalaxy.look

import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.luminance

/** How well one colour can be read on another, from 1 to 21, as WCAG counts it. */
fun contrast(
    text: Color,
    background: Color,
): Float {
    val (dark, light) = listOf(text.luminance(), background.luminance()).sorted()
    return (light + 0.05f) / (dark + 0.05f)
}

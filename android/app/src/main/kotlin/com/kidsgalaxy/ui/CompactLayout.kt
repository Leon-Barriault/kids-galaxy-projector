package com.kidsgalaxy.ui

import androidx.compose.runtime.Composable
import androidx.compose.runtime.compositionLocalOf
import androidx.compose.ui.unit.Dp
import androidx.compose.ui.unit.dp

/** Widths below this are treated as compact phone layouts. */
internal val COMPACT_WIDTH = 600.dp

internal val TABLET_MIN_CANVAS_HEIGHT = 220.dp
internal val COMPACT_MIN_CANVAS_HEIGHT = 148.dp
internal val COMPACT_CONTROLS_MAX_HEIGHT = 112.dp
internal val TABLET_SIDE_PANEL_WIDTH = 340.dp
internal val COMPACT_SIDE_PANEL_WIDTH = 280.dp

internal val LocalCompactWidth = compositionLocalOf { false }

internal object KidTestTags {
    const val STEP_HEADER = "kid_step_header"
    const val DRAWING_CANVAS = "kid_drawing_canvas"
    const val NAME_FIELD = "kid_name_field"
    const val STYLE_NEXT = "kid_style_next"
    const val DRAW_BACK = "kid_draw_back"
    const val DRAW_NEXT = "kid_draw_next"
    const val LANGUAGE_HOLD = "kid_language_hold"
    const val GALAXY_HOLD = "kid_galaxy_hold"
    const val TOP_BAR = "kid_top_bar"
    const val DRAW_TITLE = "kid_draw_title"
}

@Composable
internal fun compactCanvasMinHeight(): Dp =
    if (LocalCompactWidth.current) {
        COMPACT_MIN_CANVAS_HEIGHT
    } else {
        TABLET_MIN_CANVAS_HEIGHT
    }

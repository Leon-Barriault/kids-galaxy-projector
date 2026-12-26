package com.kidsgalaxy.ui

import androidx.compose.runtime.Immutable
import androidx.compose.ui.unit.Dp
import androidx.compose.ui.unit.dp
import com.kidsgalaxy.look.TOUCH_TARGET

/** Widths below this are phones, or a tablet held upright beside another app. */
private val NARROW = 600.dp

/** From this height on there is room for large controls. */
private val ROOMY = 700.dp

/** What fits on this tablet. Children hold it both ways, and some are small. */
@Immutable
internal data class KidLayout(
    val width: Dp,
    val height: Dp,
) {
    val isNarrow = width < NARROW

    /** The planet on the left, everything one can press on the right. */
    val isSideBySide = width > height && !isNarrow
    val isRoomy = !isNarrow && height >= ROOMY

    /** Space between things, and around them. */
    val gap =
        when {
            isRoomy -> 16.dp
            isNarrow -> 8.dp
            else -> 10.dp
        }
    val edge = if (isRoomy) 44.dp else 12.dp
    val headerHeight = if (isRoomy) 96.dp else 56.dp
    val button = if (isRoomy) 76.dp else 52.dp
    val toolHeight = if (isRoomy) 64.dp else TOUCH_TARGET
    val sidePanel = (width * 0.32f).coerceIn(300.dp, 410.dp)

    /** Where the tools are: beside the planet or under it. */
    private val toolsWidth = if (isSideBySide) sidePanel else width - edge * 2
    val colorBall =
        when {
            !isRoomy -> TOUCH_TARGET
            isSideBySide -> 66.dp
            else -> 60.dp
        }

    /** All the colours fit in one row. Otherwise there are two. */
    val isWide = toolsWidth >= (colorBall + 8.dp) * COLOR_PLACES
    val colorsPerRow = if (isWide) COLOR_PLACES else COLOR_PLACES / 2
}

/** Nine colours and the bucket. */
private const val COLOR_PLACES = 10

internal object KidTestTags {
    const val STEP_HEADER = "kid_step_header"
    const val DRAWING_CANVAS = "kid_drawing_canvas"
    const val NAME_FIELD = "kid_name_field"
    const val STYLE_NEXT = "kid_style_next"
    const val DRAW_BACK = "kid_draw_back"
    const val DRAW_NEXT = "kid_draw_next"
    const val LANGUAGE_HOLD = "kid_language_hold"
    const val GALAXY_HOLD = "kid_galaxy_hold"
    const val FRIENDS_BACK = "kid_friends_back"
    const val LAUNCH = "kid_launch"
    const val LAUNCHED = "kid_launched"
    const val MAKE_ANOTHER = "kid_make_another"
}

package com.kidsgalaxy.manager.ui

import androidx.compose.runtime.Immutable
import androidx.compose.ui.unit.Dp
import androidx.compose.ui.unit.dp

/** What the name, the shape, the buttons and "Before you leave" need under the picture of a planet. */
private val UNDER_THE_PORTRAIT = 484.dp

/** How the tools share the screen, from a phone to a tablet on a stand. */
@Immutable
internal data class ManagerLayout(
    val width: Dp,
    val height: Dp,
) {
    /** A phone has the tabs at the bottom, under the thumbs. A tablet has them on the left. */
    val isNarrow = width < 600.dp

    /** The tabs have their words beside the pictures instead of under them. */
    val hasWideRail = width >= 1200.dp
    val rail = if (hasWideRail) 196.dp else 104.dp

    /** The chosen planet, or the switches of the wall, stay on the right. */
    val isSideBySide = width >= 900.dp
    val sidePanel = if (hasWideRail) 336.dp else 304.dp

    val edge = if (isNarrow) 16.dp else 28.dp
    val planetCard = if (isNarrow) 140.dp else 148.dp
    val themeCard = if (isNarrow) 150.dp else 190.dp

    /** The steps that add a tablet stand side by side where their codes stay large enough. */
    val stepsInARow =
        when {
            isNarrow -> 1
            isSideBySide -> 3
            else -> 2
        }

    /** Three narrow cards: some titles need two lines there, and the codes still line up. */
    val stepTitle = if (isSideBySide && !hasWideRail) 64.dp else 34.dp

    /** The chosen planet is as large as [room] lets it be. */
    fun portraitIn(room: Dp) = (room - UNDER_THE_PORTRAIT).coerceIn(140.dp, 268.dp)
}

internal object ManagerTestTags {
    const val CHOSEN_PLANET = "manager_chosen_planet"
    const val LANGUAGE = "manager_language"
    const val GALAXY = "manager_galaxy"
    const val QR_CODE = "qr-overlay"
    const val QR_ERROR = "qr-error-panel"
}

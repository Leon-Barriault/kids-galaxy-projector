package com.kidsgalaxy.look

import androidx.compose.ui.graphics.Color

/** The colours of the wall and of its pages, the same on both tablets. */
object GalaxyColors {
    val night = Color(0xFF070B22)

    /** The strips on both sides of the manager's tools. */
    val side = Color(0xFF0B1130)
    val panel = Color(0xFF0E1538)
    val card = Color(0xFF131B45)
    val raised = Color(0xFF1F2B66)

    /** Something one can press, with the sky behind it. */
    val glass = raised.copy(alpha = 0.66f)
    val line = Color(0xFF8A9CCB)
    val text = Color(0xFFF4F7FF)
    val softText = Color(0xFFC5D4F0)
    val gold = Color(0xFFFFC247)
    val lightGold = Color(0xFFFFD572)
    val deepGold = Color(0xFFFFB13B)
    val onGold = Color(0xFF2A1700)
    val rose = Color(0xFFFFA4A4)

    /** Everything is well. */
    val good = Color(0xFFBFF0D6)

    /** Someone should have a look. */
    val warning = Color(0xFFFFD9A0)
}

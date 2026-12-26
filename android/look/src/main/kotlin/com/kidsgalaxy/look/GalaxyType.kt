package com.kidsgalaxy.look

import androidx.compose.material3.Typography
import androidx.compose.ui.text.PlatformTextStyle
import androidx.compose.ui.text.TextStyle
import androidx.compose.ui.text.font.Font
import androidx.compose.ui.text.font.FontFamily
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.style.LineHeightStyle
import androidx.compose.ui.unit.sp

/** Titles and buttons. */
private val Baloo =
    FontFamily(
        Font(R.font.baloo2_bold, FontWeight.Bold),
        Font(R.font.baloo2_extrabold, FontWeight.ExtraBold),
    )

/** Everything one reads. */
private val Nunito =
    FontFamily(
        Font(R.font.nunito_semibold, FontWeight.SemiBold),
        Font(R.font.nunito_bold, FontWeight.Bold),
        Font(R.font.nunito_extrabold, FontWeight.ExtraBold),
    )

/** Baloo brings a lot of air above and below, so every line says how high it is. */
private fun words(
    family: FontFamily,
    weight: FontWeight,
    size: Int,
    lineHeight: Float,
) = TextStyle(
    fontFamily = family,
    fontWeight = weight,
    fontSize = size.sp,
    lineHeight = (size * lineHeight).sp,
    lineHeightStyle =
        LineHeightStyle(
            alignment = LineHeightStyle.Alignment.Center,
            trim = LineHeightStyle.Trim.None,
        ),
    platformStyle = PlatformTextStyle(includeFontPadding = false),
)

private fun title(
    size: Int,
    weight: FontWeight = FontWeight.Bold,
) = words(Baloo, weight, size, lineHeight = 1.15f)

private fun text(
    size: Int,
    weight: FontWeight = FontWeight.SemiBold,
) = words(Nunito, weight, size, lineHeight = 1.35f)

internal val GalaxyType =
    Typography(
        displayLarge = title(76, FontWeight.ExtraBold),
        displayMedium = title(52, FontWeight.ExtraBold),
        displaySmall = title(44),
        headlineLarge = title(38),
        headlineMedium = title(30),
        headlineSmall = title(26),
        titleLarge = title(22),
        titleMedium = text(19, FontWeight.Bold),
        titleSmall = text(16, FontWeight.Bold),
        bodyLarge = text(18),
        bodyMedium = text(16),
        bodySmall = text(14),
        labelLarge = text(18, FontWeight.Bold),
        labelMedium = text(15, FontWeight.Bold),
        labelSmall = text(13, FontWeight.Bold),
    )

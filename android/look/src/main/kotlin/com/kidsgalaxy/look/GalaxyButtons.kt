package com.kidsgalaxy.look

import androidx.compose.foundation.BorderStroke
import androidx.compose.foundation.background
import androidx.compose.foundation.border
import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.PaddingValues
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.RowScope
import androidx.compose.foundation.layout.heightIn
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.shape.CircleShape
import androidx.compose.material3.LocalContentColor
import androidx.compose.material3.LocalTextStyle
import androidx.compose.material3.MaterialTheme
import androidx.compose.runtime.Composable
import androidx.compose.runtime.CompositionLocalProvider
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.alpha
import androidx.compose.ui.draw.clip
import androidx.compose.ui.draw.drawBehind
import androidx.compose.ui.geometry.CornerRadius
import androidx.compose.ui.geometry.Offset
import androidx.compose.ui.geometry.Size
import androidx.compose.ui.graphics.Brush
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.Shape
import androidx.compose.ui.graphics.SolidColor
import androidx.compose.ui.graphics.drawscope.DrawScope
import androidx.compose.ui.semantics.Role
import androidx.compose.ui.text.TextStyle
import androidx.compose.ui.unit.Dp
import androidx.compose.ui.unit.dp

/** Small hands need room. Nothing one touches is smaller than this. */
val TOUCH_TARGET = 48.dp

private const val SWITCHED_OFF = 0.4f
private const val GLOW_RINGS = 8

private val Gold = Brush.verticalGradient(listOf(GalaxyColors.lightGold, GalaxyColors.deepGold))

/** The one thing to do next. It glows, and there is only one on a screen. */
@Composable
fun GoldButton(
    onClick: () -> Unit,
    modifier: Modifier = Modifier,
    enabled: Boolean = true,
    minHeight: Dp = 64.dp,
    textStyle: TextStyle = MaterialTheme.typography.headlineSmall,
    content: @Composable RowScope.() -> Unit,
) {
    PillButton(
        onClick = onClick,
        modifier = if (enabled) modifier.drawBehind { drawGlow(GalaxyColors.gold, 22.dp) } else modifier,
        enabled = enabled,
        minHeight = minHeight,
        fill = Gold,
        shape = CircleShape,
        border = null,
        contentColor = GalaxyColors.onGold,
        contentPadding = PaddingValues(horizontal = 24.dp, vertical = 8.dp),
        textStyle = textStyle,
        content = content,
    )
}

/** Everything else one can press. */
@Composable
fun QuietButton(
    onClick: () -> Unit,
    modifier: Modifier = Modifier,
    enabled: Boolean = true,
    minHeight: Dp = TOUCH_TARGET,
    shape: Shape = CircleShape,
    border: BorderStroke? = null,
    contentColor: Color = GalaxyColors.text,
    contentPadding: PaddingValues = PaddingValues(horizontal = 16.dp, vertical = 6.dp),
    textStyle: TextStyle = MaterialTheme.typography.labelLarge,
    content: @Composable RowScope.() -> Unit,
) {
    PillButton(
        onClick = onClick,
        modifier = modifier,
        enabled = enabled,
        minHeight = minHeight,
        fill = SolidColor(GalaxyColors.glass),
        shape = shape,
        border = border,
        contentColor = contentColor,
        contentPadding = contentPadding,
        textStyle = textStyle,
        content = content,
    )
}

@Composable
private fun PillButton(
    onClick: () -> Unit,
    modifier: Modifier,
    enabled: Boolean,
    minHeight: Dp,
    fill: Brush,
    shape: Shape,
    border: BorderStroke?,
    contentColor: Color,
    contentPadding: PaddingValues,
    textStyle: TextStyle,
    content: @Composable RowScope.() -> Unit,
) {
    Row(
        modifier =
            modifier
                .alpha(if (enabled) 1f else SWITCHED_OFF)
                .clip(shape)
                .background(fill)
                .then(if (border == null) Modifier else Modifier.border(border, shape))
                .clickable(enabled = enabled, role = Role.Button, onClick = onClick)
                .heightIn(min = minHeight)
                .padding(contentPadding),
        horizontalArrangement = Arrangement.Center,
        verticalAlignment = Alignment.CenterVertically,
    ) {
        CompositionLocalProvider(
            LocalContentColor provides contentColor,
            LocalTextStyle provides textStyle.copy(color = contentColor),
        ) {
            content()
        }
    }
}

/** A soft light around something round. Every version of Android draws it the same way. */
fun DrawScope.drawGlow(
    color: Color,
    reach: Dp,
) {
    repeat(GLOW_RINGS) { ring ->
        val grow = reach.toPx() * (ring + 1) / GLOW_RINGS
        val height = size.height + 2 * grow
        drawRoundRect(
            color = color.copy(alpha = 0.05f),
            topLeft = Offset(-grow, -grow),
            size = Size(size.width + 2 * grow, height),
            cornerRadius = CornerRadius(height / 2),
        )
    }
}

package com.kidsgalaxy.ui

import androidx.annotation.DrawableRes
import androidx.compose.foundation.Canvas
import androidx.compose.foundation.background
import androidx.compose.foundation.border
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.PaddingValues
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.RowScope
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.layout.width
import androidx.compose.foundation.selection.selectable
import androidx.compose.foundation.selection.selectableGroup
import androidx.compose.foundation.shape.CircleShape
import androidx.compose.material3.Icon
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.geometry.Offset
import androidx.compose.ui.graphics.Brush
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.drawscope.DrawScope
import androidx.compose.ui.graphics.drawscope.Stroke
import androidx.compose.ui.res.painterResource
import androidx.compose.ui.res.stringResource
import androidx.compose.ui.semantics.Role
import androidx.compose.ui.semantics.contentDescription
import androidx.compose.ui.semantics.semantics
import androidx.compose.ui.unit.Dp
import androidx.compose.ui.unit.dp
import com.kidsgalaxy.R
import com.kidsgalaxy.domain.model.BrushSize
import com.kidsgalaxy.domain.model.DEFAULT_CRATER_COLOR_ARGB
import com.kidsgalaxy.domain.model.DEFAULT_MOUNTAIN_COLOR_ARGB
import com.kidsgalaxy.domain.model.DEFAULT_RING_COLOR_ARGB
import com.kidsgalaxy.domain.model.PlanetGuide
import com.kidsgalaxy.look.GalaxyColors
import com.kidsgalaxy.look.QuietButton
import com.kidsgalaxy.presentation.DrawingUiState

internal val KidColors: List<Int> =
    listOf(
        0xFFE53935.toInt(),
        0xFFFF9800.toInt(),
        0xFFFFEB3B.toInt(),
        0xFF4CAF50.toInt(),
        0xFF2196F3.toInt(),
        0xFF9C27B0.toInt(),
        0xFFE91E63.toInt(),
        0xFF000000.toInt(),
        0xFFFFFFFF.toInt(),
    )

internal val RingColors: List<Int> =
    listOf(
        DEFAULT_RING_COLOR_ARGB,
        0xFFFFC107.toInt(),
        0xFF4FC3F7.toInt(),
        0xFFFF7043.toInt(),
        0xFF66BB6A.toInt(),
        0xFFFFFFFF.toInt(),
    )

internal val CraterColors: List<Int> =
    listOf(
        DEFAULT_CRATER_COLOR_ARGB,
        0xFF4FC3F7.toInt(),
        0xFFAB47BC.toInt(),
        0xFFFF7043.toInt(),
        0xFF66BB6A.toInt(),
        0xFFFFFFFF.toInt(),
    )

internal val MountainColors: List<Int> =
    listOf(
        DEFAULT_MOUNTAIN_COLOR_ARGB,
        0xFF66BB6A.toInt(),
        0xFFFF7043.toInt(),
        0xFFFFC107.toInt(),
        0xFFAB47BC.toInt(),
        0xFFFFFFFF.toInt(),
    )

/** A dot this small can still be seen, even when the real line is thinner. */
private val SMALLEST_DOT = 6.dp

/** Nine colours to paint with, and the bucket that paints the whole planet. */
@Composable
internal fun PaintColors(
    layout: KidLayout,
    selectedColorArgb: Int,
    onColorChange: (Int) -> Unit,
) {
    val places: List<Int?> = KidColors + null
    Column(verticalArrangement = Arrangement.spacedBy(layout.gap * 0.75f)) {
        places.chunked(layout.colorsPerRow).forEach { row ->
            Row(
                horizontalArrangement = Arrangement.SpaceBetween,
                modifier = Modifier.fillMaxWidth().selectableGroup(),
            ) {
                row.forEach { colorArgb ->
                    if (colorArgb == null) {
                        // A colour without its alpha tells the view model to fill the planet.
                        FillButton(layout.colorBall) { onColorChange(selectedColorArgb and 0x00FFFFFF) }
                    } else {
                        ColorBall(
                            colorArgb = colorArgb,
                            isSelected = colorArgb == selectedColorArgb,
                            diameter = layout.colorBall,
                            onPick = { onColorChange(colorArgb) },
                        )
                    }
                }
            }
        }
    }
}

/** The colour of the ring, of the craters or of the mountains. */
@Composable
internal fun FeatureColors(
    layout: KidLayout,
    title: String,
    colors: List<Int>,
    selectedColorArgb: Int,
    onColorChange: (Int) -> Unit,
) {
    val type = MaterialTheme.typography
    Column(verticalArrangement = Arrangement.spacedBy(4.dp)) {
        Text(
            text = title,
            style = if (layout.isRoomy) type.titleMedium else type.labelMedium,
            color = GalaxyColors.softText,
        )
        Row(
            horizontalArrangement = if (layout.isWide) Arrangement.spacedBy(layout.gap) else Arrangement.SpaceBetween,
            modifier = Modifier.fillMaxWidth().selectableGroup(),
        ) {
            colors.forEach { colorArgb ->
                ColorBall(
                    colorArgb = colorArgb,
                    isSelected = colorArgb == selectedColorArgb,
                    diameter = minOf(layout.colorBall, 56.dp),
                    onPick = { onColorChange(colorArgb) },
                )
            }
        }
    }
}

/** A ball of paint. A golden ring goes round the one that is in use. */
@Composable
private fun ColorBall(
    colorArgb: Int,
    isSelected: Boolean,
    diameter: Dp,
    onPick: () -> Unit,
) {
    val name = colorContentDescription(colorArgb)
    Canvas(
        modifier =
            Modifier
                .size(diameter)
                .clip(CircleShape)
                .selectable(selected = isSelected, role = Role.RadioButton, onClick = onPick)
                .semantics { contentDescription = name },
    ) {
        val edge = size.minDimension / 2f
        val ring = 4.dp.toPx()
        drawBall(Color(colorArgb), radius = if (isSelected) edge - ring * 1.75f else edge - 1.dp.toPx())
        if (isSelected) drawCircle(GalaxyColors.gold, radius = edge - ring / 2f, style = Stroke(ring))
    }
}

private fun DrawScope.drawBall(
    color: Color,
    radius: Float,
) {
    drawCircle(color = color, radius = radius)
    drawCircle(
        brush =
            Brush.radialGradient(
                0.55f to Color.Black.copy(alpha = 0f),
                1f to Color.Black.copy(alpha = 0.34f),
                center = center + Offset(-0.25f * radius, -0.30f * radius),
                radius = 1.45f * radius,
            ),
        radius = radius,
    )
    drawCircle(
        brush =
            Brush.radialGradient(
                0f to Color.White.copy(alpha = 0.78f),
                1f to Color.White.copy(alpha = 0f),
                center = center + Offset(-0.34f * radius, -0.38f * radius),
                radius = 0.62f * radius,
            ),
        radius = radius,
    )
    // Black paint is seen against the night, too.
    drawCircle(color = Color.White.copy(alpha = 0.28f), radius = radius, style = Stroke(1.dp.toPx()))
}

@Composable
private fun FillButton(
    side: Dp,
    onFill: () -> Unit,
) {
    QuietButton(
        onClick = onFill,
        minHeight = side,
        shape = MaterialTheme.shapes.medium,
        contentPadding = PaddingValues(0.dp),
        modifier = Modifier.width(side),
    ) {
        Icon(
            painter = painterResource(R.drawable.ic_fill),
            contentDescription = stringResource(R.string.fill_background),
            modifier = Modifier.size(side * 0.5f),
        )
    }
}

/** Three dots, each as large as the line it paints. */
@Composable
internal fun BrushSizes(
    layout: KidLayout,
    state: DrawingUiState,
    onBrushChange: (BrushSize) -> Unit,
    modifier: Modifier = Modifier,
) {
    val planet = PlanetGuide.forCanvas(state.drawing.canvasSize)
    Row(
        horizontalArrangement = Arrangement.spacedBy(layout.gap * 0.75f),
        modifier = modifier.selectableGroup(),
    ) {
        BrushSize.entries.forEach { brush ->
            BrushDot(
                layout = layout,
                width = brush.widthOn(planet),
                color = Color(state.currentColorArgb),
                name = stringResource(brush.label),
                isSelected = brush == state.brush,
                onPick = { onBrushChange(brush) },
                modifier = Modifier.weight(1f),
            )
        }
    }
}

private val BrushSize.label: Int
    get() =
        when (this) {
            BrushSize.SMALL -> R.string.brush_small
            BrushSize.MEDIUM -> R.string.brush_medium
            BrushSize.BIG -> R.string.brush_big
        }

@Composable
private fun BrushDot(
    layout: KidLayout,
    width: Float,
    color: Color,
    name: String,
    isSelected: Boolean,
    onPick: () -> Unit,
    modifier: Modifier,
) {
    val shape = MaterialTheme.shapes.medium
    Box(
        modifier =
            modifier
                .height(layout.toolHeight)
                .clip(shape)
                .background(if (isSelected) GalaxyColors.gold.copy(alpha = 0.22f) else GalaxyColors.glass)
                .then(if (isSelected) Modifier.border(3.dp, GalaxyColors.gold, shape) else Modifier)
                .selectable(selected = isSelected, role = Role.RadioButton, onClick = onPick)
                .semantics { contentDescription = name },
    ) {
        Canvas(modifier = Modifier.fillMaxSize()) {
            val largest = size.height - 10.dp.toPx()
            val dot = width.coerceIn(SMALLEST_DOT.toPx(), largest) / 2f
            drawCircle(color = color, radius = dot)
            drawCircle(color = Color.White.copy(alpha = 0.5f), radius = dot, style = Stroke(1.dp.toPx()))
        }
    }
}

/** Take back the last line, or all of them. A phone has room for the pictures only. */
@Composable
internal fun UndoAndClear(
    layout: KidLayout,
    canUndo: Boolean,
    onUndo: () -> Unit,
    onClear: () -> Unit,
    modifier: Modifier = Modifier,
) {
    Row(horizontalArrangement = Arrangement.spacedBy(layout.gap * 0.75f), modifier = modifier) {
        ToolButton(layout, R.drawable.ic_undo, stringResource(R.string.undo), GalaxyColors.text, canUndo, onUndo)
        ToolButton(layout, R.drawable.ic_clear, stringResource(R.string.clear), GalaxyColors.rose, canUndo, onClear)
    }
}

@Composable
private fun RowScope.ToolButton(
    layout: KidLayout,
    @DrawableRes icon: Int,
    words: String,
    color: Color,
    enabled: Boolean,
    onClick: () -> Unit,
) {
    val hasWords = !layout.isNarrow
    QuietButton(
        onClick = onClick,
        enabled = enabled,
        minHeight = layout.toolHeight,
        shape = MaterialTheme.shapes.medium,
        contentColor = color,
        contentPadding = PaddingValues(horizontal = 12.dp),
        modifier = if (hasWords) Modifier.weight(1f) else Modifier.width(layout.colorBall),
    ) {
        Icon(
            painter = painterResource(icon),
            contentDescription = if (hasWords) null else words,
            modifier = Modifier.size(24.dp),
        )
        if (hasWords) {
            Spacer(modifier = Modifier.width(8.dp))
            Text(text = words, maxLines = 1)
        }
    }
}

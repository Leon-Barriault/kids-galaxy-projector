package com.kidsgalaxy.ui

import androidx.annotation.DrawableRes
import androidx.annotation.StringRes
import androidx.compose.animation.core.Spring
import androidx.compose.animation.core.animateFloatAsState
import androidx.compose.animation.core.spring
import androidx.compose.foundation.Image
import androidx.compose.foundation.interaction.MutableInteractionSource
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.BoxWithConstraints
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.heightIn
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.requiredSize
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.layout.width
import androidx.compose.foundation.layout.widthIn
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.selection.selectable
import androidx.compose.foundation.selection.selectableGroup
import androidx.compose.foundation.verticalScroll
import androidx.compose.material3.Icon
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.remember
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.drawBehind
import androidx.compose.ui.graphics.Brush
import androidx.compose.ui.graphics.Path
import androidx.compose.ui.graphics.drawscope.DrawScope
import androidx.compose.ui.graphics.drawscope.Stroke
import androidx.compose.ui.graphics.graphicsLayer
import androidx.compose.ui.platform.testTag
import androidx.compose.ui.res.painterResource
import androidx.compose.ui.res.stringResource
import androidx.compose.ui.semantics.Role
import androidx.compose.ui.text.style.TextAlign
import androidx.compose.ui.unit.Dp
import androidx.compose.ui.unit.dp
import com.kidsgalaxy.R
import com.kidsgalaxy.domain.model.PlanetStyle
import com.kidsgalaxy.look.GalaxyColors
import com.kidsgalaxy.look.GoldButton

/** Room for a picture and its peaks, in planets. */
private const val SLOT = 1.3f

/** How much lower the outer two of four stand, in planets. */
private const val DROP = 0.28f

/** A shape as the wall shows it. A ring or a peak makes its picture wider than the planet. */
private enum class ShapeChoice(
    val style: PlanetStyle,
    @StringRes val label: Int,
    @DrawableRes val picture: Int,
    /** The width of the picture, in planets. */
    val frame: Float,
) {
    CLASSIC(PlanetStyle.CLASSIC, R.string.style_classic, R.drawable.shape_classic, 1.086f),
    RINGED(PlanetStyle.RINGED, R.string.style_ringed, R.drawable.shape_ringed, 1.894f),
    CRATERED(PlanetStyle.CRATERED, R.string.style_cratered, R.drawable.shape_cratered, 1.181f),
    SPIKY(PlanetStyle.SPIKY, R.string.style_spiky, R.drawable.shape_spiky, 1.429f),
}

@Composable
internal fun ShapeStep(
    layout: KidLayout,
    picked: PlanetStyle,
    onPick: (PlanetStyle) -> Unit,
    onNext: () -> Unit,
) {
    BoxWithConstraints(modifier = Modifier.fillMaxSize()) {
        val room = maxHeight
        Column(
            modifier =
                Modifier
                    .verticalScroll(rememberScrollState())
                    .heightIn(min = room)
                    .fillMaxWidth()
                    .padding(top = layout.gap / 2, bottom = if (layout.isRoomy) 36.dp else 16.dp),
            horizontalAlignment = Alignment.CenterHorizontally,
            verticalArrangement = Arrangement.SpaceBetween,
        ) {
            Box(modifier = Modifier.padding(horizontal = layout.edge)) {
                StepTitle(
                    layout = layout,
                    title = stringResource(R.string.style_intro_title),
                    sentence =
                        stringResource(
                            if (picked == PlanetStyle.SPIKY) R.string.style_spiky_help else R.string.style_intro_body,
                        ),
                )
            }
            if (layout.isSideBySide) {
                ShapesOnOrbit(layout, picked, onPick)
            } else {
                ShapesInPairs(layout, picked, onPick)
            }
            GoldButton(
                onClick = onNext,
                minHeight = layout.button,
                modifier =
                    Modifier
                        .then(if (layout.isNarrow) Modifier.fillMaxWidth() else Modifier.widthIn(min = 360.dp))
                        .padding(horizontal = layout.edge)
                        .testTag(KidTestTags.STYLE_NEXT),
            ) {
                Text(text = stringResource(R.string.next_paint), textAlign = TextAlign.Center)
                Spacer(modifier = Modifier.width(14.dp))
                Icon(
                    painter = painterResource(R.drawable.ic_arrow_forward),
                    contentDescription = null,
                    modifier = Modifier.size(28.dp),
                )
            }
        }
    }
}

/** What the step asks for, in large letters, and what it means. */
@Composable
internal fun StepTitle(
    layout: KidLayout,
    title: String,
    sentence: String,
    isBesidePlanet: Boolean = false,
) {
    val type = MaterialTheme.typography
    val textAlign = if (isBesidePlanet) TextAlign.Start else TextAlign.Center
    Column(modifier = Modifier.fillMaxWidth()) {
        Text(
            text = title,
            style =
                when {
                    !layout.isRoomy -> type.headlineSmall
                    isBesidePlanet -> type.headlineLarge
                    else -> type.displaySmall
                },
            textAlign = textAlign,
            modifier = Modifier.fillMaxWidth(),
        )
        Text(
            text = sentence,
            style = if (layout.isRoomy) type.bodyLarge else type.bodyMedium,
            color = GalaxyColors.softText,
            textAlign = textAlign,
            modifier = Modifier.fillMaxWidth(),
        )
    }
}

@Composable
private fun ShapesOnOrbit(
    layout: KidLayout,
    picked: PlanetStyle,
    onPick: (PlanetStyle) -> Unit,
) {
    val planet = minOf(layout.width * 0.136f, layout.height * 0.26f)
    val drop = planet * DROP
    Row(
        modifier =
            Modifier
                .fillMaxWidth()
                .selectableGroup()
                .drawBehind { drawOrbit(height = (planet * SLOT / 2).toPx(), drop = drop.toPx()) },
    ) {
        ShapeChoice.entries.forEach { shape ->
            val isOuter = shape.ordinal == 0 || shape.ordinal == ShapeChoice.entries.lastIndex
            PickableShape(
                layout = layout,
                shape = shape,
                planet = planet,
                isPicked = shape.style == picked,
                onPick = { onPick(shape.style) },
                modifier = Modifier.weight(1f).padding(top = if (isOuter) drop else 0.dp),
            )
        }
    }
}

/** The path of the planets: a wide curve through the middle of all four. */
private fun DrawScope.drawOrbit(
    height: Float,
    drop: Float,
) {
    // Four planets stand in the middle of four quarters. The outer two are [drop] lower.
    val top = height - drop / 8f
    val orbit =
        Path().apply {
            moveTo(0f, top + 2 * drop)
            quadraticTo(size.width / 2f, top - 2 * drop, size.width, top + 2 * drop)
        }
    drawPath(orbit, GalaxyColors.line.copy(alpha = 0.5f), style = Stroke(width = 2.dp.toPx()))
}

@Composable
private fun ShapesInPairs(
    layout: KidLayout,
    picked: PlanetStyle,
    onPick: (PlanetStyle) -> Unit,
) {
    val planet = minOf((layout.width - layout.edge * 2) * 0.25f, layout.height * 0.16f)
    Column(
        modifier =
            Modifier
                .fillMaxWidth()
                .padding(horizontal = layout.edge, vertical = layout.gap / 2)
                .selectableGroup(),
        verticalArrangement = Arrangement.spacedBy(layout.gap),
    ) {
        ShapeChoice.entries.chunked(2).forEach { pair ->
            Row {
                pair.forEach { shape ->
                    PickableShape(
                        layout = layout,
                        shape = shape,
                        planet = planet,
                        isPicked = shape.style == picked,
                        onPick = { onPick(shape.style) },
                        modifier = Modifier.weight(1f),
                    )
                }
            }
        }
    }
}

@Composable
private fun PickableShape(
    layout: KidLayout,
    shape: ShapeChoice,
    planet: Dp,
    isPicked: Boolean,
    onPick: () -> Unit,
    modifier: Modifier,
) {
    val type = MaterialTheme.typography
    val growth by animateFloatAsState(
        targetValue = if (isPicked) 1.08f else 1f,
        animationSpec = spring(dampingRatio = Spring.DampingRatioMediumBouncy),
        label = "picked shape",
    )
    Column(
        modifier =
            modifier.selectable(
                selected = isPicked,
                // The planet itself answers a touch: it grows and shines.
                interactionSource = remember { MutableInteractionSource() },
                indication = null,
                role = Role.RadioButton,
                onClick = onPick,
            ),
        horizontalAlignment = Alignment.CenterHorizontally,
    ) {
        Box(
            contentAlignment = Alignment.Center,
            modifier =
                Modifier
                    .width(planet)
                    .height(planet * SLOT)
                    .drawBehind { if (isPicked) drawPickedLight(reach = size.width * 0.95f) },
        ) {
            Image(
                painter = painterResource(shape.picture),
                contentDescription = null,
                modifier =
                    Modifier
                        .requiredSize(planet * shape.frame)
                        .graphicsLayer {
                            scaleX = growth
                            scaleY = growth
                        },
            )
        }
        Text(
            text = stringResource(shape.label),
            style = if (layout.isRoomy) type.headlineMedium else type.titleLarge,
            color = if (isPicked) GalaxyColors.gold else GalaxyColors.text,
            textAlign = TextAlign.Center,
        )
        Text(
            text = stringResource(if (isPicked) R.string.picked else R.string.tap_to_pick),
            style = if (layout.isRoomy) type.labelLarge else type.labelMedium,
            color = if (isPicked) GalaxyColors.gold else GalaxyColors.softText,
            textAlign = TextAlign.Center,
        )
    }
}

private fun DrawScope.drawPickedLight(reach: Float) =
    drawCircle(
        brush =
            Brush.radialGradient(
                0.40f to GalaxyColors.gold.copy(alpha = 0.34f),
                0.72f to GalaxyColors.gold.copy(alpha = 0.12f),
                1f to GalaxyColors.gold.copy(alpha = 0f),
                radius = reach,
            ),
        radius = reach,
    )

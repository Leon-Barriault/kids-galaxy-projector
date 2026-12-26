package com.kidsgalaxy.ui

import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.BoxWithConstraints
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.RowScope
import androidx.compose.foundation.layout.fillMaxHeight
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.heightIn
import androidx.compose.foundation.layout.imePadding
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.layout.width
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.text.KeyboardOptions
import androidx.compose.foundation.verticalScroll
import androidx.compose.material3.AlertDialog
import androidx.compose.material3.Icon
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.OutlinedTextField
import androidx.compose.material3.OutlinedTextFieldDefaults
import androidx.compose.material3.Text
import androidx.compose.material3.TextButton
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.platform.LocalFocusManager
import androidx.compose.ui.platform.testTag
import androidx.compose.ui.res.painterResource
import androidx.compose.ui.res.stringResource
import androidx.compose.ui.semantics.contentDescription
import androidx.compose.ui.semantics.semantics
import androidx.compose.ui.text.TextStyle
import androidx.compose.ui.text.input.KeyboardCapitalization
import androidx.compose.ui.text.style.TextAlign
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import com.kidsgalaxy.R
import com.kidsgalaxy.domain.model.PlanetStyle
import com.kidsgalaxy.look.GalaxyColors
import com.kidsgalaxy.look.GoldButton
import com.kidsgalaxy.look.QuietButton
import com.kidsgalaxy.presentation.DrawingUiState
import com.kidsgalaxy.presentation.DrawingViewModel

/** A ringed planet is painted a little smaller, so its whole ring can be seen. */
private const val RING_ROOM = 1.5f

/** The planet keeps the rest, even when large letters make the tools higher. */
private const val MOST_FOR_TOOLS = 0.62f

@Composable
internal fun PaintStep(
    layout: KidLayout,
    state: DrawingUiState,
    planetName: String,
    onNameChange: (String) -> Unit,
    viewModel: DrawingViewModel,
    onBack: () -> Unit,
    onNext: () -> Unit,
) {
    var asksBeforeClearing by remember { mutableStateOf(false) }
    val clear = { asksBeforeClearing = true }
    val name = @Composable { NameField(layout, planetName, onNameChange) }
    val steps =
        @Composable {
            StepButtons(
                layout = layout,
                back = stringResource(R.string.back_style),
                onBack = onBack,
                backTag = KidTestTags.DRAW_BACK,
            ) {
                GoldButton(
                    onClick = onNext,
                    enabled = state.canLaunch,
                    minHeight = layout.button,
                    textStyle = titleLetters(layout),
                    modifier = Modifier.weight(1f).testTag(KidTestTags.DRAW_NEXT),
                ) {
                    Text(text = stringResource(R.string.next_friends), textAlign = TextAlign.Center)
                }
            }
        }

    if (layout.isSideBySide) {
        Row(modifier = Modifier.fillMaxSize().padding(end = layout.edge, bottom = layout.gap)) {
            PlanetToPaint(state, viewModel, Modifier.weight(1f).fillMaxHeight())
            Column(
                modifier = Modifier.width(layout.sidePanel).fillMaxHeight().imePadding(),
                verticalArrangement = Arrangement.spacedBy(layout.gap, Alignment.CenterVertically),
            ) {
                Column(
                    modifier = Modifier.weight(1f, fill = false).verticalScroll(rememberScrollState()),
                    verticalArrangement = Arrangement.spacedBy(layout.gap),
                ) {
                    name()
                    ShapeColors(layout, state, viewModel)
                    PaintColors(layout, state.currentColorArgb, viewModel::changeColor)
                    BrushSizes(layout, state, viewModel::changeBrush)
                    UndoAndClear(layout, state.canUndo, viewModel::undo, clear)
                }
                steps()
            }
        }
    } else {
        BoxWithConstraints(modifier = Modifier.fillMaxSize()) {
            val mostForTools = maxHeight * MOST_FOR_TOOLS
            Column(
                modifier = Modifier.fillMaxSize().padding(horizontal = layout.edge).padding(bottom = layout.gap),
                verticalArrangement = Arrangement.spacedBy(layout.gap),
            ) {
                name()
                PlanetToPaint(state, viewModel, Modifier.weight(1f).fillMaxWidth())
                Column(
                    modifier = Modifier.heightIn(max = mostForTools).verticalScroll(rememberScrollState()),
                    verticalArrangement = Arrangement.spacedBy(layout.gap),
                ) {
                    ShapeColors(layout, state, viewModel)
                    PaintColors(layout, state.currentColorArgb, viewModel::changeColor)
                    Row(horizontalArrangement = Arrangement.spacedBy(layout.gap)) {
                        BrushSizes(layout, state, viewModel::changeBrush, Modifier.weight(1f))
                        UndoAndClear(
                            layout = layout,
                            canUndo = state.canUndo,
                            onUndo = viewModel::undo,
                            onClear = clear,
                            modifier = if (layout.isNarrow) Modifier else Modifier.weight(1f),
                        )
                    }
                }
                steps()
            }
        }
    }

    if (asksBeforeClearing) {
        ClearDialog(
            onClear = {
                viewModel.clear()
                asksBeforeClearing = false
            },
            onKeep = { asksBeforeClearing = false },
        )
    }
}

@Composable
private fun PlanetToPaint(
    state: DrawingUiState,
    viewModel: DrawingViewModel,
    modifier: Modifier,
) {
    val description = stringResource(R.string.drawing_canvas_description)
    val focus = LocalFocusManager.current
    BoxWithConstraints(modifier = modifier, contentAlignment = Alignment.Center) {
        val height = if (state.planetStyle == PlanetStyle.RINGED) minOf(maxHeight, maxWidth / RING_ROOM) else maxHeight
        DrawingCanvas(
            state = state,
            onStartStroke = {
                // Whoever paints is done with the name: the keyboard makes room.
                focus.clearFocus()
                viewModel.startStroke(it)
            },
            onContinueStroke = viewModel::continueStroke,
            onEndStroke = viewModel::endStroke,
            onCanvasSizeChanged = viewModel::onCanvasSizeChanged,
            modifier =
                Modifier
                    .fillMaxWidth()
                    .height(height)
                    .testTag(KidTestTags.DRAWING_CANVAS)
                    .semantics { contentDescription = description },
        )
    }
}

@Composable
private fun ShapeColors(
    layout: KidLayout,
    state: DrawingUiState,
    viewModel: DrawingViewModel,
) {
    when (state.planetStyle) {
        PlanetStyle.CLASSIC -> Unit

        PlanetStyle.RINGED ->
            FeatureColors(
                layout = layout,
                title = stringResource(R.string.ring_color_title),
                colors = RingColors,
                selectedColorArgb = state.ringColorArgb,
                onColorChange = viewModel::changeRingColor,
            )

        PlanetStyle.CRATERED ->
            FeatureColors(
                layout = layout,
                title = stringResource(R.string.crater_color_title),
                colors = CraterColors,
                selectedColorArgb = state.craterColorArgb,
                onColorChange = viewModel::changeCraterColor,
            )

        PlanetStyle.SPIKY ->
            FeatureColors(
                layout = layout,
                title = stringResource(R.string.mountain_color_title),
                colors = MountainColors,
                selectedColorArgb = state.mountainColorArgb,
                onColorChange = viewModel::changeMountainColor,
            )
    }
}

@Composable
private fun NameField(
    layout: KidLayout,
    name: String,
    onNameChange: (String) -> Unit,
) {
    OutlinedTextField(
        value = name,
        onValueChange = onNameChange,
        label = { Text(stringResource(R.string.name_your_planet)) },
        placeholder = { Text(stringResource(R.string.name_placeholder)) },
        singleLine = true,
        textStyle = if (layout.isRoomy) MaterialTheme.typography.titleLarge else MaterialTheme.typography.titleMedium,
        shape = MaterialTheme.shapes.medium,
        keyboardOptions = KeyboardOptions(capitalization = KeyboardCapitalization.Words),
        colors =
            OutlinedTextFieldDefaults.colors(
                focusedTextColor = GalaxyColors.text,
                unfocusedTextColor = GalaxyColors.text,
                focusedContainerColor = GalaxyColors.night.copy(alpha = 0.6f),
                unfocusedContainerColor = GalaxyColors.night.copy(alpha = 0.6f),
                focusedPlaceholderColor = GalaxyColors.softText,
                unfocusedPlaceholderColor = GalaxyColors.softText,
            ),
        modifier = Modifier.fillMaxWidth().testTag(KidTestTags.NAME_FIELD),
    )
}

/** The round letters of a title, small enough for two lines on a phone. */
@Composable
private fun titleLetters(layout: KidLayout): TextStyle {
    val large = MaterialTheme.typography.titleLarge
    return if (layout.isRoomy) large else large.copy(fontSize = 18.sp, lineHeight = 21.sp)
}

/** The way back is small and quiet. The way on is large and golden. */
@Composable
internal fun StepButtons(
    layout: KidLayout,
    back: String,
    onBack: () -> Unit,
    backTag: String,
    next: @Composable RowScope.() -> Unit,
) {
    Row(
        horizontalArrangement = Arrangement.spacedBy(layout.gap),
        verticalAlignment = Alignment.CenterVertically,
        modifier = Modifier.fillMaxWidth(),
    ) {
        QuietButton(
            onClick = onBack,
            minHeight = layout.button,
            modifier = Modifier.width(layout.button * 1.2f).testTag(backTag),
        ) {
            Icon(
                painter = painterResource(R.drawable.ic_arrow_back),
                contentDescription = back,
                modifier = Modifier.size(28.dp),
            )
        }
        next()
    }
}

@Composable
private fun ClearDialog(
    onClear: () -> Unit,
    onKeep: () -> Unit,
) {
    AlertDialog(
        onDismissRequest = onKeep,
        title = { Text(stringResource(R.string.clear_drawing_title)) },
        text = { Text(stringResource(R.string.clear_drawing_body)) },
        confirmButton = {
            TextButton(onClick = onClear) { Text(stringResource(R.string.clear_drawing_confirm)) }
        },
        dismissButton = {
            TextButton(onClick = onKeep) { Text(stringResource(R.string.clear_drawing_keep)) }
        },
    )
}

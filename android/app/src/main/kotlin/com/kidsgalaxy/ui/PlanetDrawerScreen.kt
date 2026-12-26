package com.kidsgalaxy.ui

import androidx.compose.animation.core.LinearEasing
import androidx.compose.animation.core.RepeatMode
import androidx.compose.animation.core.animateFloat
import androidx.compose.animation.core.infiniteRepeatable
import androidx.compose.animation.core.rememberInfiniteTransition
import androidx.compose.animation.core.tween
import androidx.compose.foundation.Canvas
import androidx.compose.foundation.background
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.BoxWithConstraints
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxHeight
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.heightIn
import androidx.compose.foundation.layout.imePadding
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.layout.statusBarsPadding
import androidx.compose.foundation.layout.width
import androidx.compose.foundation.layout.widthIn
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.foundation.verticalScroll
import androidx.compose.material3.AlertDialog
import androidx.compose.material3.Button
import androidx.compose.material3.ExperimentalMaterial3Api
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.OutlinedButton
import androidx.compose.material3.OutlinedTextField
import androidx.compose.material3.OutlinedTextFieldDefaults
import androidx.compose.material3.Scaffold
import androidx.compose.material3.Text
import androidx.compose.material3.TextButton
import androidx.compose.material3.TopAppBar
import androidx.compose.material3.TopAppBarDefaults
import androidx.compose.runtime.Composable
import androidx.compose.runtime.CompositionLocalProvider
import androidx.compose.runtime.collectAsState
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableLongStateOf
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.saveable.rememberSaveable
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.geometry.Offset
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.hapticfeedback.HapticFeedbackType
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.platform.LocalHapticFeedback
import androidx.compose.ui.platform.testTag
import androidx.compose.ui.res.stringResource
import androidx.compose.ui.semantics.contentDescription
import androidx.compose.ui.semantics.semantics
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.style.TextAlign
import androidx.compose.ui.text.style.TextOverflow
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import androidx.lifecycle.viewmodel.compose.viewModel
import com.kidsgalaxy.R
import com.kidsgalaxy.connection.GalaxyTarget
import com.kidsgalaxy.connection.UiLanguage
import com.kidsgalaxy.di.ServiceLocator
import com.kidsgalaxy.domain.gate.AdultGateState
import com.kidsgalaxy.domain.gate.AdultSum
import com.kidsgalaxy.domain.model.PlanetCompanion
import com.kidsgalaxy.domain.model.PlanetStyle
import com.kidsgalaxy.presentation.DrawingUiState
import com.kidsgalaxy.presentation.DrawingViewModel
import com.kidsgalaxy.presentation.SendFailure

private val SIDE_PANEL_WIDTH = TABLET_SIDE_PANEL_WIDTH
private val MIN_CANVAS_HEIGHT = TABLET_MIN_CANVAS_HEIGHT

private enum class CreationStep {
    STYLE,
    DRAW,
    FRIENDS,
}

@OptIn(ExperimentalMaterial3Api::class)
@Composable
fun PlanetDrawerScreen(
    galaxy: GalaxyTarget,
    language: UiLanguage,
    onConfigureGalaxy: () -> Unit,
    onToggleLanguage: () -> Unit,
    viewModel: DrawingViewModel =
        viewModel(
            key = "drawing:${galaxy.baseUrl}",
            factory = ServiceLocator.viewModelFactory(LocalContext.current, galaxy.baseUrl),
        ),
) {
    val state by viewModel.uiState.collectAsState()
    var planetName by rememberSaveable { mutableStateOf("") }
    var step by rememberSaveable { mutableStateOf(CreationStep.STYLE) }
    val defaultName = stringResource(R.string.default_planet_name)
    val languageHold = stringResource(R.string.adult_hold_language)
    val galaxyHold = stringResource(R.string.adult_hold_galaxy, galaxy.name)
    var adultGate by remember { mutableStateOf<AdultGateState?>(null) }
    var gateNow by remember { mutableLongStateOf(0L) }
    var confirmClear by remember { mutableStateOf(false) }
    val haptic = LocalHapticFeedback.current
    val finishLaunch = {
        viewModel.startNewPlanet()
        planetName = ""
        step = CreationStep.STYLE
    }
    val openAdultGate = {
        gateNow = System.currentTimeMillis()
        adultGate = AdultGateState.started(AdultSum.random())
    }

    BoxWithConstraints(modifier = Modifier.fillMaxSize()) {
        val compact = maxWidth < COMPACT_WIDTH
        CompositionLocalProvider(LocalCompactWidth provides compact) {
            SpaceBackdrop()
            Scaffold(
                containerColor = Color.Transparent,
                contentColor = MaterialTheme.colorScheme.onBackground,
                topBar = {
                    KidTopBar(
                        compact = compact,
                        language = language,
                        galaxyName = galaxy.name,
                        languageHold = languageHold,
                        galaxyHold = galaxyHold,
                        onAdultGate = openAdultGate,
                    )
                },
            ) { padding ->
                Column(
                    modifier =
                        Modifier
                            .padding(padding)
                            .fillMaxSize()
                            .imePadding(),
                ) {
                    StepHeader(step)
                    when (step) {
                        CreationStep.STYLE ->
                            StyleStep(
                                selected = state.planetStyle,
                                onSelect = viewModel::choosePlanetStyle,
                                onNext = { step = CreationStep.DRAW },
                            )

                        CreationStep.DRAW ->
                            DrawingStep(
                                state = state,
                                planetName = planetName,
                                onNameChange = { planetName = it },
                                viewModel = viewModel,
                                onBack = { step = CreationStep.STYLE },
                                onNext = { step = CreationStep.FRIENDS },
                                confirmClear = confirmClear,
                                onConfirmClearChange = { confirmClear = it },
                            )

                        CreationStep.FRIENDS ->
                            FriendsStep(
                                state = state,
                                onToggle = viewModel::toggleCompanion,
                                onBack = { step = CreationStep.DRAW },
                                onLaunch = {
                                    haptic.performHapticFeedback(HapticFeedbackType.LongPress)
                                    viewModel.sendPlanet(planetName.ifBlank { defaultName })
                                },
                            )
                    }
                }
            }
        }

        state.error?.let { failure ->
            AlertDialog(
                onDismissRequest = viewModel::clearError,
                title = { Text(stringResource(R.string.oops)) },
                text = { Text(sendFailureText(failure)) },
                confirmButton = {
                    TextButton(onClick = viewModel::clearError) {
                        Text(stringResource(R.string.ok))
                    }
                },
            )
        }

        if (state.showSuccess) {
            AlertDialog(
                onDismissRequest = finishLaunch,
                title = { Text(stringResource(R.string.launched_title)) },
                text = { Text(stringResource(R.string.launched_body)) },
                confirmButton = {
                    Button(onClick = finishLaunch) {
                        Text(stringResource(R.string.awesome))
                    }
                },
            )
        }

        if (state.isSending) {
            LaunchRocketOverlay()
        }

        adultGate?.let { gate ->
            AdultGateDialog(
                state = gate,
                nowEpochMillis = gateNow,
                onStateChange = { adultGate = it },
                onNowChange = { gateNow = it },
                onToggleLanguage = {
                    adultGate = null
                    onToggleLanguage()
                },
                onConfigureGalaxy = {
                    adultGate = null
                    onConfigureGalaxy()
                },
                onDismiss = { adultGate = null },
            )
        }
    }
}

@OptIn(ExperimentalMaterial3Api::class)
@Composable
private fun KidTopBar(
    compact: Boolean,
    language: UiLanguage,
    galaxyName: String,
    languageHold: String,
    galaxyHold: String,
    onAdultGate: () -> Unit,
) {
    val languageLabel =
        stringResource(
            if (language == UiLanguage.ENGLISH) {
                R.string.language_toggle_english_selected
            } else {
                R.string.language_toggle_french_selected
            },
        )
    val holdPadding = if (compact) 6.dp else 12.dp
    if (compact) {
        Row(
            modifier =
                Modifier
                    .fillMaxWidth()
                    .background(Color(0xCC12183A))
                    .statusBarsPadding()
                    .height(56.dp)
                    .padding(horizontal = 8.dp)
                    .testTag(KidTestTags.TOP_BAR),
            verticalAlignment = Alignment.CenterVertically,
        ) {
            Text(
                stringResource(R.string.screen_title),
                modifier = Modifier.weight(1f),
                maxLines = 1,
                overflow = TextOverflow.Ellipsis,
                style = MaterialTheme.typography.titleMedium,
                fontWeight = FontWeight.Bold,
                color = MaterialTheme.colorScheme.onBackground,
            )
            AdultHoldTarget(
                holdLabel = languageHold,
                onGranted = onAdultGate,
                modifier = Modifier.testTag(KidTestTags.LANGUAGE_HOLD),
            ) {
                Text(
                    languageLabel,
                    fontWeight = FontWeight.Bold,
                    maxLines = 1,
                    color = MaterialTheme.colorScheme.onBackground,
                    modifier = Modifier.padding(horizontal = holdPadding),
                )
            }
            AdultHoldTarget(
                holdLabel = galaxyHold,
                onGranted = onAdultGate,
                modifier =
                    Modifier
                        .widthIn(max = 96.dp)
                        .testTag(KidTestTags.GALAXY_HOLD),
            ) {
                Text(
                    text = "🌌 $galaxyName",
                    maxLines = 1,
                    overflow = TextOverflow.Ellipsis,
                    color = MaterialTheme.colorScheme.onBackground,
                    modifier = Modifier.padding(horizontal = holdPadding),
                )
            }
        }
    } else {
        TopAppBar(
            title = {
                Text(
                    stringResource(R.string.screen_title),
                    maxLines = 1,
                    overflow = TextOverflow.Ellipsis,
                    color = MaterialTheme.colorScheme.onBackground,
                )
            },
            actions = {
                AdultHoldTarget(
                    holdLabel = languageHold,
                    onGranted = onAdultGate,
                    modifier = Modifier.testTag(KidTestTags.LANGUAGE_HOLD),
                ) {
                    Text(
                        languageLabel,
                        fontWeight = FontWeight.Bold,
                        color = MaterialTheme.colorScheme.onBackground,
                        modifier = Modifier.padding(horizontal = holdPadding),
                    )
                }
                AdultHoldTarget(
                    holdLabel = galaxyHold,
                    onGranted = onAdultGate,
                    modifier =
                        Modifier
                            .widthIn(max = 240.dp)
                            .testTag(KidTestTags.GALAXY_HOLD),
                ) {
                    Text(
                        text = "🌌 $galaxyName",
                        maxLines = 1,
                        overflow = TextOverflow.Ellipsis,
                        color = MaterialTheme.colorScheme.onBackground,
                        modifier = Modifier.padding(horizontal = holdPadding),
                    )
                }
            },
            colors =
                TopAppBarDefaults.topAppBarColors(
                    containerColor = Color(0xCC12183A),
                    titleContentColor = MaterialTheme.colorScheme.onBackground,
                    actionIconContentColor = MaterialTheme.colorScheme.onBackground,
                ),
        )
    }
}

@Composable
private fun sendFailureText(failure: SendFailure): String =
    when (failure) {
        SendFailure.NothingDrawn -> stringResource(R.string.error_draw_first)
        SendFailure.RateLimited -> stringResource(R.string.error_rate_limited)
        SendFailure.InvalidPlanet -> stringResource(R.string.error_invalid_planet)
        SendFailure.Server -> stringResource(R.string.error_server_hiccup)
        is SendFailure.Rejected -> stringResource(R.string.error_send_code, failure.statusCode)
        SendFailure.Unreachable -> stringResource(R.string.error_wifi)
    }

@Composable
private fun StepHeader(step: CreationStep) {
    val compact = LocalCompactWidth.current
    val labels =
        listOf(
            stringResource(R.string.step_style),
            stringResource(R.string.step_draw),
            stringResource(R.string.step_friends),
        )
    Row(
        modifier =
            Modifier
                .fillMaxWidth()
                .padding(horizontal = if (compact) 8.dp else 16.dp, vertical = 8.dp)
                .testTag(KidTestTags.STEP_HEADER),
        horizontalArrangement = Arrangement.spacedBy(if (compact) 6.dp else 8.dp),
    ) {
        labels.forEachIndexed { index, label ->
            val active = index == step.ordinal
            Text(
                text = if (active) "● $label" else label,
                modifier =
                    Modifier
                        .weight(1f)
                        .clip(RoundedCornerShape(999.dp))
                        .background(
                            if (active) {
                                Color(0x334FC3F7)
                            } else {
                                Color(0x2212183A)
                            },
                        ).padding(vertical = if (compact) 8.dp else 10.dp, horizontal = 4.dp),
                color =
                    if (active) {
                        MaterialTheme.colorScheme.primary
                    } else {
                        MaterialTheme.colorScheme.onSurfaceVariant
                    },
                fontWeight = if (active) FontWeight.Bold else FontWeight.Normal,
                fontSize = if (compact) 12.sp else 14.sp,
                maxLines = 1,
                overflow = TextOverflow.Ellipsis,
                textAlign = TextAlign.Center,
            )
        }
    }
}

@Composable
private fun StyleStep(
    selected: PlanetStyle,
    onSelect: (PlanetStyle) -> Unit,
    onNext: () -> Unit,
) {
    val compact = LocalCompactWidth.current
    Column(
        modifier =
            Modifier
                .fillMaxSize()
                .verticalScroll(rememberScrollState())
                .padding(if (compact) 12.dp else 24.dp),
        horizontalAlignment = Alignment.CenterHorizontally,
        verticalArrangement = Arrangement.spacedBy(if (compact) 12.dp else 18.dp),
    ) {
        Text(
            stringResource(R.string.style_intro_title),
            style =
                if (compact) {
                    MaterialTheme.typography.headlineSmall
                } else {
                    MaterialTheme.typography.headlineMedium
                },
            fontWeight = FontWeight.Bold,
            textAlign = TextAlign.Center,
            color = MaterialTheme.colorScheme.onBackground,
        )
        Text(
            stringResource(R.string.style_intro_body),
            style = MaterialTheme.typography.titleMedium,
            textAlign = TextAlign.Center,
            color = MaterialTheme.colorScheme.onSurfaceVariant,
        )
        StyleRow(
            first = PlanetStyle.CLASSIC,
            firstEmoji = "🌍",
            firstLabel = stringResource(R.string.style_classic),
            second = PlanetStyle.RINGED,
            secondEmoji = "🪐",
            secondLabel = stringResource(R.string.style_ringed),
            selected = selected,
            onSelect = onSelect,
        )
        StyleRow(
            first = PlanetStyle.CRATERED,
            firstEmoji = "🌑",
            firstLabel = stringResource(R.string.style_cratered),
            second = PlanetStyle.SPIKY,
            secondEmoji = "✦",
            secondLabel = stringResource(R.string.style_spiky),
            selected = selected,
            onSelect = onSelect,
        )
        val spikyHelp = stringResource(R.string.style_spiky_help)
        if (spikyHelp.isNotBlank()) {
            Text(
                spikyHelp,
                style = MaterialTheme.typography.bodyLarge,
                textAlign = TextAlign.Center,
                color = MaterialTheme.colorScheme.onSurfaceVariant,
            )
        }
        Button(
            onClick = onNext,
            modifier =
                Modifier
                    .fillMaxWidth()
                    .heightIn(min = 64.dp)
                    .testTag(KidTestTags.STYLE_NEXT),
        ) {
            Text(
                stringResource(R.string.next_paint),
                fontSize = if (compact) 18.sp else 20.sp,
                textAlign = TextAlign.Center,
            )
        }
    }
}

@Composable
private fun StyleRow(
    first: PlanetStyle,
    firstEmoji: String,
    firstLabel: String,
    second: PlanetStyle,
    secondEmoji: String,
    secondLabel: String,
    selected: PlanetStyle,
    onSelect: (PlanetStyle) -> Unit,
) {
    val compact = LocalCompactWidth.current
    Row(
        modifier = Modifier.fillMaxWidth(),
        horizontalArrangement = Arrangement.spacedBy(if (compact) 8.dp else 16.dp),
    ) {
        StyleButton(
            style = first,
            emoji = firstEmoji,
            label = firstLabel,
            selected = selected == first,
            onSelect = onSelect,
            modifier = Modifier.weight(1f),
        )
        StyleButton(
            style = second,
            emoji = secondEmoji,
            label = secondLabel,
            selected = selected == second,
            onSelect = onSelect,
            modifier = Modifier.weight(1f),
        )
    }
}

@Composable
private fun StyleButton(
    style: PlanetStyle,
    emoji: String,
    label: String,
    selected: Boolean,
    onSelect: (PlanetStyle) -> Unit,
    modifier: Modifier,
) {
    val compact = LocalCompactWidth.current
    val content: @Composable () -> Unit = {
        Column(
            horizontalAlignment = Alignment.CenterHorizontally,
            verticalArrangement = Arrangement.spacedBy(if (compact) 4.dp else 6.dp),
        ) {
            Text(emoji, fontSize = if (compact) 32.sp else 44.sp)
            Text(
                label,
                fontSize = if (compact) 15.sp else 19.sp,
                fontWeight = FontWeight.Bold,
                textAlign = TextAlign.Center,
                maxLines = 2,
                overflow = TextOverflow.Ellipsis,
            )
            Text(
                stringResource(
                    if (selected) R.string.picked else R.string.tap_to_pick,
                ),
                textAlign = TextAlign.Center,
                maxLines = 2,
            )
        }
    }
    val buttonModifier = modifier.heightIn(min = if (compact) 120.dp else 132.dp)
    if (selected) {
        Button(
            onClick = { onSelect(style) },
            modifier = buttonModifier,
        ) {
            content()
        }
    } else {
        OutlinedButton(
            onClick = { onSelect(style) },
            modifier = buttonModifier,
        ) {
            content()
        }
    }
}

@Composable
private fun DrawingStep(
    state: DrawingUiState,
    planetName: String,
    onNameChange: (String) -> Unit,
    viewModel: DrawingViewModel,
    onBack: () -> Unit,
    onNext: () -> Unit,
    confirmClear: Boolean,
    onConfirmClearChange: (Boolean) -> Unit,
) {
    val compact = LocalCompactWidth.current
    Column(modifier = Modifier.fillMaxSize()) {
        if (!compact) {
            Text(
                stringResource(
                    R.string.paint_your_planet,
                    stringResource(styleLabelResource(state.planetStyle)),
                ),
                modifier =
                    Modifier
                        .fillMaxWidth()
                        .padding(horizontal = 16.dp)
                        .testTag(KidTestTags.DRAW_TITLE),
                style = MaterialTheme.typography.titleLarge,
                fontWeight = FontWeight.Bold,
                textAlign = TextAlign.Center,
                maxLines = 1,
                overflow = TextOverflow.Ellipsis,
                color = MaterialTheme.colorScheme.onBackground,
            )
        }
        when (state.planetStyle) {
            PlanetStyle.RINGED ->
                FeatureColorPicker(
                    title = stringResource(R.string.ring_color_title),
                    hint = stringResource(R.string.ring_color_hint),
                    colors = RING_FEATURE_COLORS,
                    selectedColorArgb = state.ringColorArgb,
                    onColorChange = viewModel::changeRingColor,
                )

            PlanetStyle.CRATERED ->
                FeatureColorPicker(
                    title = stringResource(R.string.crater_color_title),
                    hint = stringResource(R.string.crater_color_hint),
                    colors = CRATER_FEATURE_COLORS,
                    selectedColorArgb = state.craterColorArgb,
                    onColorChange = viewModel::changeCraterColor,
                )

            PlanetStyle.SPIKY ->
                FeatureColorPicker(
                    title = stringResource(R.string.mountain_color_title),
                    hint = stringResource(R.string.mountain_color_hint),
                    colors = MOUNTAIN_FEATURE_COLORS,
                    selectedColorArgb = state.mountainColorArgb,
                    onColorChange = viewModel::changeMountainColor,
                )

            PlanetStyle.CLASSIC -> Unit
        }
        BoxWithConstraints(
            modifier =
                Modifier
                    .weight(1f)
                    .fillMaxWidth(),
        ) {
            val sideBySide = maxWidth > maxHeight && maxWidth >= 600.dp
            val compactDraw = compact || maxWidth < COMPACT_WIDTH
            val nameField: @Composable (Modifier) -> Unit = { fieldModifier ->
                OutlinedTextField(
                    value = planetName,
                    onValueChange = onNameChange,
                    label = { Text(stringResource(R.string.name_your_planet)) },
                    placeholder = { Text(stringResource(R.string.name_placeholder)) },
                    singleLine = true,
                    colors =
                        OutlinedTextFieldDefaults.colors(
                            focusedTextColor = MaterialTheme.colorScheme.onBackground,
                            unfocusedTextColor = MaterialTheme.colorScheme.onBackground,
                            focusedLabelColor = MaterialTheme.colorScheme.onSurfaceVariant,
                            unfocusedLabelColor = MaterialTheme.colorScheme.onSurfaceVariant,
                            focusedPlaceholderColor = MaterialTheme.colorScheme.onSurfaceVariant,
                            unfocusedPlaceholderColor = MaterialTheme.colorScheme.onSurfaceVariant,
                            cursorColor = MaterialTheme.colorScheme.primary,
                            focusedBorderColor = MaterialTheme.colorScheme.primary,
                            unfocusedBorderColor = MaterialTheme.colorScheme.outline,
                        ),
                    modifier =
                        fieldModifier
                            .heightIn(min = 48.dp)
                            .testTag(KidTestTags.NAME_FIELD),
                )
            }
            val canvasDescription = stringResource(R.string.drawing_canvas_description)
            val canvas: @Composable (Modifier) -> Unit = { canvasModifier ->
                DrawingCanvas(
                    strokes = state.drawing.strokes,
                    currentColorArgb = state.currentColorArgb,
                    currentStrokeWidth = state.currentStrokeWidth,
                    onStartStroke = viewModel::startStroke,
                    onContinueStroke = viewModel::continueStroke,
                    onEndStroke = viewModel::endStroke,
                    onCanvasSizeChanged = viewModel::onCanvasSizeChanged,
                    planetStyle = state.planetStyle,
                    ringColorArgb = state.ringColorArgb,
                    craterColorArgb = state.craterColorArgb,
                    mountainColorArgb = state.mountainColorArgb,
                    modifier =
                        canvasModifier
                            .testTag(KidTestTags.DRAWING_CANVAS)
                            .semantics {
                                contentDescription = canvasDescription
                            },
                )
            }
            val controls: @Composable (Modifier) -> Unit = { controlsModifier ->
                DrawingControls(
                    selectedColorArgb = state.currentColorArgb,
                    onColorChange = viewModel::changeColor,
                    strokeWidth = state.currentStrokeWidth,
                    onStrokeWidthChange = viewModel::changeStrokeWidth,
                    isSending = state.isSending,
                    canLaunch = state.canLaunch,
                    canUndo = state.canUndo,
                    onUndo = viewModel::undo,
                    onClear = { onConfirmClearChange(true) },
                    onLaunch = onNext,
                    compact = compactDraw,
                    modifier = controlsModifier,
                )
            }

            if (sideBySide) {
                val panelWidth =
                    if (maxHeight < 500.dp) {
                        COMPACT_SIDE_PANEL_WIDTH
                    } else {
                        SIDE_PANEL_WIDTH
                    }
                Row(modifier = Modifier.fillMaxSize()) {
                    canvas(
                        Modifier
                            .weight(1f)
                            .fillMaxHeight()
                            .padding(if (compactDraw) 8.dp else 16.dp),
                    )
                    Column(
                        modifier =
                            Modifier
                                .width(panelWidth)
                                .fillMaxHeight()
                                .verticalScroll(rememberScrollState()),
                    ) {
                        nameField(
                            Modifier
                                .fillMaxWidth()
                                .padding(horizontal = 16.dp, vertical = 8.dp),
                        )
                        controls(Modifier)
                    }
                }
            } else {
                Column(modifier = Modifier.fillMaxSize()) {
                    nameField(
                        Modifier
                            .fillMaxWidth()
                            .padding(
                                horizontal = if (compactDraw) 12.dp else 16.dp,
                                vertical = if (compactDraw) 4.dp else 8.dp,
                            ),
                    )
                    canvas(
                        Modifier
                            .weight(1f)
                            .fillMaxWidth()
                            .heightIn(
                                min =
                                    if (compactDraw) {
                                        COMPACT_MIN_CANVAS_HEIGHT
                                    } else {
                                        MIN_CANVAS_HEIGHT
                                    },
                            ).padding(horizontal = if (compactDraw) 12.dp else 16.dp),
                    )
                    if (compactDraw) {
                        Column(
                            modifier =
                                Modifier
                                    .fillMaxWidth()
                                    .heightIn(max = COMPACT_CONTROLS_MAX_HEIGHT)
                                    .verticalScroll(rememberScrollState()),
                        ) {
                            controls(Modifier)
                        }
                    } else {
                        controls(Modifier)
                    }
                }
            }
        }
        Row(
            modifier =
                Modifier
                    .fillMaxWidth()
                    .padding(if (compact) 8.dp else 12.dp),
            horizontalArrangement = Arrangement.spacedBy(if (compact) 8.dp else 12.dp),
        ) {
            OutlinedButton(
                onClick = onBack,
                modifier =
                    Modifier
                        .weight(1f)
                        .heightIn(min = 48.dp)
                        .testTag(KidTestTags.DRAW_BACK),
            ) {
                Text(
                    stringResource(R.string.back_style),
                    maxLines = 2,
                    textAlign = TextAlign.Center,
                )
            }
            Button(
                onClick = onNext,
                enabled = state.canLaunch,
                modifier =
                    Modifier
                        .weight(2f)
                        .heightIn(min = 48.dp)
                        .testTag(KidTestTags.DRAW_NEXT),
            ) {
                Text(
                    stringResource(R.string.next_friends),
                    maxLines = 2,
                    textAlign = TextAlign.Center,
                )
            }
        }
    }

    if (confirmClear) {
        AlertDialog(
            onDismissRequest = { onConfirmClearChange(false) },
            title = { Text(stringResource(R.string.clear_drawing_title)) },
            text = { Text(stringResource(R.string.clear_drawing_body)) },
            confirmButton = {
                TextButton(
                    onClick = {
                        viewModel.clear()
                        onConfirmClearChange(false)
                    },
                ) {
                    Text(stringResource(R.string.clear_drawing_confirm))
                }
            },
            dismissButton = {
                TextButton(onClick = { onConfirmClearChange(false) }) {
                    Text(stringResource(R.string.clear_drawing_keep))
                }
            },
        )
    }
}

@Composable
private fun FriendsStep(
    state: DrawingUiState,
    onToggle: (PlanetCompanion) -> Unit,
    onBack: () -> Unit,
    onLaunch: () -> Unit,
) {
    val compact = LocalCompactWidth.current
    Column(
        modifier =
            Modifier
                .fillMaxSize()
                .verticalScroll(rememberScrollState())
                .padding(if (compact) 12.dp else 24.dp),
        horizontalAlignment = Alignment.CenterHorizontally,
        verticalArrangement = Arrangement.spacedBy(if (compact) 12.dp else 18.dp),
    ) {
        Text(
            stringResource(R.string.friends_title),
            style =
                if (compact) {
                    MaterialTheme.typography.headlineSmall
                } else {
                    MaterialTheme.typography.headlineMedium
                },
            fontWeight = FontWeight.Bold,
            textAlign = TextAlign.Center,
            color = MaterialTheme.colorScheme.onBackground,
        )
        Text(
            stringResource(R.string.friends_body),
            style = MaterialTheme.typography.titleMedium,
            textAlign = TextAlign.Center,
            color = MaterialTheme.colorScheme.onSurfaceVariant,
        )
        CompanionRow(
            first = PlanetCompanion.MOON,
            firstLabel = stringResource(R.string.friend_moon),
            second = PlanetCompanion.STARS,
            secondLabel = stringResource(R.string.friend_stars),
            selected = state.companions,
            onToggle = onToggle,
        )
        CompanionRow(
            first = PlanetCompanion.SATELLITE,
            firstLabel = stringResource(R.string.friend_satellite),
            second = PlanetCompanion.ASTRONAUT,
            secondLabel = stringResource(R.string.friend_astronaut),
            selected = state.companions,
            onToggle = onToggle,
        )
        Spacer(Modifier.height(8.dp))
        Row(
            modifier = Modifier.fillMaxWidth(),
            horizontalArrangement = Arrangement.spacedBy(if (compact) 8.dp else 12.dp),
        ) {
            OutlinedButton(
                onClick = onBack,
                enabled = !state.isSending,
                modifier =
                    Modifier
                        .weight(1f)
                        .heightIn(min = 48.dp),
            ) {
                Text(
                    stringResource(R.string.back_paint),
                    maxLines = 2,
                    textAlign = TextAlign.Center,
                )
            }
            Button(
                onClick = onLaunch,
                enabled = state.canLaunch,
                modifier =
                    Modifier
                        .weight(2f)
                        .heightIn(min = 64.dp),
            ) {
                Text(
                    stringResource(
                        if (state.isSending) R.string.launching else R.string.launch,
                    ),
                    fontSize = if (compact) 18.sp else 20.sp,
                    fontWeight = FontWeight.Bold,
                    maxLines = 2,
                    textAlign = TextAlign.Center,
                )
            }
        }
    }
}

@Composable
private fun CompanionRow(
    first: PlanetCompanion,
    firstLabel: String,
    second: PlanetCompanion,
    secondLabel: String,
    selected: Set<PlanetCompanion>,
    onToggle: (PlanetCompanion) -> Unit,
) {
    val compact = LocalCompactWidth.current
    Row(
        modifier = Modifier.fillMaxWidth(),
        horizontalArrangement = Arrangement.spacedBy(if (compact) 8.dp else 16.dp),
    ) {
        CompanionButton(
            companion = first,
            label = firstLabel,
            selected = first in selected,
            onToggle = onToggle,
            modifier = Modifier.weight(1f),
        )
        CompanionButton(
            companion = second,
            label = secondLabel,
            selected = second in selected,
            onToggle = onToggle,
            modifier = Modifier.weight(1f),
        )
    }
}

@Composable
private fun CompanionButton(
    companion: PlanetCompanion,
    label: String,
    selected: Boolean,
    onToggle: (PlanetCompanion) -> Unit,
    modifier: Modifier,
) {
    val compact = LocalCompactWidth.current
    val content: @Composable () -> Unit = {
        Column(
            horizontalAlignment = Alignment.CenterHorizontally,
            verticalArrangement = Arrangement.spacedBy(if (compact) 4.dp else 6.dp),
        ) {
            CompanionVisual(companion)
            Text(
                label,
                fontSize = if (compact) 15.sp else 19.sp,
                fontWeight = FontWeight.Bold,
                textAlign = TextAlign.Center,
                maxLines = 2,
            )
            Text(
                stringResource(
                    if (selected) R.string.added else R.string.tap_to_add,
                ),
                textAlign = TextAlign.Center,
                maxLines = 2,
            )
        }
    }
    val buttonModifier = modifier.heightIn(min = if (compact) 124.dp else 138.dp)
    if (selected) {
        Button(
            onClick = { onToggle(companion) },
            modifier = buttonModifier,
        ) {
            content()
        }
    } else {
        OutlinedButton(
            onClick = { onToggle(companion) },
            modifier = buttonModifier,
        ) {
            content()
        }
    }
}

@Composable
private fun CompanionVisual(companion: PlanetCompanion) {
    when (companion) {
        PlanetCompanion.MOON -> FullMoonIcon()
        PlanetCompanion.STARS -> Text("⭐", fontSize = 44.sp)
        PlanetCompanion.SATELLITE -> Text("🛰️", fontSize = 44.sp)
        PlanetCompanion.ASTRONAUT -> Text("🧑‍🚀", fontSize = 44.sp)
    }
}

@Composable
private fun FullMoonIcon() {
    Canvas(modifier = Modifier.size(52.dp)) {
        val radius = size.minDimension * 0.46f
        val centre = center
        val craterOne =
            centre +
                Offset(
                    -radius * 0.34f,
                    -radius * 0.22f,
                )
        val craterTwo =
            centre +
                Offset(
                    radius * 0.33f,
                    radius * 0.18f,
                )
        val craterThree =
            centre +
                Offset(
                    radius * 0.20f,
                    -radius * 0.38f,
                )
        drawCircle(
            color = Color(0xFFB7BDC7),
            radius = radius,
            center = centre,
        )
        drawCircle(
            color = Color(0xFF858C98),
            radius = radius * 0.23f,
            center = craterOne,
        )
        drawCircle(
            color = Color(0xFF949BA6),
            radius = radius * 0.16f,
            center = craterTwo,
        )
        drawCircle(
            color = Color(0xFF7C838E),
            radius = radius * 0.11f,
            center = craterThree,
        )
    }
}

@Composable
private fun LaunchRocketOverlay() {
    val motion = rememberInfiniteTransition(label = "launch-rocket")
    val travel =
        motion.animateFloat(
            initialValue = 0.85f,
            targetValue = 0.12f,
            animationSpec =
                infiniteRepeatable(
                    animation = tween(durationMillis = 900, easing = LinearEasing),
                    repeatMode = RepeatMode.Restart,
                ),
            label = "launch-rocket-travel",
        )
    val description = stringResource(R.string.launch_rocket_description)
    Box(
        modifier =
            Modifier
                .fillMaxSize()
                .background(Color(0xCC050818)),
        contentAlignment = Alignment.Center,
    ) {
        Text(
            text = "🚀",
            fontSize = 72.sp,
            modifier =
                Modifier
                    .align(Alignment.Center)
                    .padding(bottom = (travel.value * 180).dp),
        )
        Text(
            text = stringResource(R.string.launching),
            color = Color.White,
            fontSize = 22.sp,
            fontWeight = FontWeight.Bold,
            modifier =
                Modifier
                    .align(Alignment.BottomCenter)
                    .padding(bottom = 48.dp)
                    .semantics { contentDescription = description },
        )
    }
}

private fun styleLabelResource(style: PlanetStyle): Int =
    when (style) {
        PlanetStyle.CLASSIC -> R.string.style_classic
        PlanetStyle.RINGED -> R.string.style_ringed
        PlanetStyle.CRATERED -> R.string.style_cratered
        PlanetStyle.SPIKY -> R.string.style_spiky
    }

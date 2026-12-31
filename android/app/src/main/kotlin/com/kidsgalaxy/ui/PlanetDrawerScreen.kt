package com.kidsgalaxy.ui

import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.BoxWithConstraints
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.WindowInsets
import androidx.compose.foundation.layout.displayCutout
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.systemBars
import androidx.compose.foundation.layout.union
import androidx.compose.foundation.layout.windowInsetsPadding
import androidx.compose.material3.AlertDialog
import androidx.compose.material3.Text
import androidx.compose.material3.TextButton
import androidx.compose.runtime.Composable
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.collectAsState
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableLongStateOf
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.saveable.rememberSaveable
import androidx.compose.runtime.setValue
import androidx.compose.ui.Modifier
import androidx.compose.ui.hapticfeedback.HapticFeedbackType
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.platform.LocalHapticFeedback
import androidx.compose.ui.res.stringResource
import androidx.lifecycle.viewmodel.compose.viewModel
import com.kidsgalaxy.R
import com.kidsgalaxy.connection.GalaxyTarget
import com.kidsgalaxy.connection.UiLanguage
import com.kidsgalaxy.di.ServiceLocator
import com.kidsgalaxy.domain.gate.AdultGateState
import com.kidsgalaxy.domain.gate.AdultSum
import com.kidsgalaxy.look.GalaxySky
import com.kidsgalaxy.presentation.DrawingViewModel
import com.kidsgalaxy.presentation.SendFailure

@Composable
fun PlanetDrawerScreen(
    galaxy: GalaxyTarget,
    language: UiLanguage,
    onConfigureGalaxy: () -> Unit,
    onToggleLanguage: () -> Unit,
    onNotLinked: () -> Unit,
    onNoAnswer: () -> Unit,
    viewModel: DrawingViewModel =
        viewModel(
            key = "drawing:${galaxy.baseUrl}",
            factory = ServiceLocator.viewModelFactory(LocalContext.current, galaxy.baseUrl),
        ),
) {
    val state by viewModel.uiState.collectAsState()
    var planetName by rememberSaveable { mutableStateOf("") }
    var step by rememberSaveable { mutableStateOf(CreationStep.SHAPE) }
    var adultGate by remember { mutableStateOf<AdultGateState?>(null) }
    var gateNow by remember { mutableLongStateOf(0L) }
    val haptic = LocalHapticFeedback.current
    val sentName = planetName.ifBlank { stringResource(R.string.default_planet_name) }

    Box(modifier = Modifier.fillMaxSize()) {
        GalaxySky()
        BoxWithConstraints(
            modifier =
                Modifier
                    .fillMaxSize()
                    .windowInsetsPadding(WindowInsets.systemBars.union(WindowInsets.displayCutout)),
        ) {
            val layout = KidLayout(maxWidth, maxHeight)
            if (state.isSending || state.showSuccess) {
                LaunchScene(
                    layout = layout,
                    state = state,
                    planetName = sentName,
                    onMakeAnother = {
                        viewModel.startNewPlanet()
                        planetName = ""
                        step = CreationStep.SHAPE
                    },
                )
            } else {
                Column(modifier = Modifier.fillMaxSize()) {
                    KidHeader(
                        layout = layout,
                        step = step,
                        language = language,
                        galaxyName = galaxy.name,
                        onAdultGate = {
                            gateNow = System.currentTimeMillis()
                            adultGate = AdultGateState.started(AdultSum.random())
                        },
                    )
                    when (step) {
                        CreationStep.SHAPE ->
                            ShapeStep(
                                layout = layout,
                                picked = state.planetStyle,
                                onPick = viewModel::choosePlanetStyle,
                                onNext = { step = CreationStep.PAINT },
                            )

                        CreationStep.PAINT ->
                            PaintStep(
                                layout = layout,
                                state = state,
                                planetName = planetName,
                                onNameChange = { planetName = it },
                                viewModel = viewModel,
                                onBack = { step = CreationStep.SHAPE },
                                onNext = { step = CreationStep.FRIENDS },
                            )

                        CreationStep.FRIENDS ->
                            FriendsStep(
                                layout = layout,
                                state = state,
                                onToggle = viewModel::toggleCompanion,
                                onBack = { step = CreationStep.PAINT },
                                onLaunch = {
                                    haptic.performHapticFeedback(HapticFeedbackType.LongPress)
                                    viewModel.sendPlanet(sentName)
                                },
                            )
                    }
                }
            }
        }
    }

    state.error?.let { failure ->
        LaunchedEffect(failure) {
            if (failure == SendFailure.NotLinked) onNotLinked()
            if (failure == SendFailure.Unreachable) onNoAnswer()
        }
        wordsFor(failure)?.let { words -> FailureDialog(words, onDismiss = viewModel::clearError) }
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

/** What the child reads, or null when the way to link the tablet again takes the whole screen. */
@Composable
private fun wordsFor(failure: SendFailure): String? =
    when (failure) {
        SendFailure.NothingDrawn -> stringResource(R.string.error_draw_first)
        SendFailure.RateLimited -> stringResource(R.string.error_rate_limited)
        SendFailure.InvalidPlanet -> stringResource(R.string.error_invalid_planet)
        SendFailure.Server -> stringResource(R.string.error_server_hiccup)
        SendFailure.NotLinked -> null
        is SendFailure.Rejected -> stringResource(R.string.error_send_code, failure.statusCode)
        SendFailure.Unreachable -> stringResource(R.string.error_wifi)
    }

@Composable
private fun FailureDialog(
    words: String,
    onDismiss: () -> Unit,
) {
    AlertDialog(
        onDismissRequest = onDismiss,
        title = { Text(stringResource(R.string.oops)) },
        text = { Text(words) },
        confirmButton = {
            TextButton(onClick = onDismiss) { Text(stringResource(R.string.ok)) }
        },
    )
}

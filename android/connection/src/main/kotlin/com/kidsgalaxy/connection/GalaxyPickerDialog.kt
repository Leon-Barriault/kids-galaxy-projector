package com.kidsgalaxy.connection

import android.content.res.Resources
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.heightIn
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.verticalScroll
import androidx.compose.material3.AlertDialog
import androidx.compose.material3.Button
import androidx.compose.material3.OutlinedButton
import androidx.compose.material3.OutlinedTextField
import androidx.compose.material3.Text
import androidx.compose.material3.TextButton
import androidx.compose.runtime.Composable
import androidx.compose.runtime.DisposableEffect
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.rememberCoroutineScope
import androidx.compose.runtime.setValue
import androidx.compose.ui.Modifier
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.platform.LocalResources
import androidx.compose.ui.res.stringResource
import androidx.compose.ui.unit.dp
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.launch
import kotlinx.coroutines.withContext
import okhttp3.OkHttpClient

private enum class GalaxyHealth {
    CHECKING,
    REACHABLE,
    UNREACHABLE,
}

/**
 * Shared galaxy picker for the kid and manager tablets.
 *
 * [title] and [confirmAddressLabel] stay with each app so volunteer and child
 * copy can differ. Discovery, health probes, and manual-address checks are
 * identical and use the caller's OkHttp client so mTLS matches real traffic.
 *
 * A room accepts only its own tablets. [onLinkAgain] leads to the code of another
 * room, and is null when this tablet needs no card.
 */
@Composable
fun GalaxyPickerDialog(
    current: GalaxyTarget,
    fallbackScheme: String,
    httpClient: OkHttpClient,
    title: String,
    confirmAddressLabel: String,
    onSelect: (GalaxyTarget) -> Unit,
    onDismiss: () -> Unit,
    onLinkAgain: (() -> Unit)? = null,
) {
    val context = LocalContext.current
    val resources = LocalResources.current
    val scope = rememberCoroutineScope()
    val discovery =
        remember(context, fallbackScheme) {
            AndroidGalaxyDiscovery(context, fallbackScheme)
        }
    val verifier =
        remember(httpClient) {
            GalaxyTargetVerifier(httpClient)
        }
    var targets by remember { mutableStateOf(emptyList<GalaxyTarget>()) }
    var healthByUrl by remember { mutableStateOf<Map<String, GalaxyHealth>>(emptyMap()) }
    var discoveryError by remember { mutableStateOf<String?>(null) }
    var selectingUrl by remember { mutableStateOf<String?>(null) }
    var manualAddress by remember { mutableStateOf("") }
    var manualError by remember { mutableStateOf<String?>(null) }
    var checkingManual by remember { mutableStateOf(false) }
    val manualGalaxyName = stringResource(R.string.manual_galaxy)

    fun checkDiscovered(target: GalaxyTarget) {
        if (healthByUrl[target.baseUrl] != null) return
        healthByUrl = healthByUrl + (target.baseUrl to GalaxyHealth.CHECKING)
        scope.launch {
            val result = withContext(Dispatchers.IO) { verifier.verify(target) }
            val health =
                if (result.reachable) {
                    GalaxyHealth.REACHABLE
                } else {
                    GalaxyHealth.UNREACHABLE
                }
            healthByUrl = healthByUrl + (target.baseUrl to health)
        }
    }

    fun selectWhenVerified(target: GalaxyTarget) {
        if (selectingUrl != null) return
        selectingUrl = target.baseUrl
        healthByUrl = healthByUrl + (target.baseUrl to GalaxyHealth.CHECKING)
        scope.launch {
            val result = withContext(Dispatchers.IO) { verifier.verify(target) }
            val health =
                if (result.reachable) {
                    GalaxyHealth.REACHABLE
                } else {
                    GalaxyHealth.UNREACHABLE
                }
            healthByUrl = healthByUrl + (target.baseUrl to health)
            selectingUrl = null
            if (result.reachable) {
                onSelect(target)
            } else {
                discoveryError = resources.probeMessage(result, target.baseUrl)
            }
        }
    }

    DisposableEffect(discovery) {
        discovery.start(
            object : AndroidGalaxyDiscovery.Listener {
                override fun onTargetsChanged(targetsFound: List<GalaxyTarget>) {
                    targets = targetsFound
                    val liveUrls = targetsFound.mapTo(mutableSetOf()) { it.baseUrl }
                    healthByUrl = healthByUrl.filterKeys { it in liveUrls }
                    targetsFound.forEach(::checkDiscovered)
                    discoveryError = null
                }

                override fun onError(failure: DiscoveryFailure) {
                    discoveryError = resources.discoveryMessage(failure)
                }
            },
        )
        onDispose { discovery.stop() }
    }

    AlertDialog(
        onDismissRequest = onDismiss,
        title = { Text(title) },
        text = {
            Column(
                modifier =
                    Modifier
                        .fillMaxWidth()
                        .heightIn(max = 420.dp)
                        .verticalScroll(rememberScrollState()),
                verticalArrangement = Arrangement.spacedBy(8.dp),
            ) {
                Text(stringResource(R.string.current_galaxy, current.name))
                if (targets.isEmpty()) {
                    Text(discoveryError ?: stringResource(R.string.searching_local_network))
                } else {
                    Text(stringResource(R.string.nearby_galaxies))
                    targets.forEach { target ->
                        val health = healthByUrl[target.baseUrl] ?: GalaxyHealth.CHECKING
                        val healthText =
                            when (health) {
                                GalaxyHealth.CHECKING -> stringResource(R.string.galaxy_checking)
                                GalaxyHealth.REACHABLE -> stringResource(R.string.galaxy_reachable)
                                GalaxyHealth.UNREACHABLE ->
                                    stringResource(R.string.galaxy_unreachable_retry)
                            }
                        OutlinedButton(
                            onClick = { selectWhenVerified(target) },
                            enabled = selectingUrl == null && health != GalaxyHealth.CHECKING,
                            modifier = Modifier.fillMaxWidth(),
                        ) {
                            Text(
                                "${target.name}  •  $healthText\n${target.baseUrl}",
                                modifier = Modifier.fillMaxWidth(),
                            )
                        }
                    }
                    discoveryError?.let { Text(it) }
                }

                if (onLinkAgain != null) {
                    Text(stringResource(R.string.other_room))
                    OutlinedButton(onClick = onLinkAgain, modifier = Modifier.fillMaxWidth()) {
                        Text(stringResource(R.string.other_room_scan))
                    }
                }

                Text(stringResource(R.string.or_enter_address))
                OutlinedTextField(
                    value = manualAddress,
                    onValueChange = {
                        manualAddress = it
                        manualError = null
                    },
                    placeholder = { Text(stringResource(R.string.galaxy_address_placeholder)) },
                    singleLine = true,
                    isError = manualError != null,
                    supportingText = manualError?.let { message -> { Text(message) } },
                    modifier = Modifier.fillMaxWidth(),
                )
                Button(
                    onClick = {
                        val target =
                            try {
                                GalaxyTarget.fromManual(
                                    rawAddress = manualAddress,
                                    defaultScheme = fallbackScheme,
                                    name = manualGalaxyName,
                                )
                            } catch (_error: IllegalArgumentException) {
                                manualError = resources.getString(R.string.invalid_galaxy_address)
                                return@Button
                            }

                        checkingManual = true
                        manualError = null
                        scope.launch {
                            val result = withContext(Dispatchers.IO) { verifier.verify(target) }
                            checkingManual = false
                            if (result.reachable) {
                                onSelect(target)
                            } else {
                                manualError = resources.probeMessage(result, target.baseUrl)
                            }
                        }
                    },
                    enabled = manualAddress.isNotBlank() && !checkingManual,
                    modifier = Modifier.fillMaxWidth(),
                ) {
                    Text(
                        if (checkingManual) {
                            stringResource(R.string.verifying)
                        } else {
                            confirmAddressLabel
                        },
                    )
                }
            }
        },
        confirmButton = {
            TextButton(onClick = onDismiss) { Text(stringResource(R.string.cancel)) }
        },
    )
}

private fun Resources.probeMessage(
    result: GalaxyVerification,
    baseUrl: String,
): String =
    when (result.problem) {
        ProbeProblem.HTTP_STATUS ->
            getString(R.string.galaxy_answered_http, result.statusCode ?: 0)
        ProbeProblem.NOT_A_GALAXY -> getString(R.string.galaxy_not_projector)
        ProbeProblem.INVALID_ADDRESS -> getString(R.string.invalid_galaxy_address)
        ProbeProblem.UNREACHABLE, null ->
            getString(unreachableMessage(baseUrl))
    }

private fun Resources.discoveryMessage(failure: DiscoveryFailure): String =
    when (failure.problem) {
        DiscoveryProblem.SEARCH ->
            failure.errorCode?.let { getString(R.string.discovery_search_failed, it) }
                ?: getString(R.string.discovery_search_unavailable)
        DiscoveryProblem.STOP ->
            getString(R.string.discovery_stop_failed, failure.errorCode ?: 0)
    }

package com.kidsgalaxy.manager

import android.content.Context
import android.os.Bundle
import androidx.activity.ComponentActivity
import androidx.activity.compose.setContent
import androidx.activity.enableEdgeToEdge
import androidx.compose.foundation.layout.safeDrawingPadding
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Surface
import androidx.compose.material3.darkColorScheme
import androidx.compose.runtime.collectAsState
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.res.stringResource
import androidx.lifecycle.viewmodel.compose.viewModel
import com.kidsgalaxy.connection.GalaxyAutoReconnect
import com.kidsgalaxy.connection.GalaxyPickerDialog
import com.kidsgalaxy.connection.GalaxyTarget
import com.kidsgalaxy.connection.MutualTls
import com.kidsgalaxy.connection.SharedPreferencesGalaxyTargetStore
import com.kidsgalaxy.connection.SharedPreferencesUiLanguageStore
import com.kidsgalaxy.connection.TabletEnrollmentFlow
import com.kidsgalaxy.connection.withUiLanguage
import com.kidsgalaxy.manager.data.ApiFactory
import com.kidsgalaxy.manager.ui.ManagerTabbedScreen
import java.net.URI

/** Space-dark, matching the drawing app and the projector page. */
private val ManagerColors =
    darkColorScheme(
        primary = Color(0xFF4FC3F7),
        onPrimary = Color(0xFF00243A),
        secondary = Color(0xFFFFB74D),
        background = Color(0xFF0A0E2A),
        onBackground = Color(0xFFECEFF1),
        surface = Color(0xFF141A3A),
        onSurface = Color(0xFFECEFF1),
        error = Color(0xFFEF9A9A),
        onError = Color(0xFF3A0000),
    )

class MainActivity : ComponentActivity() {
    override fun attachBaseContext(newBase: Context) {
        val language = SharedPreferencesUiLanguageStore(newBase).load()
        super.attachBaseContext(newBase.withUiLanguage(language))
    }

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        enableEdgeToEdge()
        setContent {
            val store = remember { SharedPreferencesGalaxyTargetStore(this) }
            val languageStore = remember { SharedPreferencesUiLanguageStore(this) }
            val language = remember { languageStore.load() }
            val defaultGalaxyName = stringResource(R.string.default_galaxy_name)
            val defaultTarget =
                remember(defaultGalaxyName) {
                    GalaxyTarget.create(defaultGalaxyName, BuildConfig.SERVER_BASE_URL)
                }
            var selectedGalaxy by remember { mutableStateOf(store.load(defaultTarget)) }
            var showGalaxyPicker by remember { mutableStateOf(false) }
            val fallbackScheme =
                remember { URI(BuildConfig.SERVER_BASE_URL).scheme ?: "http" }
            val reconnectClient = remember { ApiFactory.httpClient(this) }
            GalaxyAutoReconnect(
                current = selectedGalaxy,
                fallbackScheme = fallbackScheme,
                httpClient = reconnectClient,
                onUpdated = { target ->
                    store.save(target)
                    selectedGalaxy = target
                },
            )

            val managerViewModel: ManagerViewModel =
                viewModel(
                    key = "manager:${selectedGalaxy.baseUrl}",
                    factory =
                        ManagerViewModel.factory(
                            context = this,
                            baseUrl = selectedGalaxy.baseUrl,
                        ),
                )
            val state by managerViewModel.uiState.collectAsState()
            val imageClient =
                remember(selectedGalaxy.baseUrl) {
                    ApiFactory.httpClient(this, readTimeoutSeconds = 20)
                }

            val needsEnrollment =
                BuildConfig.USE_MTLS &&
                    !MutualTls.hasIdentity(this, "manager.p12")
            var enrolled by remember { mutableStateOf(!needsEnrollment) }
            var removed by remember { mutableStateOf(false) }
            androidx.compose.runtime.LaunchedEffect(enrolled, selectedGalaxy.baseUrl) {
                if (enrolled && BuildConfig.USE_MTLS) {
                    removed =
                        kotlinx.coroutines.withContext(kotlinx.coroutines.Dispatchers.IO) {
                            com.kidsgalaxy.connection.SessionClient.isRemoved(
                                reconnectClient,
                                selectedGalaxy.baseUrl,
                            )
                        }
                }
            }
            MaterialTheme(colorScheme = ManagerColors) {
                Surface(
                    color = MaterialTheme.colorScheme.background,
                    modifier = Modifier.safeDrawingPadding(),
                ) {
                    if (!enrolled || removed) {
                        TabletEnrollmentFlow(
                            expectedRole = "manager",
                            removed = removed,
                            onLinked = {
                                enrolled = true
                                removed = false
                                recreate()
                            },
                        )
                    } else {
                        ManagerTabbedScreen(
                            state = state,
                            galaxy = selectedGalaxy,
                            language = language,
                            httpClient = imageClient,
                            viewModel = managerViewModel,
                            onToggleLanguage = {
                                languageStore.save(language.toggled())
                                recreate()
                            },
                            onProjectorLanguageChange = managerViewModel::setProjectorLanguage,
                            onConfigureGalaxy = { showGalaxyPicker = true },
                            onRefresh = {
                                managerViewModel.refresh()
                                managerViewModel.refreshBehavior()
                                managerViewModel.refreshRoomHealth()
                            },
                            onDelete = managerViewModel::deletePlanet,
                            onClearAll = managerViewModel::clearAll,
                            onClearNames = managerViewModel::clearPlanetNames,
                            onClearError = managerViewModel::clearError,
                            onRegionChange = managerViewModel::setRegion,
                            onAsteroidBeltChange = managerViewModel::setAsteroidBeltEnabled,
                            onCometsChange = managerViewModel::setCometsEnabled,
                            onCometFrequencyChange = managerViewModel::setCometFrequency,
                            onFlybyAsteroidsChange = managerViewModel::setFlybyAsteroidsEnabled,
                            onFlybyFrequencyChange = managerViewModel::setFlybyFrequency,
                            onBehaviorModeChange = managerViewModel::setBehaviorMode,
                            onManualThemeChange = managerViewModel::setManualTheme,
                            onThemeEnabledChange = managerViewModel::setThemeEnabled,
                            onAmbientEffectsChange = managerViewModel::setAmbientEffects,
                            onPlanetRenderingChange = managerViewModel::setPlanetRendering,
                            onCalmModeChange = managerViewModel::setCalmMode,
                            onCleanWallChange = managerViewModel::setCleanWall,
                            onPlanetVisitsChange = managerViewModel::setPlanetVisits,
                            onNewestNameSecondsChange = managerViewModel::setNewestNameSeconds,
                            onRefreshRoomHealth = managerViewModel::refreshRoomHealth,
                        )
                    }
                }

                if (showGalaxyPicker) {
                    val pickerClient = remember { ApiFactory.httpClient(this) }
                    GalaxyPickerDialog(
                        current = selectedGalaxy,
                        fallbackScheme = fallbackScheme,
                        httpClient = pickerClient,
                        title = stringResource(R.string.choose_managed_galaxy),
                        confirmAddressLabel = stringResource(R.string.manage_this_address),
                        onSelect = { target ->
                            store.save(target)
                            selectedGalaxy = target
                            showGalaxyPicker = false
                        },
                        onDismiss = { showGalaxyPicker = false },
                    )
                }
            }
        }
    }
}

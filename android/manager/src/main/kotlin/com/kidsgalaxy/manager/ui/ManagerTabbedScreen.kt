package com.kidsgalaxy.manager.ui

import androidx.compose.foundation.background
import androidx.compose.foundation.layout.BoxWithConstraints
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.material3.ScrollableTabRow
import androidx.compose.material3.Tab
import androidx.compose.material3.TabRow
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableIntStateOf
import androidx.compose.runtime.saveable.rememberSaveable
import androidx.compose.runtime.setValue
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.res.stringResource
import androidx.compose.ui.unit.dp
import com.kidsgalaxy.connection.GalaxyTarget
import com.kidsgalaxy.connection.UiLanguage
import com.kidsgalaxy.manager.ManagerUiState
import com.kidsgalaxy.manager.ManagerViewModel
import com.kidsgalaxy.manager.R
import okhttp3.OkHttpClient

private val TabsBackground = Color(0xFF0A0E2A)

@Composable
fun ManagerTabbedScreen(
    state: ManagerUiState,
    galaxy: GalaxyTarget,
    language: UiLanguage,
    httpClient: OkHttpClient,
    viewModel: ManagerViewModel,
    onToggleLanguage: () -> Unit,
    onProjectorLanguageChange: (String) -> Unit,
    onConfigureGalaxy: () -> Unit,
    onRefresh: () -> Unit,
    onDelete: (String) -> Unit,
    onClearAll: () -> Unit,
    onClearNames: () -> Unit,
    onClearError: () -> Unit,
    onRegionChange: (String) -> Unit,
    onAsteroidBeltChange: (Boolean) -> Unit,
    onCometsChange: (Boolean) -> Unit,
    onCometFrequencyChange: (String) -> Unit,
    onFlybyAsteroidsChange: (Boolean) -> Unit,
    onFlybyFrequencyChange: (String) -> Unit,
    onBehaviorModeChange: (String) -> Unit,
    onManualThemeChange: (String) -> Unit,
    onThemeEnabledChange: (String, Boolean) -> Unit,
    onAmbientEffectsChange: (Boolean) -> Unit,
    onPlanetRenderingChange: (String) -> Unit,
    onCalmModeChange: (Boolean) -> Unit,
    onCleanWallChange: (Boolean) -> Unit,
    onPlanetVisitsChange: (Boolean) -> Unit,
    onNewestNameSecondsChange: (Int) -> Unit,
    onRefreshRoomHealth: () -> Unit,
) {
    var selectedTab by rememberSaveable { mutableIntStateOf(0) }

    BoxWithConstraints(
        modifier =
            Modifier
                .fillMaxSize()
                .background(TabsBackground),
    ) {
        val compact = maxWidth < 600.dp
        Column(modifier = Modifier.fillMaxSize()) {
            val tabs: @Composable () -> Unit = {
                Tab(
                    selected = selectedTab == 0,
                    onClick = { selectedTab = 0 },
                    text = { Text(stringResource(R.string.tab_planets), maxLines = 1) },
                )
                Tab(
                    selected = selectedTab == 1,
                    onClick = { selectedTab = 1 },
                    text = { Text(stringResource(R.string.tab_galaxy), maxLines = 1) },
                )
                Tab(
                    selected = selectedTab == 2,
                    onClick = {
                        selectedTab = 2
                        onRefreshRoomHealth()
                    },
                    text = { Text(stringResource(R.string.tab_health), maxLines = 1) },
                )
                Tab(
                    selected = selectedTab == 3,
                    onClick = { selectedTab = 3 },
                    text = { Text(stringResource(R.string.tab_tablets), maxLines = 1) },
                )
            }
            if (compact) {
                ScrollableTabRow(
                    selectedTabIndex = selectedTab,
                    containerColor = TabsBackground,
                    edgePadding = 8.dp,
                ) {
                    tabs()
                }
            } else {
                TabRow(selectedTabIndex = selectedTab, containerColor = TabsBackground) {
                    tabs()
                }
            }

            if (selectedTab == 0) {
                ManagerScreen(
                    state = state,
                    galaxy = galaxy,
                    language = language,
                    httpClient = httpClient,
                    viewModel = viewModel,
                    onToggleLanguage = onToggleLanguage,
                    onProjectorLanguageChange = onProjectorLanguageChange,
                    onConfigureGalaxy = onConfigureGalaxy,
                    onRefresh = onRefresh,
                    onDelete = onDelete,
                    onClearAll = onClearAll,
                    onClearNames = onClearNames,
                    onClearError = onClearError,
                )
            } else if (selectedTab == 1) {
                GalaxyAdminScreen(
                    state = state,
                    galaxy = galaxy,
                    language = language,
                    onToggleLanguage = onToggleLanguage,
                    onConfigureGalaxy = onConfigureGalaxy,
                    onRefresh = onRefresh,
                    onRegionChange = onRegionChange,
                    onAsteroidBeltChange = onAsteroidBeltChange,
                    onCometsChange = onCometsChange,
                    onCometFrequencyChange = onCometFrequencyChange,
                    onFlybyAsteroidsChange = onFlybyAsteroidsChange,
                    onFlybyFrequencyChange = onFlybyFrequencyChange,
                    onBehaviorModeChange = onBehaviorModeChange,
                    onManualThemeChange = onManualThemeChange,
                    onThemeEnabledChange = onThemeEnabledChange,
                    onAmbientEffectsChange = onAmbientEffectsChange,
                    onPlanetRenderingChange = onPlanetRenderingChange,
                    onCalmModeChange = onCalmModeChange,
                    onCleanWallChange = onCleanWallChange,
                    onPlanetVisitsChange = onPlanetVisitsChange,
                    onNewestNameSecondsChange = onNewestNameSecondsChange,
                )
            } else if (selectedTab == 2) {
                RoomHealthScreen(
                    state = state,
                    onRefresh = onRefreshRoomHealth,
                )
            } else {
                TabletsScreen(baseUrl = galaxy.baseUrl)
            }
        }
    }
}

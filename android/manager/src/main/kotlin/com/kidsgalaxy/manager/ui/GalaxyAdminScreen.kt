package com.kidsgalaxy.manager.ui

import androidx.compose.foundation.background
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.BoxWithConstraints
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.ColumnScope
import androidx.compose.foundation.layout.ExperimentalLayoutApi
import androidx.compose.foundation.layout.FlowRow
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material3.Button
import androidx.compose.material3.ButtonDefaults
import androidx.compose.material3.CircularProgressIndicator
import androidx.compose.material3.OutlinedButton
import androidx.compose.material3.Switch
import androidx.compose.material3.Text
import androidx.compose.material3.TextButton
import androidx.compose.runtime.Composable
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.res.stringResource
import androidx.compose.ui.semantics.contentDescription
import androidx.compose.ui.semantics.semantics
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.style.TextOverflow
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import com.kidsgalaxy.connection.GalaxyTarget
import com.kidsgalaxy.connection.UiLanguage
import com.kidsgalaxy.manager.ManagerUiState
import com.kidsgalaxy.manager.R
import com.kidsgalaxy.manager.data.BehaviorSettingsDto

private val AdminBackground = Color(0xFF0A0E2A)
private val AdminCard = Color(0xFF141A3A)
private val AdminAccent = Color(0xFF4FC3F7)
private val AdminText = Color.White
private val AdminMuted = Color(0xFFB0BEC5)

private val ManualThemeChoices =
    listOf(
        "default" to R.string.theme_default,
        "halloween" to R.string.theme_halloween,
        "easter" to R.string.theme_easter,
        "christmas" to R.string.theme_christmas,
        "remembrance-day" to R.string.theme_remembrance_day,
        "canada-day" to R.string.theme_canada_day,
        "fete-nationale" to R.string.theme_fete_nationale,
        "thanksgiving" to R.string.theme_thanksgiving,
        "new-year" to R.string.theme_new_year,
        "family-day" to R.string.theme_family_day,
        "night-sky" to R.string.theme_night_sky,
    )

/** In seconds. 0 is for as long as the planet is the newest. */
private val NewestNameChoices =
    listOf(
        10 to R.string.newest_name_ten_seconds,
        30 to R.string.newest_name_half_minute,
        60 to R.string.newest_name_one_minute,
        300 to R.string.newest_name_five_minutes,
        0 to R.string.newest_name_always,
    )

private val SeasonalThemeChoices =
    ManualThemeChoices.filter { (theme, _) -> theme != "default" && theme != "night-sky" }

@Composable
fun GalaxyAdminScreen(
    state: ManagerUiState,
    galaxy: GalaxyTarget,
    language: UiLanguage,
    onToggleLanguage: () -> Unit,
    onConfigureGalaxy: () -> Unit,
    onRefresh: () -> Unit,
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
) {
    val settings = state.behaviorSettings
    LazyColumn(
        modifier =
            Modifier
                .fillMaxSize()
                .background(AdminBackground)
                .padding(horizontal = 16.dp),
        verticalArrangement = Arrangement.spacedBy(12.dp),
    ) {
        item {
            AdminHeader(
                galaxy = galaxy,
                language = language,
                loading = state.isBehaviorLoading || state.isUpdatingBehavior,
                onToggleLanguage = onToggleLanguage,
                onConfigureGalaxy = onConfigureGalaxy,
                onRefresh = onRefresh,
            )
        }
        item {
            PlanetLookCard(
                settings = settings,
                enabled = !state.isBehaviorLoading && !state.isUpdatingBehavior,
                onPlanetRenderingChange = onPlanetRenderingChange,
            )
        }
        item {
            WallMotionCard(
                settings = settings,
                enabled = !state.isBehaviorLoading && !state.isUpdatingBehavior,
                onCalmModeChange = onCalmModeChange,
                onCleanWallChange = onCleanWallChange,
                onPlanetVisitsChange = onPlanetVisitsChange,
                onNewestNameSecondsChange = onNewestNameSecondsChange,
            )
        }
        item {
            EnvironmentCard(
                settings = settings,
                enabled = !state.isBehaviorLoading && !state.isUpdatingBehavior,
                onAsteroidBeltChange = onAsteroidBeltChange,
                onCometsChange = onCometsChange,
                onCometFrequencyChange = onCometFrequencyChange,
                onFlybyAsteroidsChange = onFlybyAsteroidsChange,
                onFlybyFrequencyChange = onFlybyFrequencyChange,
            )
        }
        item {
            ThemeCard(
                settings = settings,
                enabled = !state.isBehaviorLoading && !state.isUpdatingBehavior,
                onRegionChange = onRegionChange,
                onBehaviorModeChange = onBehaviorModeChange,
                onManualThemeChange = onManualThemeChange,
                onThemeEnabledChange = onThemeEnabledChange,
                onAmbientEffectsChange = onAmbientEffectsChange,
            )
        }
        item { Spacer(modifier = Modifier.height(24.dp)) }
    }
}

@Composable
private fun AdminHeader(
    galaxy: GalaxyTarget,
    language: UiLanguage,
    loading: Boolean,
    onToggleLanguage: () -> Unit,
    onConfigureGalaxy: () -> Unit,
    onRefresh: () -> Unit,
) {
    BoxWithConstraints(
        modifier =
            Modifier
                .fillMaxWidth()
                .padding(top = 12.dp),
    ) {
        val compact = maxWidth < 600.dp
        Column(modifier = Modifier.fillMaxWidth()) {
            Text(
                text = stringResource(R.string.galaxy_controls_title),
                color = AdminText,
                fontSize = if (compact) 20.sp else 22.sp,
                fontWeight = FontWeight.Bold,
            )
            Text(
                text = stringResource(R.string.galaxy_controls_subtitle, galaxy.name),
                color = AdminMuted,
                fontSize = 14.sp,
                maxLines = 2,
                overflow = TextOverflow.Ellipsis,
            )
            Row(
                modifier = Modifier.fillMaxWidth(),
                verticalAlignment = Alignment.CenterVertically,
                horizontalArrangement = Arrangement.End,
            ) {
                if (loading) {
                    CircularProgressIndicator(
                        modifier = Modifier.size(20.dp),
                        color = AdminAccent,
                        strokeWidth = 2.dp,
                    )
                }
                val configureGalaxy = stringResource(R.string.choose_managed_galaxy)
                TextButton(onClick = onToggleLanguage) {
                    Text(
                        stringResource(
                            if (language == UiLanguage.ENGLISH) {
                                R.string.language_toggle_english_selected
                            } else {
                                R.string.language_toggle_french_selected
                            },
                        ),
                        fontWeight = FontWeight.Bold,
                    )
                }
                TextButton(
                    onClick = onConfigureGalaxy,
                    modifier = Modifier.semantics { contentDescription = configureGalaxy },
                ) {
                    Text("🌌")
                }
                TextButton(onClick = onRefresh) {
                    Text(stringResource(R.string.refresh), maxLines = 1)
                }
            }
        }
    }
}

@Composable
private fun WallMotionCard(
    settings: BehaviorSettingsDto,
    enabled: Boolean,
    onCalmModeChange: (Boolean) -> Unit,
    onCleanWallChange: (Boolean) -> Unit,
    onPlanetVisitsChange: (Boolean) -> Unit,
    onNewestNameSecondsChange: (Int) -> Unit,
) {
    SettingsCard(
        title = stringResource(R.string.calm_sky),
        subtitle = stringResource(R.string.calm_sky_hint),
    ) {
        ToggleSetting(
            title = stringResource(R.string.calm_sky),
            subtitle = stringResource(R.string.calm_sky_hint),
            checked = settings.calmMode,
            enabled = enabled,
            onCheckedChange = onCalmModeChange,
        )
        ToggleSetting(
            title = stringResource(R.string.clean_wall),
            subtitle = stringResource(R.string.clean_wall_hint),
            checked = settings.cleanWall,
            enabled = enabled,
            onCheckedChange = onCleanWallChange,
        )
        if (!settings.cleanWall) {
            NewestNameSetting(
                seconds = settings.newestNameSeconds,
                enabled = enabled,
                onSelect = onNewestNameSecondsChange,
            )
        }
        ToggleSetting(
            title = stringResource(R.string.planet_visits),
            subtitle = stringResource(R.string.planet_visits_hint),
            checked = settings.planetVisits,
            enabled = enabled,
            onCheckedChange = onPlanetVisitsChange,
        )
    }
}

@Composable
private fun NewestNameSetting(
    seconds: Int,
    enabled: Boolean,
    onSelect: (Int) -> Unit,
) {
    Column {
        Text(
            stringResource(R.string.newest_name),
            color = AdminText,
            fontWeight = FontWeight.SemiBold,
        )
        Text(
            stringResource(R.string.newest_name_hint),
            color = AdminMuted,
            fontSize = 12.sp,
        )
    }
    ChoiceRow {
        NewestNameChoices.forEach { (value, labelResource) ->
            ChoiceButton(
                selected = seconds == value,
                enabled = enabled,
                label = stringResource(labelResource),
                onClick = { onSelect(value) },
            )
        }
    }
}

@Composable
private fun PlanetLookCard(
    settings: BehaviorSettingsDto,
    enabled: Boolean,
    onPlanetRenderingChange: (String) -> Unit,
) {
    val frontView = settings.planetRendering == "front-view"
    SettingsCard(
        title = stringResource(R.string.planet_look),
        subtitle = stringResource(R.string.planet_look_hint),
    ) {
        ChoiceRow {
            ChoiceButton(
                selected = !frontView,
                enabled = enabled,
                label = stringResource(R.string.planet_look_classic),
                onClick = { onPlanetRenderingChange("classic") },
            )
            ChoiceButton(
                selected = frontView,
                enabled = enabled,
                label = stringResource(R.string.planet_look_front_view),
                onClick = { onPlanetRenderingChange("front-view") },
            )
        }
        Text(
            text =
                stringResource(
                    if (frontView) {
                        R.string.planet_look_front_view_hint
                    } else {
                        R.string.planet_look_classic_hint
                    },
                ),
            color = AdminMuted,
            fontSize = 13.sp,
        )
    }
}

@Composable
private fun EnvironmentCard(
    settings: BehaviorSettingsDto,
    enabled: Boolean,
    onAsteroidBeltChange: (Boolean) -> Unit,
    onCometsChange: (Boolean) -> Unit,
    onCometFrequencyChange: (String) -> Unit,
    onFlybyAsteroidsChange: (Boolean) -> Unit,
    onFlybyFrequencyChange: (String) -> Unit,
) {
    val easterPreview = settings.mode == "manual" && settings.manualTheme == "easter"
    SettingsCard(
        title = stringResource(R.string.space_activity),
        subtitle = stringResource(R.string.space_activity_hint),
    ) {
        ToggleSetting(
            title =
                stringResource(
                    if (easterPreview) R.string.easter_egg_belt else R.string.asteroid_belt,
                ),
            subtitle =
                stringResource(
                    if (easterPreview) {
                        R.string.easter_egg_belt_hint
                    } else {
                        R.string.asteroid_belt_hint
                    },
                ),
            checked = settings.asteroidBeltEnabled,
            enabled = enabled,
            onCheckedChange = onAsteroidBeltChange,
        )
        ToggleSetting(
            title = stringResource(R.string.comets),
            subtitle = stringResource(R.string.comets_hint),
            checked = settings.cometsEnabled,
            enabled = enabled,
            onCheckedChange = onCometsChange,
        )
        if (settings.cometsEnabled) {
            FrequencySelector(
                selected = settings.cometFrequency,
                enabled = enabled,
                onSelect = onCometFrequencyChange,
            )
        }
        ToggleSetting(
            title =
                stringResource(
                    if (easterPreview) R.string.easter_egg_flybys else R.string.flyby_asteroids,
                ),
            subtitle =
                stringResource(
                    if (easterPreview) {
                        R.string.easter_egg_flybys_hint
                    } else {
                        R.string.flyby_asteroids_hint
                    },
                ),
            checked = settings.flybyAsteroidsEnabled,
            enabled = enabled,
            onCheckedChange = onFlybyAsteroidsChange,
        )
        if (settings.flybyAsteroidsEnabled) {
            FrequencySelector(
                selected = settings.flybyFrequency,
                enabled = enabled,
                onSelect = onFlybyFrequencyChange,
            )
        }
    }
}

@Composable
private fun ThemeCard(
    settings: BehaviorSettingsDto,
    enabled: Boolean,
    onRegionChange: (String) -> Unit,
    onBehaviorModeChange: (String) -> Unit,
    onManualThemeChange: (String) -> Unit,
    onThemeEnabledChange: (String, Boolean) -> Unit,
    onAmbientEffectsChange: (Boolean) -> Unit,
) {
    SettingsCard(
        title = stringResource(R.string.themes),
        subtitle = stringResource(R.string.themes_hint),
    ) {
        Text(
            text = stringResource(R.string.canadian_region),
            color = AdminMuted,
            fontSize = 13.sp,
        )
        RegionSelector(settings.region, enabled, onRegionChange)

        ChoiceRow {
            ChoiceButton(
                selected = settings.mode == "auto",
                enabled = enabled,
                label = stringResource(R.string.theme_auto),
                onClick = { onBehaviorModeChange("auto") },
            )
            ChoiceButton(
                selected = settings.mode == "manual",
                enabled = enabled,
                label = stringResource(R.string.theme_manual),
                onClick = { onBehaviorModeChange("manual") },
            )
        }

        if (settings.mode == "manual") {
            Text(
                text = stringResource(R.string.manual_theme),
                color = AdminMuted,
                fontSize = 13.sp,
            )
            ChoiceRow {
                ManualThemeChoices.forEach { (theme, labelResource) ->
                    ThemeChoice(
                        theme = theme,
                        labelResource = labelResource,
                        settings = settings,
                        enabled = enabled,
                        onSelect = onManualThemeChange,
                    )
                }
            }
            if (settings.manualTheme == "easter") {
                Text(
                    text = stringResource(R.string.theme_easter_effects),
                    color = AdminAccent,
                    fontSize = 13.sp,
                    fontWeight = FontWeight.SemiBold,
                )
            }
            if (settings.manualTheme == "remembrance-day") {
                Text(
                    text = stringResource(R.string.theme_remembrance_effects),
                    color = AdminMuted,
                    fontSize = 13.sp,
                    fontWeight = FontWeight.SemiBold,
                )
            }
        }

        Text(
            text = stringResource(R.string.enabled_seasonal_themes),
            color = AdminMuted,
            fontSize = 13.sp,
        )
        SeasonalThemeChoices.forEach { (theme, labelResource) ->
            ThemeToggle(
                theme = theme,
                label = stringResource(labelResource),
                settings = settings,
                enabled = enabled,
                onThemeEnabledChange = onThemeEnabledChange,
            )
        }
        ToggleSetting(
            title = stringResource(R.string.ambient_theme_effects),
            subtitle = stringResource(R.string.ambient_theme_effects_hint),
            checked = settings.ambientEffects,
            enabled = enabled,
            onCheckedChange = onAmbientEffectsChange,
        )
    }
}

@Composable
private fun RegionSelector(
    selected: String,
    enabled: Boolean,
    onSelect: (String) -> Unit,
) {
    ChoiceRow {
        RegionButton("ca-qc", R.string.region_quebec, selected, enabled, onSelect)
        RegionButton("ca-on", R.string.region_ontario, selected, enabled, onSelect)
        RegionButton("ca-other", R.string.region_other_canada, selected, enabled, onSelect)
        RegionButton("ca-ab", R.string.region_alberta, selected, enabled, onSelect)
        RegionButton("ca-bc", R.string.region_british_columbia, selected, enabled, onSelect)
        RegionButton("ca-sk", R.string.region_saskatchewan, selected, enabled, onSelect)
        RegionButton("ca-nb", R.string.region_new_brunswick, selected, enabled, onSelect)
    }
}

@Composable
private fun RegionButton(
    value: String,
    labelResource: Int,
    selected: String,
    enabled: Boolean,
    onSelect: (String) -> Unit,
) {
    ChoiceButton(
        selected = selected == value,
        enabled = enabled,
        label = stringResource(labelResource),
        onClick = { onSelect(value) },
    )
}

@Composable
private fun SettingsCard(
    title: String,
    subtitle: String,
    content: @Composable ColumnScope.() -> Unit,
) {
    Column(
        modifier =
            Modifier
                .fillMaxWidth()
                .clip(RoundedCornerShape(16.dp))
                .background(AdminCard)
                .padding(14.dp),
        verticalArrangement = Arrangement.spacedBy(10.dp),
    ) {
        Text(
            text = title,
            color = AdminText,
            fontWeight = FontWeight.Bold,
            fontSize = 18.sp,
        )
        Text(
            text = subtitle,
            color = AdminMuted,
            fontSize = 13.sp,
        )
        content()
    }
}

@Composable
private fun ToggleSetting(
    title: String,
    subtitle: String,
    checked: Boolean,
    enabled: Boolean,
    onCheckedChange: (Boolean) -> Unit,
) {
    Row(
        modifier = Modifier.fillMaxWidth(),
        verticalAlignment = Alignment.CenterVertically,
    ) {
        Column(modifier = Modifier.weight(1f)) {
            Text(title, color = AdminText, fontWeight = FontWeight.SemiBold)
            Text(subtitle, color = AdminMuted, fontSize = 12.sp)
        }
        Switch(
            checked = checked,
            onCheckedChange = onCheckedChange,
            enabled = enabled,
        )
    }
}

@Composable
private fun FrequencySelector(
    selected: String,
    enabled: Boolean,
    onSelect: (String) -> Unit,
) {
    ChoiceRow {
        FrequencyButton("rare", R.string.frequency_rare, selected, enabled, onSelect)
        FrequencyButton("normal", R.string.frequency_normal, selected, enabled, onSelect)
        FrequencyButton("frequent", R.string.frequency_frequent, selected, enabled, onSelect)
    }
}

@OptIn(ExperimentalLayoutApi::class)
@Composable
private fun ChoiceRow(content: @Composable () -> Unit) {
    FlowRow(
        modifier = Modifier.fillMaxWidth(),
        horizontalArrangement = Arrangement.spacedBy(6.dp),
        verticalArrangement = Arrangement.spacedBy(6.dp),
    ) {
        content()
    }
}

@Composable
private fun FrequencyButton(
    value: String,
    labelResource: Int,
    selected: String,
    enabled: Boolean,
    onSelect: (String) -> Unit,
) {
    ChoiceButton(
        selected = selected == value,
        enabled = enabled,
        label = stringResource(labelResource),
        onClick = { onSelect(value) },
    )
}

@Composable
private fun ThemeChoice(
    theme: String,
    labelResource: Int,
    settings: BehaviorSettingsDto,
    enabled: Boolean,
    onSelect: (String) -> Unit,
) {
    ChoiceButton(
        selected = settings.manualTheme == theme,
        enabled = enabled && (theme == "default" || theme in settings.enabledThemes),
        label = stringResource(labelResource),
        onClick = { onSelect(theme) },
    )
}

@Composable
private fun ThemeToggle(
    theme: String,
    label: String,
    settings: BehaviorSettingsDto,
    enabled: Boolean,
    onThemeEnabledChange: (String, Boolean) -> Unit,
) {
    Row(
        modifier = Modifier.fillMaxWidth(),
        verticalAlignment = Alignment.CenterVertically,
    ) {
        Text(label, color = AdminText, modifier = Modifier.weight(1f))
        Switch(
            checked = theme in settings.enabledThemes,
            onCheckedChange = { onThemeEnabledChange(theme, it) },
            enabled = enabled,
        )
    }
}

@Composable
private fun ChoiceButton(
    selected: Boolean,
    enabled: Boolean,
    label: String,
    onClick: () -> Unit,
) {
    if (selected) {
        Button(
            onClick = onClick,
            enabled = enabled,
            colors = ButtonDefaults.buttonColors(containerColor = AdminAccent),
        ) {
            Text(label)
        }
    } else {
        OutlinedButton(onClick = onClick, enabled = enabled) {
            Text(label, color = AdminText)
        }
    }
}

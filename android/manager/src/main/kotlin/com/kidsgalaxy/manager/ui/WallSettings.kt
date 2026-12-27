package com.kidsgalaxy.manager.ui

import androidx.annotation.DrawableRes
import androidx.compose.foundation.Image
import androidx.compose.foundation.background
import androidx.compose.foundation.border
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.IntrinsicSize
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.fillMaxHeight
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.selection.selectable
import androidx.compose.foundation.selection.selectableGroup
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.res.painterResource
import androidx.compose.ui.res.stringResource
import androidx.compose.ui.semantics.Role
import androidx.compose.ui.text.style.TextAlign
import androidx.compose.ui.unit.dp
import com.kidsgalaxy.look.GalaxyColors
import com.kidsgalaxy.manager.ManagerViewModel
import com.kidsgalaxy.manager.R
import com.kidsgalaxy.manager.data.BehaviorSettingsDto

/** In seconds. 0 is for as long as the planet is the newest. */
private val NewestNameTimes =
    listOf(
        10 to R.string.newest_name_ten_seconds,
        30 to R.string.newest_name_half_minute,
        60 to R.string.newest_name_one_minute,
        300 to R.string.newest_name_five_minutes,
        0 to R.string.newest_name_always,
    )

private val Frequencies =
    listOf(
        "rare" to R.string.frequency_rare,
        "normal" to R.string.frequency_normal,
        "frequent" to R.string.frequency_frequent,
    )

/** What the planets look like, what moves on the wall, and the language of the wall. */
@Composable
internal fun WallSettings(
    settings: BehaviorSettingsDto,
    viewModel: ManagerViewModel,
) {
    Column {
        PanelTitle(stringResource(R.string.planet_look))
        PlanetLooks(settings.planetRendering, onChoose = viewModel::setPlanetRendering)
        Hint(stringResource(R.string.planet_look_hint), Modifier.padding(top = 10.dp))

        PanelTitle(stringResource(R.string.on_the_wall), Modifier.padding(top = 24.dp, bottom = 4.dp))
        SwitchRow(
            title = stringResource(R.string.calm_sky),
            sentence = stringResource(R.string.calm_sky_hint),
            isOn = settings.calmMode,
            onChange = viewModel::setCalmMode,
        )
        SwitchRow(
            title = stringResource(R.string.clean_wall),
            sentence = stringResource(R.string.clean_wall_hint),
            isOn = settings.cleanWall,
            onChange = viewModel::setCleanWall,
        )
        // A clean wall names nobody.
        if (!settings.cleanWall) {
            NewestName(settings.newestNameSeconds, onChoose = viewModel::setNewestNameSeconds)
        }
        SwitchRow(
            title = stringResource(R.string.planet_visits),
            sentence = stringResource(R.string.planet_visits_hint),
            isOn = settings.planetVisits,
            onChange = viewModel::setPlanetVisits,
        )
        SwitchRow(
            title = stringResource(R.string.ambient_theme_effects),
            sentence = stringResource(R.string.ambient_theme_effects_hint),
            isOn = settings.ambientEffects,
            onChange = viewModel::setAmbientEffects,
        )
        FlyingThings(settings, viewModel)

        PanelTitle(stringResource(R.string.projector_language), Modifier.padding(top = 24.dp, bottom = 12.dp))
        Choice(
            question = stringResource(R.string.projector_language),
            answers =
                listOf(
                    "en" to stringResource(R.string.projector_english),
                    "fr" to stringResource(R.string.projector_french),
                ),
            chosen = settings.projectorLanguage,
            onChoose = viewModel::setProjectorLanguage,
        )
    }
}

/** Rocks and comets. At Easter some of the rocks are eggs. */
@Composable
private fun FlyingThings(
    settings: BehaviorSettingsDto,
    viewModel: ManagerViewModel,
) {
    val isEaster = settings.mode == "manual" && settings.manualTheme == "easter"
    SwitchRow(
        title = stringResource(if (isEaster) R.string.easter_egg_belt else R.string.asteroid_belt),
        sentence = stringResource(if (isEaster) R.string.easter_egg_belt_hint else R.string.asteroid_belt_hint),
        isOn = settings.asteroidBeltEnabled,
        onChange = viewModel::setAsteroidBeltEnabled,
    )
    val comets = stringResource(R.string.comets)
    SwitchRow(
        title = comets,
        sentence = stringResource(R.string.comets_hint),
        isOn = settings.cometsEnabled,
        onChange = viewModel::setCometsEnabled,
    )
    if (settings.cometsEnabled) {
        HowOften(comets, settings.cometFrequency, onChoose = viewModel::setCometFrequency)
    }
    val flybys = stringResource(if (isEaster) R.string.easter_egg_flybys else R.string.flyby_asteroids)
    SwitchRow(
        title = flybys,
        sentence = stringResource(if (isEaster) R.string.easter_egg_flybys_hint else R.string.flyby_asteroids_hint),
        isOn = settings.flybyAsteroidsEnabled,
        onChange = viewModel::setFlybyAsteroidsEnabled,
    )
    if (settings.flybyAsteroidsEnabled) {
        HowOften(flybys, settings.flybyFrequency, onChoose = viewModel::setFlybyFrequency)
    }
}

@Composable
private fun HowOften(
    what: String,
    frequency: String,
    onChoose: (String) -> Unit,
) {
    Choice(
        question = stringResource(R.string.how_often, what),
        answers = Frequencies.map { (value, words) -> value to stringResource(words) },
        chosen = frequency,
        onChoose = onChoose,
        modifier = Modifier.padding(bottom = 8.dp),
    )
}

@Composable
private fun NewestName(
    seconds: Int,
    onChoose: (Int) -> Unit,
) {
    val title = stringResource(R.string.newest_name)
    Column(
        verticalArrangement = Arrangement.spacedBy(10.dp),
        modifier = Modifier.padding(vertical = 8.dp),
    ) {
        SettingWords(title, stringResource(R.string.newest_name_hint))
        Choice(
            question = title,
            answers = NewestNameTimes.map { (value, words) -> value to stringResource(words) },
            chosen = seconds,
            onChoose = onChoose,
        )
    }
}

/** The same drawing, shown both ways. */
@Composable
private fun PlanetLooks(
    look: String,
    onChoose: (String) -> Unit,
) {
    Row(
        horizontalArrangement = Arrangement.spacedBy(12.dp),
        modifier =
            Modifier
                .fillMaxWidth()
                .padding(top = 12.dp)
                .height(IntrinsicSize.Max)
                .selectableGroup(),
    ) {
        PlanetLook(
            picture = R.drawable.look_front_view,
            words = stringResource(R.string.planet_look_front_view),
            isChosen = look == "front-view",
            onChoose = { onChoose("front-view") },
            modifier = Modifier.weight(1f).fillMaxHeight(),
        )
        PlanetLook(
            picture = R.drawable.look_classic,
            words = stringResource(R.string.planet_look_classic),
            isChosen = look != "front-view",
            onChoose = { onChoose("classic") },
            modifier = Modifier.weight(1f).fillMaxHeight(),
        )
    }
}

@Composable
private fun PlanetLook(
    @DrawableRes picture: Int,
    words: String,
    isChosen: Boolean,
    onChoose: () -> Unit,
    modifier: Modifier = Modifier,
) {
    val corner = RoundedCornerShape(24.dp)
    Column(
        horizontalAlignment = Alignment.CenterHorizontally,
        verticalArrangement = Arrangement.spacedBy(8.dp),
        modifier =
            modifier
                .clip(corner)
                .background(if (isChosen) GalaxyColors.raised else GalaxyColors.panel)
                .then(if (isChosen) Modifier.border(3.dp, GalaxyColors.gold, corner) else Modifier)
                .selectable(selected = isChosen, role = Role.RadioButton, onClick = onChoose)
                .padding(horizontal = 6.dp, vertical = 14.dp),
    ) {
        Image(
            painter = painterResource(picture),
            contentDescription = null,
            modifier = Modifier.size(92.dp),
        )
        Text(text = words, style = MaterialTheme.typography.titleSmall, textAlign = TextAlign.Center)
    }
}

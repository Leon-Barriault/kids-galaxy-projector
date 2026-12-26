package com.kidsgalaxy.manager.ui

import androidx.activity.compose.BackHandler
import androidx.compose.foundation.BorderStroke
import androidx.compose.foundation.background
import androidx.compose.foundation.border
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.PaddingValues
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.WindowInsets
import androidx.compose.foundation.layout.WindowInsetsSides
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.heightIn
import androidx.compose.foundation.layout.only
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.safeDrawing
import androidx.compose.foundation.layout.windowInsetsPadding
import androidx.compose.foundation.lazy.grid.GridCells
import androidx.compose.foundation.lazy.grid.LazyGridState
import androidx.compose.foundation.lazy.grid.LazyVerticalGrid
import androidx.compose.foundation.lazy.grid.items
import androidx.compose.foundation.lazy.grid.rememberLazyGridState
import androidx.compose.foundation.selection.selectable
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material3.ButtonDefaults
import androidx.compose.material3.HorizontalDivider
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.OutlinedButton
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.collectAsState
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.saveable.rememberSaveable
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.alpha
import androidx.compose.ui.draw.clip
import androidx.compose.ui.res.stringResource
import androidx.compose.ui.text.style.TextOverflow
import androidx.compose.ui.unit.Dp
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import com.kidsgalaxy.look.GalaxyColors
import com.kidsgalaxy.look.TOUCH_TARGET
import com.kidsgalaxy.manager.ManagerUiState
import com.kidsgalaxy.manager.ManagerViewModel
import com.kidsgalaxy.manager.PlanetPhoto
import com.kidsgalaxy.manager.R
import com.kidsgalaxy.manager.data.PlanetDto

/** The planet that is leaving is still here, but one can no longer press it. */
private const val LEAVING = 0.4f

/** What an adult is asked before something leaves for good. */
private sealed interface PlanetQuestion {
    data class Remove(
        val planet: PlanetDto,
    ) : PlanetQuestion

    data object RemoveAll : PlanetQuestion

    data object EraseNames : PlanetQuestion
}

/** The planets as pictures. The chosen one is on the right, or alone on a screen without that room. */
@Composable
internal fun PlanetsTab(
    layout: ManagerLayout,
    state: ManagerUiState,
    galaxyName: String,
    viewModel: ManagerViewModel,
) {
    val pictures by viewModel.pictures.collectAsState()
    val grid = rememberLazyGridState()
    var chosenId by rememberSaveable { mutableStateOf<String?>(null) }
    var question by remember { mutableStateOf<PlanetQuestion?>(null) }
    val pressed = state.planets.firstOrNull { it.id == chosenId }
    val chosen = pressed ?: firstPlanetOf(state).takeIf { layout.isSideBySide }

    val chosenPlanet =
        @Composable { planet: PlanetDto, portrait: Dp ->
            ChosenPlanet(
                planet = planet,
                photo = pictures[planet.id],
                portrait = portrait,
                state = state,
                onPrint = { viewModel.requestPrint(planet) },
                onSave = { viewModel.requestStl(planet) },
                onRemove = { question = PlanetQuestion.Remove(planet) },
            )
        }
    val beforeYouLeave =
        @Composable {
            BeforeYouLeave(isErasing = state.isClearingNames, onErase = { question = PlanetQuestion.EraseNames })
        }

    if (pressed != null && !layout.isSideBySide) {
        BackHandler { chosenId = null }
        PlanetPage(layout, onBack = { chosenId = null }) { portrait -> chosenPlanet(pressed, portrait) }
    } else {
        Row(modifier = Modifier.fillMaxSize()) {
            Gallery(
                layout = layout,
                state = state,
                pictures = pictures,
                chosenId = chosen?.id,
                grid = grid,
                onChoose = { chosenId = it },
                onClearAll = { question = PlanetQuestion.RemoveAll },
                last = if (layout.isSideBySide) null else beforeYouLeave,
                modifier = Modifier.weight(1f),
            )
            if (chosen != null && layout.isSideBySide) {
                SidePanel(layout) { room ->
                    chosenPlanet(chosen, layout.portraitIn(room))
                    HorizontalDivider(
                        color = GalaxyColors.line.copy(alpha = 0.35f),
                        modifier = Modifier.padding(vertical = 20.dp),
                    )
                    beforeYouLeave()
                }
            }
        }
    }

    question?.let { asked ->
        Question(asked, galaxyName, viewModel, onAnswered = { question = null })
    }
}

/** Before anyone has pressed a planet, the first one is shown. It stays when a newer one arrives. */
@Composable
private fun firstPlanetOf(state: ManagerUiState): PlanetDto? {
    var firstId by remember { mutableStateOf<String?>(null) }
    val first = state.planets.firstOrNull { it.id == firstId } ?: state.planets.firstOrNull()
    LaunchedEffect(first?.id) { firstId = first?.id }
    return first
}

@Composable
private fun Gallery(
    layout: ManagerLayout,
    state: ManagerUiState,
    pictures: Map<String, PlanetPhoto>,
    chosenId: String?,
    grid: LazyGridState,
    onChoose: (String) -> Unit,
    onClearAll: () -> Unit,
    last: (@Composable () -> Unit)?,
    modifier: Modifier = Modifier,
) {
    val onWall = state.planetsOnWall
    val older = state.olderPlanets
    val planetCard =
        @Composable { planet: PlanetDto ->
            PlanetCard(
                planet = planet,
                photo = pictures[planet.id],
                isChosen = planet.id == chosenId,
                isLeaving = state.isClearing || planet.id in state.deletingIds,
                onChoose = { onChoose(planet.id) },
            )
        }
    LazyVerticalGrid(
        columns = GridCells.Adaptive(layout.planetCard),
        state = grid,
        horizontalArrangement = Arrangement.spacedBy(12.dp),
        verticalArrangement = Arrangement.spacedBy(12.dp),
        contentPadding = PaddingValues(start = layout.edge, top = 24.dp, end = layout.edge, bottom = 92.dp),
        modifier =
            modifier.windowInsetsPadding(
                WindowInsets.safeDrawing.only(WindowInsetsSides.Vertical + WindowInsetsSides.End),
            ),
    ) {
        wholeRow {
            GalleryTitle(layout, planets = state.planets.size, onWall = onWall.size, state.isClearing, onClearAll)
        }
        items(onWall, key = { it.id }) { planetCard(it) }
        if (older.isNotEmpty()) {
            wholeRow {
                Column(modifier = Modifier.padding(top = 20.dp, bottom = 4.dp)) {
                    PanelTitle(stringResource(R.string.older_planets))
                    Hint(stringResource(R.string.older_planets_why, onWall.size))
                }
            }
            items(older, key = { it.id }) { planetCard(it) }
        }
        if (last != null && state.planets.isNotEmpty()) {
            wholeRow {
                Column(
                    modifier =
                        Modifier
                            .padding(top = 20.dp)
                            .background(GalaxyColors.side, RoundedCornerShape(26.dp))
                            .padding(20.dp),
                ) {
                    last()
                }
            }
        }
    }
}

@Composable
private fun GalleryTitle(
    layout: ManagerLayout,
    planets: Int,
    onWall: Int,
    isClearing: Boolean,
    onClearAll: () -> Unit,
) {
    Row(
        verticalAlignment = Alignment.CenterVertically,
        horizontalArrangement = Arrangement.spacedBy(12.dp),
        modifier = Modifier.fillMaxWidth().padding(bottom = 6.dp),
    ) {
        ScreenTitle(
            layout = layout,
            title =
                when {
                    planets == 0 -> stringResource(R.string.no_planets)
                    onWall == 1 -> stringResource(R.string.planet_on_wall)
                    else -> stringResource(R.string.planets_on_wall, onWall)
                },
            modifier = Modifier.weight(1f),
        )
        if (planets > 0) {
            OutlinedButton(
                onClick = onClearAll,
                enabled = !isClearing,
                colors = ButtonDefaults.outlinedButtonColors(contentColor = GalaxyColors.rose),
                border = BorderStroke(1.5.dp, GalaxyColors.rose.copy(alpha = 0.55f)),
                modifier = Modifier.heightIn(min = TOUCH_TARGET),
            ) {
                Text(text = stringResource(R.string.clear_all), style = MaterialTheme.typography.titleSmall)
            }
        }
    }
}

@Composable
private fun PlanetCard(
    planet: PlanetDto,
    photo: PlanetPhoto?,
    isChosen: Boolean,
    isLeaving: Boolean,
    onChoose: () -> Unit,
) {
    val shape = stringResource(shapeName(planet.style))
    val corner = RoundedCornerShape(26.dp)
    Column(
        horizontalAlignment = Alignment.CenterHorizontally,
        modifier =
            Modifier
                .clip(corner)
                .background(if (isChosen) GalaxyColors.raised else GalaxyColors.panel)
                .then(if (isChosen) Modifier.border(3.dp, GalaxyColors.gold, corner) else Modifier)
                .selectable(selected = isChosen, enabled = !isLeaving, onClick = onChoose)
                .alpha(if (isLeaving) LEAVING else 1f)
                .padding(vertical = 14.dp),
    ) {
        GalleryPicture(photo)
        Text(
            text = planet.name.ifBlank { shape },
            style = MaterialTheme.typography.titleLarge,
            fontSize = 17.sp,
            maxLines = 1,
            overflow = TextOverflow.Ellipsis,
            modifier = Modifier.padding(horizontal = 6.dp),
        )
        Text(
            text = if (planet.name.isBlank()) "" else shape,
            style = MaterialTheme.typography.bodySmall,
            color = GalaxyColors.softText,
            maxLines = 1,
            overflow = TextOverflow.Ellipsis,
            modifier = Modifier.padding(horizontal = 6.dp),
        )
    }
}

@Composable
private fun Question(
    question: PlanetQuestion,
    galaxyName: String,
    viewModel: ManagerViewModel,
    onAnswered: () -> Unit,
) {
    when (question) {
        is PlanetQuestion.Remove -> {
            val planet = question.planet
            QuestionDialog(
                title = stringResource(R.string.remove_planet),
                sentence =
                    if (planet.name.isBlank()) {
                        stringResource(R.string.remove_unnamed_body, galaxyName)
                    } else {
                        stringResource(R.string.remove_planet_body, planet.name, galaxyName)
                    },
                yes = stringResource(R.string.remove),
                no = stringResource(R.string.cancel),
                onYes = {
                    viewModel.deletePlanet(planet.id)
                    onAnswered()
                },
                onNo = onAnswered,
            )
        }
        PlanetQuestion.RemoveAll ->
            QuestionDialog(
                title = stringResource(R.string.remove_every_planet),
                sentence = stringResource(R.string.remove_every_planet_body, galaxyName),
                yes = stringResource(R.string.clear_all),
                no = stringResource(R.string.keep_them),
                onYes = {
                    viewModel.clearAll()
                    onAnswered()
                },
                onNo = onAnswered,
            )
        PlanetQuestion.EraseNames ->
            QuestionDialog(
                title = stringResource(R.string.erase_names_title),
                sentence = stringResource(R.string.erase_names_body),
                yes = stringResource(R.string.erase_names),
                no = stringResource(R.string.cancel),
                onYes = {
                    viewModel.clearPlanetNames()
                    onAnswered()
                },
                onNo = onAnswered,
            )
    }
}

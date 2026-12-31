package com.kidsgalaxy.manager.ui

import androidx.annotation.DrawableRes
import androidx.annotation.StringRes
import androidx.compose.foundation.Image
import androidx.compose.foundation.background
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.BoxScope
import androidx.compose.foundation.layout.BoxWithConstraints
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.PaddingValues
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.WindowInsets
import androidx.compose.foundation.layout.WindowInsetsSides
import androidx.compose.foundation.layout.fillMaxHeight
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.heightIn
import androidx.compose.foundation.layout.offset
import androidx.compose.foundation.layout.only
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.safeDrawing
import androidx.compose.foundation.layout.safeDrawingPadding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.layout.width
import androidx.compose.foundation.layout.windowInsetsPadding
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.selection.selectable
import androidx.compose.foundation.selection.selectableGroup
import androidx.compose.foundation.shape.CircleShape
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.foundation.verticalScroll
import androidx.compose.material3.AlertDialog
import androidx.compose.material3.CircularProgressIndicator
import androidx.compose.material3.Icon
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.SnackbarHost
import androidx.compose.material3.SnackbarHostState
import androidx.compose.material3.Text
import androidx.compose.material3.TextButton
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
import androidx.compose.ui.draw.clip
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.platform.testTag
import androidx.compose.ui.res.painterResource
import androidx.compose.ui.res.stringResource
import androidx.compose.ui.semantics.LiveRegionMode
import androidx.compose.ui.semantics.Role
import androidx.compose.ui.semantics.contentDescription
import androidx.compose.ui.semantics.liveRegion
import androidx.compose.ui.semantics.semantics
import androidx.compose.ui.semantics.stateDescription
import androidx.compose.ui.text.style.TextAlign
import androidx.compose.ui.text.style.TextOverflow
import androidx.compose.ui.unit.Dp
import androidx.compose.ui.unit.dp
import com.kidsgalaxy.connection.GalaxyTarget
import com.kidsgalaxy.connection.UiLanguage
import com.kidsgalaxy.connection.languageLetters
import com.kidsgalaxy.look.GalaxyColors
import com.kidsgalaxy.look.QuietButton
import com.kidsgalaxy.manager.ManagerError
import com.kidsgalaxy.manager.ManagerStatus
import com.kidsgalaxy.manager.ManagerUiState
import com.kidsgalaxy.manager.ManagerViewModel
import com.kidsgalaxy.manager.R
import com.kidsgalaxy.manager.TabletNews
import com.kidsgalaxy.manager.TabletsViewModel
import com.kidsgalaxy.look.R as LookR

/** Something needs a look: the projector is off, or the computer does not answer. */
private val Trouble = Color(0xFFFFB04A)
private val TroubleBehindWords = Color(0xFF5B2430)

internal enum class ManagerTab(
    @StringRes val title: Int,
    @DrawableRes val icon: Int,
) {
    PLANETS(R.string.tab_planets, R.drawable.ic_tab_planets),
    SKY(R.string.tab_sky, R.drawable.ic_tab_sky),
    HEALTH(R.string.tab_health, R.drawable.ic_tab_health),
    TABLETS(R.string.tab_tablets, R.drawable.ic_tab_tablets),
}

/** Which galaxy this tablet manages, and in which language. */
private class TabletChoices(
    val galaxyName: String,
    val language: UiLanguage,
    val onConfigureGalaxy: () -> Unit,
    val onToggleLanguage: () -> Unit,
)

/** Everything an adult can see and do in the room. */
@Composable
fun ManagerTools(
    viewModel: ManagerViewModel,
    tabletsViewModel: TabletsViewModel,
    galaxy: GalaxyTarget,
    language: UiLanguage,
    onToggleLanguage: () -> Unit,
    onConfigureGalaxy: () -> Unit,
) {
    val state by viewModel.uiState.collectAsState()
    var open by rememberSaveable { mutableStateOf(ManagerTab.PLANETS) }
    val choices = TabletChoices(galaxy.name, language, onConfigureGalaxy, onToggleLanguage)
    ManagerExportEffects(state = state, viewModel = viewModel)

    BoxWithConstraints(modifier = Modifier.fillMaxSize().background(GalaxyColors.night)) {
        val layout = ManagerLayout(maxWidth, maxHeight)
        val openTab =
            @Composable {
                Box(modifier = Modifier.fillMaxSize().background(GalaxyColors.night)) {
                    OpenTab(open, layout, state, galaxy.name, viewModel, tabletsViewModel)
                    Notices(state, viewModel, tabletsViewModel, panel = layout.panelBeside(open))
                }
            }
        if (layout.isNarrow) {
            Column(modifier = Modifier.fillMaxSize().background(GalaxyColors.side).safeDrawingPadding()) {
                PhoneHeader(choices)
                Box(modifier = Modifier.weight(1f)) { openTab() }
                Row(modifier = Modifier.selectableGroup().padding(6.dp)) {
                    ManagerTab.entries.forEach { tab ->
                        TabButton(
                            tab = tab,
                            isOpen = tab == open,
                            hasTrouble = tab == ManagerTab.HEALTH && state.hasTrouble,
                            isWide = false,
                            onOpen = { open = tab },
                            modifier = Modifier.weight(1f),
                        )
                    }
                }
            }
        } else {
            Row(modifier = Modifier.fillMaxSize()) {
                Rail(layout, open, state.hasTrouble, choices, onOpen = { open = it })
                Box(modifier = Modifier.weight(1f)) { openTab() }
            }
        }
    }

    state.error?.let { error ->
        AlertDialog(
            onDismissRequest = viewModel::clearError,
            title = { Text(stringResource(R.string.something_went_wrong)) },
            text = { Text(errorText(error)) },
            confirmButton = {
                TextButton(onClick = viewModel::clearError) { Text(stringResource(R.string.ok)) }
            },
        )
    }
}

/** How much of the right side the strip of [tab] takes. */
private fun ManagerLayout.panelBeside(tab: ManagerTab): Dp {
    val hasPanel = tab == ManagerTab.PLANETS || tab == ManagerTab.SKY
    return if (isSideBySide && hasPanel) sidePanel else 0.dp
}

private val ManagerUiState.hasTrouble: Boolean
    get() = lookError != null || roomHealth?.wallConnected == false

@Composable
private fun OpenTab(
    tab: ManagerTab,
    layout: ManagerLayout,
    state: ManagerUiState,
    galaxyName: String,
    viewModel: ManagerViewModel,
    tabletsViewModel: TabletsViewModel,
) {
    when (tab) {
        ManagerTab.PLANETS ->
            WhenKnown(state) { PlanetsTab(layout, state, galaxyName, viewModel) }
        ManagerTab.SKY ->
            WhenKnown(state) { SkyTab(layout, state, viewModel) }
        ManagerTab.HEALTH -> HealthTab(layout, state)
        ManagerTab.TABLETS -> TabletsTab(layout, tabletsViewModel)
    }
}

/** Nothing is shown as true before the room has answered for the first time. */
@Composable
private fun WhenKnown(
    state: ManagerUiState,
    content: @Composable () -> Unit,
) {
    if (state.hasLooked) {
        content()
    } else {
        Box(modifier = Modifier.fillMaxSize(), contentAlignment = Alignment.Center) {
            CircularProgressIndicator()
        }
    }
}

/** What has just been done leaves by itself. That the room does not answer stays until it does. */
@Composable
private fun BoxScope.Notices(
    state: ManagerUiState,
    viewModel: ManagerViewModel,
    tabletsViewModel: TabletsViewModel,
    panel: Dp,
) {
    val tablets by tabletsViewModel.uiState.collectAsState()
    val host = remember { SnackbarHostState() }
    val news = state.status?.let { statusText(it) } ?: tablets.news?.let { newsText(it) }
    LaunchedEffect(news) {
        if (news == null) return@LaunchedEffect
        host.showSnackbar(news)
        viewModel.clearStatus()
        tabletsViewModel.clearNews()
    }
    Column(
        horizontalAlignment = Alignment.CenterHorizontally,
        verticalArrangement = Arrangement.spacedBy(8.dp),
        modifier =
            Modifier
                .align(Alignment.BottomCenter)
                .padding(end = panel)
                .windowInsetsPadding(WindowInsets.safeDrawing.only(WindowInsetsSides.Bottom))
                .padding(16.dp),
    ) {
        SnackbarHost(hostState = host) { Notice(it.visuals.message, GalaxyColors.raised) }
        state.lookError?.let { Notice(lookErrorText(it), TroubleBehindWords) }
    }
}

@Composable
private fun Notice(
    sentence: String,
    background: Color,
) {
    Text(
        text = sentence,
        style = MaterialTheme.typography.titleSmall,
        color = GalaxyColors.text,
        textAlign = TextAlign.Center,
        modifier =
            Modifier
                .semantics { liveRegion = LiveRegionMode.Polite }
                .background(background, RoundedCornerShape(24.dp))
                .padding(horizontal = 22.dp, vertical = 12.dp),
    )
}

@Composable
private fun PhoneHeader(choices: TabletChoices) {
    Row(
        verticalAlignment = Alignment.CenterVertically,
        horizontalArrangement = Arrangement.spacedBy(10.dp),
        modifier = Modifier.fillMaxWidth().padding(horizontal = 12.dp, vertical = 6.dp),
    ) {
        PlanetMark(Modifier.size(32.dp))
        Box(modifier = Modifier.weight(1f)) { GalaxyButton(choices) }
        LanguageButton(choices)
    }
}

@Composable
private fun Rail(
    layout: ManagerLayout,
    open: ManagerTab,
    hasTrouble: Boolean,
    choices: TabletChoices,
    onOpen: (ManagerTab) -> Unit,
) {
    BoxWithConstraints(
        modifier =
            Modifier
                .background(GalaxyColors.side)
                .windowInsetsPadding(
                    WindowInsets.safeDrawing.only(WindowInsetsSides.Start + WindowInsetsSides.Vertical),
                ).width(layout.rail)
                .fillMaxHeight(),
    ) {
        Column(
            verticalArrangement = Arrangement.SpaceBetween,
            modifier =
                Modifier
                    .fillMaxWidth()
                    .verticalScroll(rememberScrollState())
                    .heightIn(min = maxHeight)
                    .padding(horizontal = if (layout.hasWideRail) 14.dp else 8.dp, vertical = 20.dp),
        ) {
            Column(
                verticalArrangement = Arrangement.spacedBy(6.dp),
                modifier = Modifier.selectableGroup(),
            ) {
                Brand(layout)
                ManagerTab.entries.forEach { tab ->
                    TabButton(
                        tab = tab,
                        isOpen = tab == open,
                        hasTrouble = tab == ManagerTab.HEALTH && hasTrouble,
                        isWide = layout.hasWideRail,
                        onOpen = { onOpen(tab) },
                        modifier = Modifier.fillMaxWidth(),
                    )
                }
            }
            Column(
                verticalArrangement = Arrangement.spacedBy(8.dp),
                modifier = Modifier.padding(top = 16.dp),
            ) {
                GalaxyButton(choices, Modifier.fillMaxWidth())
                LanguageButton(choices, Modifier.fillMaxWidth())
            }
        }
    }
}

@Composable
private fun PlanetMark(modifier: Modifier) {
    Image(painter = painterResource(LookR.drawable.look_planet), contentDescription = null, modifier = modifier)
}

@Composable
private fun Brand(layout: ManagerLayout) {
    Row(
        verticalAlignment = Alignment.CenterVertically,
        horizontalArrangement =
            Arrangement.spacedBy(10.dp, if (layout.hasWideRail) Alignment.Start else Alignment.CenterHorizontally),
        modifier = Modifier.fillMaxWidth().padding(start = if (layout.hasWideRail) 12.dp else 0.dp, bottom = 14.dp),
    ) {
        PlanetMark(Modifier.size(34.dp))
        if (layout.hasWideRail) {
            Text(
                text = stringResource(R.string.manager_brand),
                style = MaterialTheme.typography.titleLarge,
                maxLines = 1,
                overflow = TextOverflow.Ellipsis,
            )
        }
    }
}

@Composable
private fun TabButton(
    tab: ManagerTab,
    isOpen: Boolean,
    hasTrouble: Boolean,
    isWide: Boolean,
    onOpen: () -> Unit,
    modifier: Modifier = Modifier,
) {
    val trouble = stringResource(R.string.tab_needs_a_look)
    val button =
        modifier
            .clip(RoundedCornerShape(20.dp))
            .background(if (isOpen) GalaxyColors.raised else Color.Transparent)
            .selectable(selected = isOpen, role = Role.Tab, onClick = onOpen)
            .semantics { if (hasTrouble) stateDescription = trouble }
    if (isWide) {
        Row(
            verticalAlignment = Alignment.CenterVertically,
            horizontalArrangement = Arrangement.spacedBy(13.dp),
            modifier = button.heightIn(min = 56.dp).padding(horizontal = 14.dp),
        ) {
            TabIcon(tab, isOpen, hasTrouble)
            TabWords(tab, isOpen, isWide = true)
        }
    } else {
        Column(
            horizontalAlignment = Alignment.CenterHorizontally,
            verticalArrangement = Arrangement.spacedBy(4.dp, Alignment.CenterVertically),
            modifier = button.heightIn(min = 60.dp).padding(horizontal = 2.dp, vertical = 8.dp),
        ) {
            TabIcon(tab, isOpen, hasTrouble)
            TabWords(tab, isOpen, isWide = false)
        }
    }
}

@Composable
private fun TabIcon(
    tab: ManagerTab,
    isOpen: Boolean,
    hasTrouble: Boolean,
) {
    Box {
        Icon(
            painter = painterResource(tab.icon),
            contentDescription = null,
            tint = if (isOpen) GalaxyColors.gold else GalaxyColors.softText,
            modifier = Modifier.size(25.dp),
        )
        if (hasTrouble) {
            Box(
                modifier =
                    Modifier
                        .align(Alignment.TopEnd)
                        .offset(x = 5.dp, y = (-4).dp)
                        .size(11.dp)
                        .background(Trouble, CircleShape),
            )
        }
    }
}

@Composable
private fun TabWords(
    tab: ManagerTab,
    isOpen: Boolean,
    isWide: Boolean,
) {
    val type = MaterialTheme.typography
    Text(
        text = stringResource(tab.title),
        style = if (isWide) type.titleMedium else type.labelSmall,
        color = if (isOpen) GalaxyColors.text else GalaxyColors.softText,
        maxLines = 1,
        overflow = TextOverflow.Ellipsis,
    )
}

@Composable
private fun GalaxyButton(
    choices: TabletChoices,
    modifier: Modifier = Modifier,
) {
    val description = stringResource(R.string.galaxy_button, choices.galaxyName)
    QuietButton(
        onClick = choices.onConfigureGalaxy,
        shape = RoundedCornerShape(18.dp),
        contentPadding = PaddingValues(horizontal = 12.dp, vertical = 6.dp),
        textStyle = MaterialTheme.typography.labelMedium,
        modifier = modifier.testTag(ManagerTestTags.GALAXY).semantics { contentDescription = description },
    ) {
        Text(
            text = choices.galaxyName,
            textAlign = TextAlign.Center,
            maxLines = 2,
            overflow = TextOverflow.Ellipsis,
        )
    }
}

@Composable
private fun LanguageButton(
    choices: TabletChoices,
    modifier: Modifier = Modifier,
) {
    val description = stringResource(R.string.language_toggle_description)
    QuietButton(
        onClick = choices.onToggleLanguage,
        shape = RoundedCornerShape(18.dp),
        textStyle = MaterialTheme.typography.titleSmall,
        modifier = modifier.testTag(ManagerTestTags.LANGUAGE).semantics { contentDescription = description },
    ) {
        Text(text = languageLetters(spoken = choices.language), maxLines = 1)
    }
}

@Composable
private fun statusText(status: ManagerStatus): String =
    when (status) {
        is ManagerStatus.Removed ->
            if (status.name.isNullOrBlank()) {
                stringResource(R.string.status_planet_removed)
            } else {
                stringResource(R.string.status_removed_named, status.name)
            }
        is ManagerStatus.Cleared -> stringResource(R.string.status_cleared, status.count)
        ManagerStatus.NamesCleared -> stringResource(R.string.status_names_cleared)
    }

@Composable
private fun newsText(news: TabletNews): String =
    when (news) {
        is TabletNews.Linked -> stringResource(R.string.tablet_is_linked, news.name)
        TabletNews.RemoveFailed -> stringResource(R.string.tablet_remove_failed)
        TabletNews.ClearFailed -> stringResource(R.string.tablets_clear_failed)
    }

@Composable
private fun lookErrorText(error: ManagerError): String =
    when (error) {
        is ManagerError.LoadFailed -> stringResource(R.string.refused, error.code)
        else -> stringResource(R.string.no_answer)
    }

@Composable
private fun errorText(error: ManagerError): String =
    when (error) {
        is ManagerError.LoadFailed -> stringResource(R.string.refused, error.code)
        is ManagerError.DeleteFailed -> stringResource(R.string.error_delete_failed, error.code)
        is ManagerError.ClearFailed -> stringResource(R.string.error_clear_failed, error.code)
        is ManagerError.NamesClearFailed -> stringResource(R.string.error_names_clear_failed, error.code)
        is ManagerError.BehaviorUpdateFailed -> stringResource(R.string.error_behavior_update_failed, error.code)
        ManagerError.Network -> stringResource(R.string.error_network)
    }

package com.kidsgalaxy.manager.ui

import androidx.annotation.DrawableRes
import androidx.annotation.StringRes
import androidx.compose.foundation.Image
import androidx.compose.foundation.background
import androidx.compose.foundation.border
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.BoxScope
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.ExperimentalLayoutApi
import androidx.compose.foundation.layout.FlowRow
import androidx.compose.foundation.layout.PaddingValues
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.WindowInsets
import androidx.compose.foundation.layout.WindowInsetsSides
import androidx.compose.foundation.layout.aspectRatio
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.only
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.safeDrawing
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.layout.widthIn
import androidx.compose.foundation.layout.windowInsetsPadding
import androidx.compose.foundation.lazy.grid.GridCells
import androidx.compose.foundation.lazy.grid.LazyVerticalGrid
import androidx.compose.foundation.lazy.grid.items
import androidx.compose.foundation.selection.selectable
import androidx.compose.foundation.selection.toggleable
import androidx.compose.foundation.shape.CircleShape
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material3.DropdownMenu
import androidx.compose.material3.DropdownMenuItem
import androidx.compose.material3.Icon
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.graphics.Brush
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.ColorFilter
import androidx.compose.ui.graphics.ColorMatrix
import androidx.compose.ui.layout.ContentScale
import androidx.compose.ui.res.painterResource
import androidx.compose.ui.res.stringResource
import androidx.compose.ui.semantics.Role
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import com.kidsgalaxy.look.GalaxyColors
import com.kidsgalaxy.look.QuietButton
import com.kidsgalaxy.manager.ManagerUiState
import com.kidsgalaxy.manager.ManagerViewModel
import com.kidsgalaxy.manager.R

/** In the order of the year. The last two are not tied to a day. */
internal enum class SkyTheme(
    val wireValue: String,
    @StringRes val title: Int,
    @DrawableRes val picture: Int,
    val hasDay: Boolean = true,
) {
    NEW_YEAR("new-year", R.string.theme_new_year, R.drawable.theme_new_year),
    FAMILY_DAY("family-day", R.string.theme_family_day, R.drawable.theme_family_day),
    EASTER("easter", R.string.theme_easter, R.drawable.theme_easter),
    FETE_NATIONALE("fete-nationale", R.string.theme_fete_nationale, R.drawable.theme_fete_nationale),
    CANADA_DAY("canada-day", R.string.theme_canada_day, R.drawable.theme_canada_day),
    THANKSGIVING("thanksgiving", R.string.theme_thanksgiving, R.drawable.theme_thanksgiving),
    HALLOWEEN("halloween", R.string.theme_halloween, R.drawable.theme_halloween),
    REMEMBRANCE_DAY("remembrance-day", R.string.theme_remembrance_day, R.drawable.theme_remembrance_day),
    CHRISTMAS("christmas", R.string.theme_christmas, R.drawable.theme_christmas),
    DEFAULT("default", R.string.theme_default, R.drawable.theme_default, hasDay = false),
    NIGHT_SKY("night-sky", R.string.theme_night_sky, R.drawable.theme_night_sky, hasDay = false),
    ;

    companion object {
        fun of(wireValue: String): SkyTheme = entries.firstOrNull { it.wireValue == wireValue } ?: DEFAULT
    }
}

private val Regions =
    listOf(
        "ca-qc" to R.string.region_quebec,
        "ca-on" to R.string.region_ontario,
        "ca-ab" to R.string.region_alberta,
        "ca-bc" to R.string.region_british_columbia,
        "ca-sk" to R.string.region_saskatchewan,
        "ca-nb" to R.string.region_new_brunswick,
        "ca-other" to R.string.region_other_canada,
    )

private val Grey = ColorFilter.colorMatrix(ColorMatrix().apply { setToSaturation(0f) })

/** The sky as pictures, and beside it what the planets look like and what moves on the wall. */
@Composable
internal fun SkyTab(
    layout: ManagerLayout,
    state: ManagerUiState,
    viewModel: ManagerViewModel,
) {
    val settings = state.behaviorSettings
    val isManual = settings.mode == "manual"
    val today = SkyTheme.of(state.themeToday)
    val picked = SkyTheme.of(settings.manualTheme)
    Row(modifier = Modifier.fillMaxSize()) {
        LazyVerticalGrid(
            columns = GridCells.Adaptive(layout.themeCard),
            horizontalArrangement = Arrangement.spacedBy(14.dp),
            verticalArrangement = Arrangement.spacedBy(14.dp),
            contentPadding = PaddingValues(start = layout.edge, top = 24.dp, end = layout.edge, bottom = 92.dp),
            modifier =
                Modifier
                    .weight(1f)
                    .windowInsetsPadding(
                        WindowInsets.safeDrawing.only(WindowInsetsSides.Vertical + WindowInsetsSides.End),
                    ),
        ) {
            wholeRow { SkyTitle(layout, isManual, onModeChange = viewModel::setBehaviorMode) }
            wholeRow { SkySentences(isManual, today, picked) }
            items(SkyTheme.entries.filter { isManual || it.hasDay }, key = { it.wireValue }) { theme ->
                if (isManual) {
                    ManualTheme(layout, theme, isPicked = theme == picked, onPick = viewModel::setManualTheme)
                } else {
                    ThemeOfTheDay(
                        layout = layout,
                        theme = theme,
                        isToday = theme == today,
                        isUsed = theme.wireValue in settings.enabledThemes,
                        onUse = viewModel::setThemeEnabled,
                    )
                }
            }
            if (!isManual) {
                wholeRow { Region(settings.region, onChoose = viewModel::setRegion) }
            }
            if (!layout.isSideBySide) {
                wholeRow {
                    Column(modifier = Modifier.padding(top = 20.dp).widthIn(max = 560.dp)) {
                        WallSettings(settings, viewModel)
                    }
                }
            }
        }
        if (layout.isSideBySide) {
            SidePanel(layout) { WallSettings(settings, viewModel) }
        }
    }
}

@OptIn(ExperimentalLayoutApi::class)
@Composable
private fun SkyTitle(
    layout: ManagerLayout,
    isManual: Boolean,
    onModeChange: (String) -> Unit,
) {
    val title = stringResource(R.string.theme)
    FlowRow(
        horizontalArrangement = Arrangement.SpaceBetween,
        verticalArrangement = Arrangement.spacedBy(8.dp),
        itemVerticalAlignment = Alignment.CenterVertically,
        modifier = Modifier.fillMaxWidth(),
    ) {
        ScreenTitle(layout, title)
        Choice(
            question = title,
            answers =
                listOf(
                    "auto" to stringResource(R.string.theme_auto),
                    "manual" to stringResource(R.string.theme_manual),
                ),
            chosen = if (isManual) "manual" else "auto",
            onChoose = onModeChange,
        )
    }
}

@Composable
private fun SkySentences(
    isManual: Boolean,
    today: SkyTheme,
    picked: SkyTheme,
) {
    Column(verticalArrangement = Arrangement.spacedBy(6.dp)) {
        if (!isManual) {
            Hint(stringResource(R.string.theme_auto_why, stringResource(today.title)))
            return@Column
        }
        Hint(stringResource(R.string.theme_manual_why))
        when (picked) {
            SkyTheme.EASTER -> Hint(stringResource(R.string.theme_easter_effects))
            SkyTheme.REMEMBRANCE_DAY -> Hint(stringResource(R.string.theme_remembrance_effects))
            else -> Unit
        }
    }
}

/** By hand, one presses the sky one wants. */
@Composable
private fun ManualTheme(
    layout: ManagerLayout,
    theme: SkyTheme,
    isPicked: Boolean,
    onPick: (String) -> Unit,
) {
    ThemePicture(
        layout = layout,
        theme = theme,
        isPicked = isPicked,
        modifier =
            Modifier.selectable(selected = isPicked, role = Role.RadioButton) { onPick(theme.wireValue) },
    )
}

/** With the calendar, one presses a day to skip it, and once more to bring it back. */
@Composable
private fun ThemeOfTheDay(
    layout: ManagerLayout,
    theme: SkyTheme,
    isToday: Boolean,
    isUsed: Boolean,
    onUse: (String, Boolean) -> Unit,
) {
    ThemePicture(
        layout = layout,
        theme = theme,
        isPicked = isToday,
        modifier = Modifier.toggleable(value = isUsed, role = Role.Switch) { onUse(theme.wireValue, it) },
        isSkipped = !isUsed,
        badge =
            when {
                isToday -> stringResource(R.string.theme_now)
                !isUsed -> stringResource(R.string.theme_skipped)
                else -> null
            },
    )
}

@Composable
private fun ThemePicture(
    layout: ManagerLayout,
    theme: SkyTheme,
    isPicked: Boolean,
    modifier: Modifier = Modifier,
    isSkipped: Boolean = false,
    badge: String? = null,
) {
    val corner = RoundedCornerShape(22.dp)
    Box(
        modifier =
            Modifier
                .clip(corner)
                .background(GalaxyColors.panel)
                .then(modifier),
    ) {
        Image(
            painter = painterResource(theme.picture),
            contentDescription = null,
            contentScale = ContentScale.Crop,
            colorFilter = if (isSkipped) Grey else null,
            alpha = if (isSkipped) 0.45f else 1f,
            modifier = Modifier.fillMaxWidth().aspectRatio(1.5f),
        )
        Box(
            modifier =
                Modifier
                    .matchParentSize()
                    .background(
                        Brush.verticalGradient(0.5f to Color.Transparent, 1f to GalaxyColors.night.copy(alpha = 0.9f)),
                    ),
        )
        Text(
            text = stringResource(theme.title),
            style =
                with(MaterialTheme.typography.titleLarge) {
                    // On a phone the longest word still has to fit.
                    if (layout.isNarrow) copy(fontSize = 16.sp, lineHeight = 19.sp) else this
                },
            color = if (isSkipped) GalaxyColors.softText else GalaxyColors.text,
            modifier = Modifier.align(Alignment.BottomStart).padding(horizontal = 14.dp, vertical = 10.dp),
        )
        if (badge != null) Badge(badge, isPicked)
        // Over the picture, so that it is as bright all the way round.
        if (isPicked) Box(modifier = Modifier.matchParentSize().border(3.dp, GalaxyColors.gold, corner))
    }
}

@Composable
private fun BoxScope.Badge(
    words: String,
    isGold: Boolean,
) {
    Text(
        text = words,
        style = MaterialTheme.typography.labelMedium,
        color = if (isGold) GalaxyColors.onGold else GalaxyColors.text,
        modifier =
            Modifier
                .align(Alignment.TopEnd)
                .padding(10.dp)
                .background(if (isGold) GalaxyColors.gold else GalaxyColors.night.copy(alpha = 0.85f), CircleShape)
                .padding(horizontal = 11.dp, vertical = 3.dp),
    )
}

/** Holidays are not the same everywhere in Canada. */
@OptIn(ExperimentalLayoutApi::class)
@Composable
private fun Region(
    region: String,
    onChoose: (String) -> Unit,
) {
    var isOpen by remember { mutableStateOf(false) }
    val name = Regions.firstOrNull { it.first == region }?.second ?: R.string.region_other_canada
    FlowRow(
        horizontalArrangement = Arrangement.spacedBy(14.dp),
        verticalArrangement = Arrangement.spacedBy(6.dp),
        itemVerticalAlignment = Alignment.CenterVertically,
        modifier = Modifier.padding(top = 6.dp),
    ) {
        Text(text = stringResource(R.string.canadian_region), style = MaterialTheme.typography.titleSmall)
        Box {
            QuietButton(onClick = { isOpen = true }, textStyle = MaterialTheme.typography.titleSmall) {
                Text(stringResource(name))
                Icon(
                    painter = painterResource(R.drawable.ic_open_list),
                    contentDescription = null,
                    modifier = Modifier.padding(start = 8.dp).size(20.dp),
                )
            }
            DropdownMenu(expanded = isOpen, onDismissRequest = { isOpen = false }) {
                Regions.forEach { (value, words) ->
                    DropdownMenuItem(
                        text = { Text(text = stringResource(words), style = MaterialTheme.typography.titleSmall) },
                        onClick = {
                            isOpen = false
                            onChoose(value)
                        },
                    )
                }
            }
        }
    }
}

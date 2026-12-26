package com.kidsgalaxy.manager.ui

import androidx.compose.foundation.background
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.WindowInsets
import androidx.compose.foundation.layout.WindowInsetsSides
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.heightIn
import androidx.compose.foundation.layout.only
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.safeDrawing
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.layout.widthIn
import androidx.compose.foundation.layout.windowInsetsPadding
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.foundation.verticalScroll
import androidx.compose.material3.ButtonDefaults
import androidx.compose.material3.Icon
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Text
import androidx.compose.material3.TextButton
import androidx.compose.runtime.Composable
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.graphics.Brush
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.platform.testTag
import androidx.compose.ui.res.painterResource
import androidx.compose.ui.res.stringResource
import androidx.compose.ui.semantics.heading
import androidx.compose.ui.semantics.semantics
import androidx.compose.ui.text.style.TextAlign
import androidx.compose.ui.unit.Dp
import androidx.compose.ui.unit.dp
import com.kidsgalaxy.look.GalaxyColors
import com.kidsgalaxy.look.GoldButton
import com.kidsgalaxy.look.QuietButton
import com.kidsgalaxy.look.TOUCH_TARGET
import com.kidsgalaxy.manager.ManagerUiState
import com.kidsgalaxy.manager.PlanetPhoto
import com.kidsgalaxy.manager.R
import com.kidsgalaxy.manager.data.PlanetDto

/** The light behind the planet that is chosen. */
private val Spotlight = Brush.radialGradient(listOf(Color(0xFF24347C), Color(0xFF0F1740)))

/** One planet, and what an adult can do with it. */
@Composable
internal fun ChosenPlanet(
    planet: PlanetDto,
    photo: PlanetPhoto?,
    portrait: Dp,
    state: ManagerUiState,
    onPrint: () -> Unit,
    onSave: () -> Unit,
    onRemove: () -> Unit,
) {
    val shape = stringResource(shapeName(planet.style))
    Column(modifier = Modifier.fillMaxWidth().testTag(ManagerTestTags.CHOSEN_PLANET)) {
        Box(
            contentAlignment = Alignment.Center,
            modifier =
                Modifier
                    .fillMaxWidth()
                    .height(portrait)
                    .clip(RoundedCornerShape(30.dp))
                    .background(Spotlight),
        ) {
            Portrait(photo)
        }
        Text(
            text = planet.name.ifBlank { shape },
            style = MaterialTheme.typography.headlineSmall,
            modifier = Modifier.padding(top = 14.dp).semantics { heading() },
        )
        if (planet.name.isNotBlank()) Hint(shape)
        Spacer(modifier = Modifier.height(14.dp))
        GoldButton(
            onClick = onPrint,
            enabled = state.preparingPrintId == null,
            minHeight = 58.dp,
            textStyle = MaterialTheme.typography.titleMedium,
            modifier = Modifier.fillMaxWidth(),
        ) {
            Icon(
                painter = painterResource(R.drawable.ic_printer),
                contentDescription = null,
                modifier = Modifier.padding(end = 12.dp).size(24.dp),
            )
            val isPreparing = state.preparingPrintId == planet.id
            Text(
                text = stringResource(if (isPreparing) R.string.print_preparing else R.string.print_card),
                textAlign = TextAlign.Center,
            )
        }
        Spacer(modifier = Modifier.height(12.dp))
        QuietButton(
            onClick = onSave,
            enabled = state.preparingStlIds.isEmpty() && state.stlSave == null,
            minHeight = 52.dp,
            textStyle = MaterialTheme.typography.titleSmall,
            modifier = Modifier.fillMaxWidth(),
        ) {
            val isPreparing = planet.id in state.preparingStlIds
            Text(
                text = stringResource(if (isPreparing) R.string.model_preparing else R.string.save_model),
                textAlign = TextAlign.Center,
            )
        }
        TextButton(
            onClick = onRemove,
            enabled = planet.id !in state.deletingIds,
            colors = ButtonDefaults.textButtonColors(contentColor = GalaxyColors.rose),
            modifier = Modifier.fillMaxWidth().padding(top = 6.dp).heightIn(min = TOUCH_TARGET),
        ) {
            Text(text = stringResource(R.string.remove_this_planet), style = MaterialTheme.typography.titleSmall)
        }
    }
}

/** Says what it does before it does it. */
@Composable
internal fun BeforeYouLeave(
    isErasing: Boolean,
    onErase: () -> Unit,
) {
    Column {
        PanelTitle(stringResource(R.string.before_you_leave))
        Hint(
            sentence = stringResource(R.string.before_you_leave_why),
            modifier = Modifier.padding(top = 4.dp, bottom = 14.dp),
        )
        QuietButton(
            onClick = onErase,
            enabled = !isErasing,
            minHeight = 52.dp,
            textStyle = MaterialTheme.typography.titleSmall,
            modifier = Modifier.fillMaxWidth(),
        ) {
            Text(text = stringResource(R.string.erase_names), textAlign = TextAlign.Center)
        }
    }
}

/** Where the right side has no room, the chosen planet has the screen to itself. */
@Composable
internal fun PlanetPage(
    layout: ManagerLayout,
    onBack: () -> Unit,
    planet: @Composable (portrait: Dp) -> Unit,
) {
    Column(
        modifier =
            Modifier
                .fillMaxSize()
                .verticalScroll(rememberScrollState())
                .windowInsetsPadding(
                    WindowInsets.safeDrawing.only(WindowInsetsSides.Vertical + WindowInsetsSides.End),
                ).padding(horizontal = layout.edge, vertical = 16.dp),
    ) {
        BackButton(onBack)
        Column(modifier = Modifier.padding(top = 12.dp, bottom = 80.dp).widthIn(max = 520.dp)) {
            planet(if (layout.isNarrow) 260.dp else 420.dp)
        }
    }
}

@Composable
internal fun BackButton(onBack: () -> Unit) {
    QuietButton(onClick = onBack, textStyle = MaterialTheme.typography.titleSmall) {
        Row(
            verticalAlignment = Alignment.CenterVertically,
            horizontalArrangement = Arrangement.spacedBy(8.dp),
        ) {
            Icon(
                painter = painterResource(R.drawable.ic_back),
                contentDescription = null,
                modifier = Modifier.size(22.dp),
            )
            Text(stringResource(R.string.back))
        }
    }
}

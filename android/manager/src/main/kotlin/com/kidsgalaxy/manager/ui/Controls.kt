package com.kidsgalaxy.manager.ui

import androidx.compose.foundation.background
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.BoxWithConstraints
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.ColumnScope
import androidx.compose.foundation.layout.ExperimentalLayoutApi
import androidx.compose.foundation.layout.FlowRow
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.WindowInsets
import androidx.compose.foundation.layout.WindowInsetsSides
import androidx.compose.foundation.layout.fillMaxHeight
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.heightIn
import androidx.compose.foundation.layout.only
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.safeDrawing
import androidx.compose.foundation.layout.width
import androidx.compose.foundation.layout.windowInsetsPadding
import androidx.compose.foundation.layout.wrapContentHeight
import androidx.compose.foundation.lazy.grid.GridItemSpan
import androidx.compose.foundation.lazy.grid.LazyGridScope
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.selection.selectable
import androidx.compose.foundation.selection.selectableGroup
import androidx.compose.foundation.selection.toggleable
import androidx.compose.foundation.shape.CircleShape
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.foundation.verticalScroll
import androidx.compose.material3.AlertDialog
import androidx.compose.material3.ButtonDefaults
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Switch
import androidx.compose.material3.SwitchDefaults
import androidx.compose.material3.Text
import androidx.compose.material3.TextButton
import androidx.compose.runtime.Composable
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.semantics.Role
import androidx.compose.ui.semantics.contentDescription
import androidx.compose.ui.semantics.heading
import androidx.compose.ui.semantics.semantics
import androidx.compose.ui.text.style.TextAlign
import androidx.compose.ui.unit.Dp
import androidx.compose.ui.unit.dp
import com.kidsgalaxy.look.GalaxyColors
import com.kidsgalaxy.look.TOUCH_TARGET

private val SwitchedOn = Color(0xFF3F97F2)
private val SwitchedOff = Color(0xFF47548A)

/** The name of what is on the screen. */
@Composable
internal fun ScreenTitle(
    layout: ManagerLayout,
    title: String,
    modifier: Modifier = Modifier,
) {
    val type = MaterialTheme.typography
    Text(
        text = title,
        style =
            when {
                layout.isNarrow -> type.headlineSmall
                layout.hasWideRail -> type.headlineLarge
                else -> type.headlineMedium
            },
        modifier = modifier.semantics { heading() },
    )
}

@Composable
internal fun PanelTitle(
    title: String,
    modifier: Modifier = Modifier,
) {
    Text(
        text = title,
        style = MaterialTheme.typography.titleLarge,
        modifier = modifier.semantics { heading() },
    )
}

/** One line that explains, in the quieter colour. */
@Composable
internal fun Hint(
    sentence: String,
    modifier: Modifier = Modifier,
) {
    Text(
        text = sentence,
        style = MaterialTheme.typography.bodyMedium,
        color = GalaxyColors.softText,
        modifier = modifier,
    )
}

/** A strip on the right that scrolls on its own. [content] gets the height it has without scrolling. */
@Composable
internal fun SidePanel(
    layout: ManagerLayout,
    content: @Composable ColumnScope.(Dp) -> Unit,
) {
    BoxWithConstraints(
        modifier =
            Modifier
                .background(GalaxyColors.side)
                .windowInsetsPadding(
                    WindowInsets.safeDrawing.only(WindowInsetsSides.End + WindowInsetsSides.Vertical),
                ).width(layout.sidePanel)
                .fillMaxHeight(),
    ) {
        val room = maxHeight
        Column(
            modifier =
                Modifier
                    .fillMaxWidth()
                    .verticalScroll(rememberScrollState())
                    .padding(horizontal = 26.dp, vertical = 26.dp),
        ) {
            content(room)
        }
    }
}

/** Something that is as wide as the whole grid. */
internal fun LazyGridScope.wholeRow(content: @Composable () -> Unit) {
    item(span = { GridItemSpan(maxLineSpan) }) { content() }
}

/** A few answers side by side, one of them chosen. */
@OptIn(ExperimentalLayoutApi::class)
@Composable
internal fun <Answer> Choice(
    question: String,
    answers: List<Pair<Answer, String>>,
    chosen: Answer,
    onChoose: (Answer) -> Unit,
    modifier: Modifier = Modifier,
) {
    FlowRow(
        modifier =
            modifier
                .clip(RoundedCornerShape(28.dp))
                .background(GalaxyColors.card)
                .padding(4.dp)
                .selectableGroup()
                .semantics { contentDescription = question },
    ) {
        answers.forEach { (answer, words) ->
            val isChosen = answer == chosen
            Text(
                text = words,
                style = MaterialTheme.typography.titleSmall,
                color = if (isChosen) GalaxyColors.onGold else GalaxyColors.softText,
                textAlign = TextAlign.Center,
                maxLines = 1,
                modifier =
                    Modifier
                        .clip(CircleShape)
                        .background(if (isChosen) GalaxyColors.gold else Color.Transparent)
                        .selectable(selected = isChosen, role = Role.RadioButton) { onChoose(answer) }
                        .heightIn(min = TOUCH_TARGET)
                        .wrapContentHeight()
                        .padding(horizontal = 16.dp),
            )
        }
    }
}

/** On or off, with one line that says what it does. The whole row can be pressed. */
@Composable
internal fun SwitchRow(
    title: String,
    sentence: String,
    isOn: Boolean,
    onChange: (Boolean) -> Unit,
) {
    Row(
        verticalAlignment = Alignment.CenterVertically,
        horizontalArrangement = Arrangement.spacedBy(14.dp),
        modifier =
            Modifier
                .fillMaxWidth()
                .toggleable(value = isOn, role = Role.Switch, onValueChange = onChange)
                .padding(vertical = 8.dp),
    ) {
        SettingWords(title, sentence, Modifier.weight(1f))
        Switch(
            checked = isOn,
            onCheckedChange = null,
            // With something in it, the knob has the same size on both sides.
            thumbContent = {},
            colors =
                SwitchDefaults.colors(
                    checkedThumbColor = Color.White,
                    checkedTrackColor = SwitchedOn,
                    checkedBorderColor = Color.Transparent,
                    uncheckedThumbColor = Color.White,
                    uncheckedTrackColor = SwitchedOff,
                    uncheckedBorderColor = Color.Transparent,
                ),
        )
    }
}

@Composable
internal fun SettingWords(
    title: String,
    sentence: String,
    modifier: Modifier = Modifier,
) {
    Column(modifier = modifier) {
        Text(text = title, style = MaterialTheme.typography.titleSmall)
        Text(text = sentence, style = MaterialTheme.typography.bodySmall, color = GalaxyColors.softText)
    }
}

/** Asks before something leaves for good. */
@Composable
internal fun QuestionDialog(
    title: String,
    sentence: String,
    yes: String,
    no: String,
    onYes: () -> Unit,
    onNo: () -> Unit,
) {
    AlertDialog(
        onDismissRequest = onNo,
        title = { Text(title) },
        text = { Text(sentence) },
        confirmButton = {
            TextButton(
                onClick = onYes,
                colors = ButtonDefaults.textButtonColors(contentColor = GalaxyColors.rose),
            ) {
                Text(yes)
            }
        },
        dismissButton = {
            TextButton(onClick = onNo) { Text(no) }
        },
    )
}

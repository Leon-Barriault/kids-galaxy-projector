package com.kidsgalaxy.ui

import androidx.compose.foundation.Image
import androidx.compose.foundation.background
import androidx.compose.foundation.border
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.layout.width
import androidx.compose.foundation.layout.widthIn
import androidx.compose.foundation.shape.CircleShape
import androidx.compose.material3.Icon
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.platform.testTag
import androidx.compose.ui.res.painterResource
import androidx.compose.ui.res.stringResource
import androidx.compose.ui.semantics.contentDescription
import androidx.compose.ui.semantics.selected
import androidx.compose.ui.semantics.semantics
import androidx.compose.ui.text.SpanStyle
import androidx.compose.ui.text.buildAnnotatedString
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.style.TextOverflow
import androidx.compose.ui.text.withStyle
import androidx.compose.ui.unit.Dp
import androidx.compose.ui.unit.TextUnit
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import com.kidsgalaxy.R
import com.kidsgalaxy.connection.UiLanguage
import com.kidsgalaxy.look.GalaxyColors
import com.kidsgalaxy.look.TOUCH_TARGET

internal enum class CreationStep(
    val label: Int,
) {
    SHAPE(R.string.step_style),
    PAINT(R.string.step_draw),
    FRIENDS(R.string.step_friends),
}

/** Where the child is, and what a grown-up can hold to change the galaxy or the language. */
@Composable
internal fun KidHeader(
    layout: KidLayout,
    step: CreationStep,
    language: UiLanguage,
    galaxyName: String,
    onAdultGate: () -> Unit,
) {
    Row(
        modifier =
            Modifier
                .fillMaxWidth()
                .height(layout.headerHeight)
                .padding(horizontal = layout.edge),
        verticalAlignment = Alignment.CenterVertically,
    ) {
        // The trail stands in the middle. On a phone it needs what the other two leave.
        val side = if (layout.isNarrow) Modifier else Modifier.weight(1f)
        Box(modifier = side) { GalaxyName(layout, galaxyName, onAdultGate) }
        Box(
            contentAlignment = Alignment.Center,
            modifier = if (layout.isNarrow) Modifier.weight(1f) else Modifier,
        ) {
            StepTrail(layout, step)
        }
        Box(modifier = side, contentAlignment = Alignment.CenterEnd) { Languages(layout, language, onAdultGate) }
    }
}

/** A phone shows only the planet. A screen reader says the name everywhere. */
@Composable
private fun GalaxyName(
    layout: KidLayout,
    name: String,
    onAdultGate: () -> Unit,
) {
    AdultHoldTarget(
        holdLabel = stringResource(R.string.adult_hold_galaxy, name),
        onGranted = onAdultGate,
        modifier = Modifier.widthIn(min = TOUCH_TARGET).testTag(KidTestTags.GALAXY_HOLD),
    ) {
        Row(
            verticalAlignment = Alignment.CenterVertically,
            horizontalArrangement = Arrangement.spacedBy(10.dp),
        ) {
            Image(
                painter = painterResource(R.drawable.ic_planet),
                contentDescription = null,
                modifier = Modifier.size(if (layout.isRoomy) 40.dp else 32.dp),
            )
            if (!layout.isNarrow) {
                Text(
                    text = name,
                    style = MaterialTheme.typography.titleLarge,
                    fontSize = if (layout.isRoomy) 22.sp else 18.sp,
                    maxLines = 1,
                    overflow = TextOverflow.Ellipsis,
                    modifier = Modifier.padding(end = 12.dp),
                )
            }
        }
    }
}

/** Both languages, and the one that is spoken now stands out. */
@Composable
private fun Languages(
    layout: KidLayout,
    language: UiLanguage,
    onAdultGate: () -> Unit,
) {
    val words =
        buildAnnotatedString {
            UiLanguage.entries.forEachIndexed { index, one ->
                if (index > 0) append(" / ")
                val color = if (one == language) GalaxyColors.text else GalaxyColors.softText.copy(alpha = 0.75f)
                val weight = if (one == language) FontWeight.ExtraBold else FontWeight.SemiBold
                withStyle(SpanStyle(color = color, fontWeight = weight)) { append(one.tag.uppercase()) }
            }
        }
    AdultHoldTarget(
        holdLabel = stringResource(R.string.adult_hold_language),
        onGranted = onAdultGate,
        modifier =
            Modifier
                .clip(CircleShape)
                .background(GalaxyColors.glass)
                .testTag(KidTestTags.LANGUAGE_HOLD),
    ) {
        Text(
            text = words,
            style = MaterialTheme.typography.labelLarge,
            fontSize = if (layout.isRoomy) 18.sp else 15.sp,
            modifier = Modifier.padding(horizontal = if (layout.isRoomy) 20.dp else 14.dp),
        )
    }
}

/** How large the trail is on a tablet that lies on the table, on one held upright, and on a phone. */
private class TrailSize(
    val mark: Dp,
    val words: TextUnit,
    val line: Dp,
    val gap: Dp,
)

private val KidLayout.trail: TrailSize
    get() =
        when {
            isRoomy && isSideBySide -> TrailSize(mark = 34.dp, words = 20.sp, line = 54.dp, gap = 11.dp)
            isRoomy -> TrailSize(mark = 30.dp, words = 17.sp, line = 20.dp, gap = 8.dp)
            else -> TrailSize(mark = 26.dp, words = 14.sp, line = 14.dp, gap = 6.dp)
        }

/** Three steps on a line: done, now, and still to come. */
@Composable
private fun StepTrail(
    layout: KidLayout,
    now: CreationStep,
) {
    val size = layout.trail
    Row(
        modifier = Modifier.testTag(KidTestTags.STEP_HEADER),
        verticalAlignment = Alignment.CenterVertically,
        horizontalArrangement = Arrangement.spacedBy(size.gap),
    ) {
        CreationStep.entries.forEach { step ->
            if (step.ordinal > 0) {
                Box(
                    modifier =
                        Modifier
                            .width(size.line)
                            .height(2.dp)
                            .background(if (step <= now) GalaxyColors.text else GalaxyColors.line.copy(alpha = 0.6f)),
                )
            }
            StepMark(size, step, now, hasWords = !layout.isNarrow || step == now)
        }
    }
}

@Composable
private fun StepMark(
    size: TrailSize,
    step: CreationStep,
    now: CreationStep,
    hasWords: Boolean,
) {
    val isNow = step == now
    val isDone = step < now
    val name = stringResource(step.label)
    Row(
        verticalAlignment = Alignment.CenterVertically,
        horizontalArrangement = Arrangement.spacedBy(size.gap),
        modifier =
            Modifier.semantics(mergeDescendants = true) {
                selected = isNow
                if (!hasWords) contentDescription = name
            },
    ) {
        Box(
            contentAlignment = Alignment.Center,
            modifier =
                Modifier
                    .size(size.mark)
                    .background(
                        when {
                            isNow -> GalaxyColors.gold
                            isDone -> GalaxyColors.text
                            else -> Color.Transparent
                        },
                        CircleShape,
                    ).then(
                        if (isNow || isDone) Modifier else Modifier.border(2.dp, GalaxyColors.line, CircleShape),
                    ),
        ) {
            if (isDone) {
                Icon(
                    painter = painterResource(R.drawable.ic_check),
                    contentDescription = null,
                    tint = GalaxyColors.night,
                    modifier = Modifier.size(size.mark * 0.65f),
                )
            } else {
                Text(
                    text = "${step.ordinal + 1}",
                    style = MaterialTheme.typography.titleMedium,
                    fontSize = size.words * 0.92f,
                    fontWeight = FontWeight.ExtraBold,
                    color = if (isNow) GalaxyColors.onGold else GalaxyColors.softText,
                )
            }
        }
        if (hasWords) {
            Text(
                text = name,
                style = MaterialTheme.typography.titleMedium,
                fontSize = size.words,
                maxLines = 1,
                overflow = TextOverflow.Ellipsis,
                color =
                    when {
                        isNow -> GalaxyColors.gold
                        isDone -> GalaxyColors.text
                        else -> GalaxyColors.softText
                    },
            )
        }
    }
}

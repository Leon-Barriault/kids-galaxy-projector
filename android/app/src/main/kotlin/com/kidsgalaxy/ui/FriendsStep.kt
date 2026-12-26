package com.kidsgalaxy.ui

import androidx.annotation.StringRes
import androidx.compose.foundation.Image
import androidx.compose.foundation.background
import androidx.compose.foundation.border
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.BoxWithConstraints
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxHeight
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.heightIn
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.layout.width
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.selection.toggleable
import androidx.compose.foundation.shape.CircleShape
import androidx.compose.foundation.verticalScroll
import androidx.compose.material3.Icon
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.platform.testTag
import androidx.compose.ui.res.painterResource
import androidx.compose.ui.res.stringResource
import androidx.compose.ui.semantics.Role
import androidx.compose.ui.semantics.semantics
import androidx.compose.ui.semantics.stateDescription
import androidx.compose.ui.text.style.TextAlign
import androidx.compose.ui.unit.Dp
import androidx.compose.ui.unit.dp
import com.kidsgalaxy.R
import com.kidsgalaxy.domain.model.PlanetCompanion
import com.kidsgalaxy.look.GalaxyColors
import com.kidsgalaxy.look.GoldButton
import com.kidsgalaxy.presentation.DrawingUiState

@Composable
internal fun FriendsStep(
    layout: KidLayout,
    state: DrawingUiState,
    onToggle: (PlanetCompanion) -> Unit,
    onBack: () -> Unit,
    onLaunch: () -> Unit,
) {
    val title =
        @Composable {
            StepTitle(
                layout = layout,
                title = stringResource(R.string.friends_title),
                sentence = stringResource(R.string.friends_body),
                isBesidePlanet = layout.isSideBySide,
            )
        }
    val steps =
        @Composable {
            StepButtons(
                layout = layout,
                back = stringResource(R.string.back_paint),
                onBack = onBack,
                backTag = KidTestTags.FRIENDS_BACK,
            ) {
                GoldButton(
                    onClick = onLaunch,
                    enabled = state.canLaunch,
                    minHeight = layout.button,
                    modifier = Modifier.weight(1f).testTag(KidTestTags.LAUNCH),
                ) {
                    Icon(
                        painter = painterResource(R.drawable.ic_rocket_launch),
                        contentDescription = null,
                        modifier = Modifier.size(32.dp),
                    )
                    Spacer(modifier = Modifier.width(14.dp))
                    Text(text = stringResource(R.string.launch))
                }
            }
        }

    if (layout.isSideBySide) {
        Row(modifier = Modifier.fillMaxSize().padding(end = layout.edge, bottom = layout.gap)) {
            PlanetWithFriends(state, Modifier.weight(1f).fillMaxHeight())
            Column(
                modifier = Modifier.width(layout.sidePanel).fillMaxHeight(),
                verticalArrangement = Arrangement.spacedBy(layout.gap, Alignment.CenterVertically),
            ) {
                Column(
                    modifier = Modifier.weight(1f, fill = false).verticalScroll(rememberScrollState()),
                    verticalArrangement = Arrangement.spacedBy(layout.gap),
                ) {
                    title()
                    FriendCards(layout, state.companions, onToggle, cardsPerRow = 2)
                }
                steps()
            }
        }
    } else {
        Column(
            modifier = Modifier.fillMaxSize().padding(horizontal = layout.edge).padding(bottom = layout.gap),
            verticalArrangement = Arrangement.spacedBy(layout.gap),
        ) {
            BoxWithConstraints(modifier = Modifier.weight(1f)) {
                val room = maxHeight
                Column(
                    modifier = Modifier.verticalScroll(rememberScrollState()).heightIn(min = room),
                    verticalArrangement = Arrangement.SpaceBetween,
                ) {
                    title()
                    PlanetWithFriends(
                        state = state,
                        modifier =
                            Modifier
                                .fillMaxWidth()
                                .height(layout.height * if (layout.isNarrow) 0.26f else 0.42f),
                    )
                    FriendCards(layout, state.companions, onToggle, cardsPerRow = if (layout.isNarrow) 2 else 4)
                }
            }
            steps()
        }
    }
}

private val FriendPicture.label: Int
    @StringRes
    get() =
        when (this) {
            FriendPicture.MOON -> R.string.friend_moon
            FriendPicture.STARS -> R.string.friend_stars
            FriendPicture.SATELLITE -> R.string.friend_satellite
            FriendPicture.ASTRONAUT -> R.string.friend_astronaut
        }

@Composable
private fun FriendCards(
    layout: KidLayout,
    chosen: Set<PlanetCompanion>,
    onToggle: (PlanetCompanion) -> Unit,
    cardsPerRow: Int,
) {
    val height =
        when {
            layout.isRoomy -> 172.dp
            layout.isNarrow -> 108.dp
            else -> 128.dp
        }
    Column(verticalArrangement = Arrangement.spacedBy(layout.gap)) {
        FriendPicture.entries.chunked(cardsPerRow).forEach { row ->
            Row(horizontalArrangement = Arrangement.spacedBy(layout.gap)) {
                row.forEach { friend ->
                    FriendCard(
                        layout = layout,
                        friend = friend,
                        isChosen = friend.friend in chosen,
                        onToggle = { onToggle(friend.friend) },
                        height = height,
                        modifier = Modifier.weight(1f),
                    )
                }
            }
        }
    }
}

@Composable
private fun FriendCard(
    layout: KidLayout,
    friend: FriendPicture,
    isChosen: Boolean,
    onToggle: () -> Unit,
    height: Dp,
    modifier: Modifier,
) {
    val shape = MaterialTheme.shapes.large
    val type = MaterialTheme.typography
    val answer = stringResource(if (isChosen) R.string.added else R.string.tap_to_add)
    Box(
        modifier =
            modifier
                .heightIn(min = height)
                .clip(shape)
                .background(if (isChosen) GalaxyColors.gold.copy(alpha = 0.20f) else GalaxyColors.glass)
                .border(
                    width = if (isChosen) 3.dp else 1.5.dp,
                    color = if (isChosen) GalaxyColors.gold else GalaxyColors.line.copy(alpha = 0.5f),
                    shape = shape,
                ).toggleable(value = isChosen, role = Role.Checkbox, onValueChange = { onToggle() })
                .semantics { stateDescription = answer },
    ) {
        Column(
            modifier = Modifier.align(Alignment.Center).padding(horizontal = 4.dp, vertical = 8.dp),
            horizontalAlignment = Alignment.CenterHorizontally,
        ) {
            Image(
                painter = painterResource(friend.picture),
                contentDescription = null,
                modifier = Modifier.size(height * 0.6f),
            )
            Text(
                text = stringResource(friend.label),
                style = if (layout.isRoomy) type.titleLarge else type.titleMedium,
                color = if (isChosen) GalaxyColors.lightGold else GalaxyColors.text,
                textAlign = TextAlign.Center,
            )
        }
        if (isChosen) CheckBadge(layout, Modifier.align(Alignment.TopEnd))
    }
}

@Composable
private fun CheckBadge(
    layout: KidLayout,
    modifier: Modifier,
) {
    val side = if (layout.isRoomy) 34.dp else 26.dp
    Box(
        contentAlignment = Alignment.Center,
        modifier =
            modifier
                .padding(if (layout.isRoomy) 12.dp else 8.dp)
                .size(side)
                .background(GalaxyColors.gold, CircleShape),
    ) {
        Icon(
            painter = painterResource(R.drawable.ic_check),
            contentDescription = null,
            tint = GalaxyColors.onGold,
            modifier = Modifier.size(side * 0.68f),
        )
    }
}

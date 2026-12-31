package com.kidsgalaxy.connection

import androidx.compose.runtime.Composable
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue

/** What an app says about the link between its tablet and the room. */
class TabletLink internal constructor(
    /** The room refused the card of this tablet. */
    val onRefused: () -> Unit,
    /** An adult links this tablet with a new code, to this room or to another one. */
    val onLinkAgain: () -> Unit,
)

private enum class LinkState {
    LINKED,
    MISSING,
    REFUSED,
    OTHER_ROOM,
    CHANGING,
}

/**
 * Shows [app] on a tablet that is linked to a room, and the way to link it on every other tablet.
 *
 * A link can end while nobody looks: an adult removes the tablet, its card gets too old, or the room
 * is erased. The tablet asks with [check] when it starts, and the app says when it is refused later.
 */
@Composable
fun LinkedTablet(
    expectedRole: String,
    hasCard: Boolean,
    baseUrl: String,
    check: suspend () -> LinkCheck,
    onLinked: () -> Unit,
    scanner: @Composable (onCancel: () -> Unit, onCode: (String) -> Unit) -> Unit = { onCancel, onCode ->
        QrScanPane(onCancel, onCode)
    },
    app: @Composable (TabletLink) -> Unit,
) {
    var state by remember { mutableStateOf(if (hasCard) LinkState.LINKED else LinkState.MISSING) }
    val link =
        remember {
            TabletLink(
                onRefused = { state = LinkState.REFUSED },
                onLinkAgain = { state = LinkState.CHANGING },
            )
        }
    LaunchedEffect(baseUrl) {
        if (!hasCard) return@LaunchedEffect
        when (check()) {
            LinkCheck.REFUSED -> state = LinkState.REFUSED
            LinkCheck.OTHER_ROOM -> state = LinkState.OTHER_ROOM
            LinkCheck.FINE, LinkCheck.NO_ANSWER -> Unit
        }
    }
    if (state == LinkState.LINKED) {
        app(link)
    } else {
        TabletEnrollmentFlow(
            expectedRole = expectedRole,
            removed = state == LinkState.REFUSED,
            otherRoom = state == LinkState.OTHER_ROOM,
            onKeep =
                if (state == LinkState.CHANGING || state == LinkState.OTHER_ROOM) {
                    { state = LinkState.LINKED }
                } else {
                    null
                },
            onLinked = onLinked,
            scanner = scanner,
        )
    }
}

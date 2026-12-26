package com.kidsgalaxy.look

import androidx.compose.foundation.Image
import androidx.compose.foundation.background
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.runtime.Composable
import androidx.compose.ui.Modifier
import androidx.compose.ui.layout.ContentScale
import androidx.compose.ui.res.painterResource

/** The sky of the wall shines this much here, so that every word on it can be read. */
internal const val SKY_STRENGTH = 0.75f

/** The Milky Way of the wall, behind everything on a tablet. */
@Composable
fun GalaxySky(modifier: Modifier = Modifier) {
    Box(modifier = modifier.fillMaxSize().background(GalaxyColors.night)) {
        Image(
            painter = painterResource(R.drawable.look_sky),
            contentDescription = null,
            contentScale = ContentScale.Crop,
            alpha = SKY_STRENGTH,
            modifier = Modifier.matchParentSize(),
        )
    }
}

package com.kidsgalaxy.manager

import org.junit.Assert.assertEquals
import org.junit.Assert.assertNull
import org.junit.Test
import org.junit.runner.RunWith
import org.robolectric.RobolectricTestRunner
import org.robolectric.annotation.GraphicsMode

/** The pictures of these planets come from the real wall. */
@RunWith(RobolectricTestRunner::class)
@GraphicsMode(GraphicsMode.Mode.NATIVE)
class PlanetPhotoTest {
    private fun reachOf(planet: String): Float = checkNotNull(readPlanetPhoto(testFile("planets/$planet.webp"))).reach

    @Test
    fun `a ring reaches further than a planet and a moon further than a ring`() {
        assertEquals(0.57f, reachOf("pois-pois"), 0.03f)
        assertEquals(0.62f, reachOf("saturne-a-leo"), 0.03f)
        assertEquals(0.93f, reachOf("coeurs-de-mia"), 0.03f)
    }

    @Test
    fun `an answer that is no picture gives nothing`() {
        assertNull(readPlanetPhoto("{}".encodeToByteArray()))
    }
}

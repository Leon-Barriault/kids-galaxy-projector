package com.kidsgalaxy.connection

import org.junit.Assert.assertEquals
import org.junit.Assert.assertNull
import org.junit.Test

class GalaxyRediscoveryTest {
    private val current = GalaxyTarget("Playroom", "https://192.168.0.52:8443/")

    @Test
    fun `keeps the same room when the hostname advertisement appears`() {
        val discovered =
            listOf(
                GalaxyTarget("Other", "https://kids-galaxy.local:8443/"),
                GalaxyTarget("Playroom", "https://kids-galaxy.local:8443/"),
            )

        assertEquals(
            GalaxyTarget("Playroom", "https://kids-galaxy.local:8443/"),
            GalaxyRediscovery.matchingTarget(current, discovered),
        )
    }

    @Test
    fun `uses the only nearby galaxy when the saved address is gone`() {
        val only = GalaxyTarget("Kids Galaxy", "https://kids-galaxy.local:8443/")

        assertEquals(only, GalaxyRediscovery.matchingTarget(current, listOf(only)))
    }

    @Test
    fun `does not jump to a different classroom when several rooms answer`() {
        val discovered =
            listOf(
                GalaxyTarget("Room A", "https://kids-galaxy.local:8443/"),
                GalaxyTarget("Room B", "https://galaxy.local:8443/"),
            )

        assertNull(GalaxyRediscovery.matchingTarget(current, discovered))
    }
}

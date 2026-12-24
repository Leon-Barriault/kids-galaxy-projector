package com.kidsgalaxy.connection

import org.junit.Assert.assertEquals
import org.junit.Assert.assertNull
import org.junit.Test

class DiscoveredGalaxyParserTest {
    @Test
    fun `prefers the advertised room hostname over the resolved address`() {
        val parsed =
            DiscoveredGalaxyParser.parse(
                announcement(
                    advertisedHost = "kids-galaxy.local",
                    resolvedAddress = "192.168.0.77",
                ),
            )

        assertEquals("https://kids-galaxy.local:8443/", parsed?.target?.baseUrl)
        assertEquals(GalaxyHostBinding("kids-galaxy.local", "192.168.0.77"), parsed?.binding)
    }

    @Test
    fun `accepts the short galaxy alias`() {
        val parsed =
            DiscoveredGalaxyParser.parse(
                announcement(
                    advertisedHost = "galaxy.local",
                    resolvedAddress = "10.0.0.8",
                ),
            )

        assertEquals("https://galaxy.local:8443/", parsed?.target?.baseUrl)
    }

    @Test
    fun `rejects a discovered host that is not a room name`() {
        val parsed =
            DiscoveredGalaxyParser.parse(
                announcement(
                    advertisedHost = "evil.example",
                    resolvedAddress = "192.168.0.77",
                ),
            )

        assertNull(parsed)
    }

    @Test
    fun `falls back to a literal address when no hostname is advertised`() {
        val parsed =
            DiscoveredGalaxyParser.parse(
                announcement(
                    advertisedHost = null,
                    resolvedAddress = "192.168.4.9",
                ),
            )

        assertEquals("https://192.168.4.9:8443/", parsed?.target?.baseUrl)
        assertNull(parsed?.binding)
    }

    @Test
    fun `ignores announcements that are not a Kids Galaxy service`() {
        val parsed =
            DiscoveredGalaxyParser.parse(
                announcement(serviceMarker = "printer"),
            )

        assertNull(parsed)
    }

    private fun announcement(
        serviceMarker: String? = DiscoveredGalaxyParser.SERVICE_MARKER,
        advertisedHost: String? = "kids-galaxy.local",
        resolvedAddress: String? = "192.168.0.52",
    ): DiscoveryAnnouncement =
        DiscoveryAnnouncement(
            serviceMarker = serviceMarker,
            name = "Playroom",
            scheme = "https",
            advertisedHost = advertisedHost,
            resolvedAddress = resolvedAddress,
            port = 8443,
            fallbackScheme = "https",
            fallbackName = "Kids Galaxy",
        )
}

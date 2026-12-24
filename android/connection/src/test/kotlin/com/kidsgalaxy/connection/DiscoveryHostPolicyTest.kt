package com.kidsgalaxy.connection

import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertNull
import org.junit.Assert.assertTrue
import org.junit.Test

class DiscoveryHostPolicyTest {
    @Test
    fun `accepts the room local names`() {
        assertTrue(DiscoveryHostPolicy.isAllowedName("kids-galaxy.local"))
        assertTrue(DiscoveryHostPolicy.isAllowedName("galaxy.local."))
        assertEquals(
            "kids-galaxy.local",
            DiscoveryHostPolicy.acceptedConnectHost("Kids-Galaxy.local", "10.0.0.4"),
        )
    }

    @Test
    fun `rejects a public hostname even when an address is present`() {
        assertFalse(DiscoveryHostPolicy.isAllowedName("evil.example"))
        assertNull(DiscoveryHostPolicy.acceptedConnectHost("evil.example", "10.0.0.4"))
    }

    @Test
    fun `literal addresses remain a fallback for older advertisements`() {
        assertTrue(DiscoveryHostPolicy.isLiteralAddress("192.168.0.52"))
        assertEquals(
            "192.168.0.52",
            DiscoveryHostPolicy.acceptedConnectHost(null, "192.168.0.52"),
        )
    }
}

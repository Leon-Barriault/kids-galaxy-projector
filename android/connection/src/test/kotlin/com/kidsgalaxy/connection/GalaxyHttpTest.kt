package com.kidsgalaxy.connection

import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertTrue
import org.junit.Test

class GalaxyHttpTest {
    @Test
    fun `normalized base URL always ends with a single slash`() {
        assertEquals("http://10.0.2.2:8000/", GalaxyHttp.normalizedBaseUrl("http://10.0.2.2:8000"))
        assertEquals("http://10.0.2.2:8000/", GalaxyHttp.normalizedBaseUrl("http://10.0.2.2:8000/"))
        assertEquals("https://10.42.0.1:8443/", GalaxyHttp.normalizedBaseUrl("https://10.42.0.1:8443///"))
    }

    @Test
    fun `kid defaults keep write timeout and connection retry`() {
        val config =
            GalaxyHttpConfig(
                useMutualTls = false,
                clientCertificateAsset = "client.p12",
                certificatePassword = "lab",
                enableDebugLogging = true,
                readTimeoutSeconds = 20,
                writeTimeoutSeconds = 20,
                retryOnConnectionFailure = true,
            )

        assertEquals(8, config.connectTimeoutSeconds)
        assertEquals(20, config.readTimeoutSeconds)
        assertEquals(20L, config.writeTimeoutSeconds)
        assertTrue(config.retryOnConnectionFailure)
        assertEquals("client.p12", config.clientCertificateAsset)
    }

    @Test
    fun `manager export timeouts stay independent of the default client`() {
        val gallery =
            GalaxyHttpConfig(
                useMutualTls = true,
                clientCertificateAsset = "manager.p12",
                certificatePassword = "lab",
                enableDebugLogging = false,
                readTimeoutSeconds = 15,
            )
        val stl = gallery.copy(readTimeoutSeconds = 300)

        assertEquals(15, gallery.readTimeoutSeconds)
        assertEquals(300, stl.readTimeoutSeconds)
        assertEquals(null, gallery.writeTimeoutSeconds)
        assertFalse(gallery.retryOnConnectionFailure)
        assertEquals("manager.p12", gallery.clientCertificateAsset)
    }
}

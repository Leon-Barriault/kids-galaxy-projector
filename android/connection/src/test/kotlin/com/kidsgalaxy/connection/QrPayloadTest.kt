package com.kidsgalaxy.connection

import org.junit.Assert.assertEquals
import org.junit.Assert.assertNull
import org.junit.Test

class QrPayloadTest {
    @Test
    fun parseValidPayload() {
        val fingerprint = "ab".repeat(32)
        val parsed = QrPayload.parse("KG1|kids-galaxy.local|8443|$fingerprint|kid|token-value-123456")
        requireNotNull(parsed)
        assertEquals("kid", parsed.role)
        assertEquals("https://kids-galaxy.local:8443/", parsed.baseUrl())
    }

    @Test
    fun rejectForeignCodes() {
        assertNull(QrPayload.parse("https://example"))
        assertNull(QrPayload.parse("KG1|host|8443|short|kid|token-value-123456"))
    }
}

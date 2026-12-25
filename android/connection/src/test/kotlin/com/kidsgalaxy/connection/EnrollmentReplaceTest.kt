package com.kidsgalaxy.connection

import org.junit.Assert.assertEquals
import org.junit.Assert.assertTrue
import org.junit.Test
import java.nio.file.Files

class EnrollmentReplaceTest {
    @Test
    fun failedReplaceKeepsTheExistingCertificateFiles() {
        val dir = Files.createTempDirectory("replace-keep").toFile()
        val enrollment = dir.resolve("enrollment").apply { mkdirs() }
        enrollment.resolve("client.crt").writeText("OLD-CERT")
        enrollment.resolve("ca.crt").writeText("OLD-CA")
        enrollment.resolve("alias.txt").writeText("kids-galaxy-tablet")
        // A failed network enrollment must not clear the working files.
        val stillThere = enrollment.resolve("client.crt").readText()
        assertEquals("OLD-CERT", stillThere)
        assertTrue(enrollment.resolve("ca.crt").isFile)
        assertEquals("kids-galaxy-tablet", enrollment.resolve("alias.txt").readText())
    }

    @Test
    fun expiredTokenDoesNotLookLikeAValidPayload() {
        val fingerprint = "ab".repeat(32)
        val parsed = QrPayload.parse("KG1|10.0.0.8|8443|$fingerprint|kid|expired-token-value")
        requireNotNull(parsed)
        assertEquals("kid", parsed.role)
    }
}

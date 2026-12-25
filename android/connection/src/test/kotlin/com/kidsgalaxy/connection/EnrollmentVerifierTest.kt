package com.kidsgalaxy.connection

import org.junit.Assert.assertTrue
import org.junit.Assert.fail
import org.junit.Test
import java.io.File
import java.nio.file.Files
import java.security.KeyPairGenerator
import java.security.cert.CertificateFactory
import java.security.cert.X509Certificate
import java.security.spec.ECGenParameterSpec

class EnrollmentVerifierTest {
    @Test
    fun acceptsMatchingCaRoleAndPublicKey() {
        val dir = Files.createTempDirectory("enroll-ok").toFile()
        val issued = IssuedTablet.write(dir, "kid")
        EnrollmentVerifier.verify(
            certificatePem = issued.certificatePem,
            caPem = issued.caPem,
            expectedFingerprint = PinnedTls.sha256(issued.ca.encoded),
            expectedRole = "kid",
            expectedPublicKey = issued.publicKey,
        )
    }

    @Test
    fun rejectsWrongFingerprintOrRole() {
        val dir = Files.createTempDirectory("enroll-bad").toFile()
        val issued = IssuedTablet.write(dir, "kid")
        try {
            EnrollmentVerifier.verify(
                certificatePem = issued.certificatePem,
                caPem = issued.caPem,
                expectedFingerprint = "00".repeat(32),
                expectedRole = "kid",
                expectedPublicKey = issued.publicKey,
            )
            fail("A mismatched CA fingerprint must be rejected.")
        } catch (error: EnrollmentException) {
            assertTrue(error.failure == EnrollmentFailure.SERVER)
        }
        try {
            EnrollmentVerifier.verify(
                certificatePem = issued.certificatePem,
                caPem = issued.caPem,
                expectedFingerprint = PinnedTls.sha256(issued.ca.encoded),
                expectedRole = "manager",
                expectedPublicKey = issued.publicKey,
            )
            fail("A mismatched role must be rejected.")
        } catch (error: EnrollmentException) {
            assertTrue(error.failure == EnrollmentFailure.WRONG_ROLE)
        }
    }
}

private data class IssuedTablet(
    val certificatePem: String,
    val caPem: String,
    val ca: X509Certificate,
    val publicKey: java.security.PublicKey,
) {
    companion object {
        fun write(
            dir: File,
            role: String,
        ): IssuedTablet {
            val generator = KeyPairGenerator.getInstance("EC")
            generator.initialize(ECGenParameterSpec("secp256r1"))
            val pair = generator.generateKeyPair()
            File(dir, "tablet.csr").writeText(CsrFactory.create(pair.private, pair.public))
            run(dir, "openssl", "genrsa", "-out", "ca.key", "2048")
            run(
                dir,
                "openssl",
                "req",
                "-x509",
                "-new",
                "-key",
                "ca.key",
                "-sha256",
                "-days",
                "2",
                "-out",
                "ca.crt",
                "-subj",
                "/CN=KidsGalaxy-CA",
                "-addext",
                "basicConstraints=critical,CA:TRUE",
            )
            File(dir, "client.ext").writeText(
                "basicConstraints=critical,CA:FALSE\n" +
                    "extendedKeyUsage=clientAuth\n",
            )
            run(
                dir,
                "openssl",
                "x509",
                "-req",
                "-in",
                "tablet.csr",
                "-CA",
                "ca.crt",
                "-CAkey",
                "ca.key",
                "-CAcreateserial",
                "-out",
                "tablet.crt",
                "-days",
                "2",
                "-sha256",
                "-extfile",
                "client.ext",
                "-subj",
                "/O=Kids Galaxy/OU=$role/CN=tablet-test",
            )
            val caPem = File(dir, "ca.crt").readText()
            val certificatePem = File(dir, "tablet.crt").readText()
            val ca =
                CertificateFactory
                    .getInstance("X.509")
                    .generateCertificate(File(dir, "ca.crt").inputStream()) as X509Certificate
            return IssuedTablet(certificatePem, caPem, ca, pair.public)
        }

        private fun run(
            dir: File,
            vararg command: String,
        ) {
            val process =
                ProcessBuilder(*command)
                    .directory(dir)
                    .redirectErrorStream(true)
                    .start()
            val output = process.inputStream.bufferedReader().readText()
            check(process.waitFor() == 0) { output }
        }
    }
}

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

    @Test
    fun rejectsExpiredCaOrTabletCertificate() {
        val dir = Files.createTempDirectory("enroll-expired").toFile()
        val issued = IssuedTablet.write(dir, "kid", expired = true)
        try {
            EnrollmentVerifier.verify(
                certificatePem = issued.certificatePem,
                caPem = issued.caPem,
                expectedFingerprint = PinnedTls.sha256(issued.ca.encoded),
                expectedRole = "kid",
                expectedPublicKey = issued.publicKey,
            )
            fail("An expired room certificate must be rejected.")
        } catch (error: EnrollmentException) {
            assertTrue(error.failure == EnrollmentFailure.EXPIRED)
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
            expired: Boolean = false,
        ): IssuedTablet {
            val generator = KeyPairGenerator.getInstance("EC")
            generator.initialize(ECGenParameterSpec("secp256r1"))
            val pair = generator.generateKeyPair()
            File(dir, "tablet.csr").writeText(CsrFactory.create(pair.private, pair.public))
            run(dir, "openssl", "genrsa", "-out", "ca.key", "2048")
            if (expired) {
                writeExpiredCaAndTablet(dir, role)
            } else {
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
            }
            val caPem = File(dir, "ca.crt").readText()
            val certificatePem = File(dir, "tablet.crt").readText()
            val ca =
                CertificateFactory
                    .getInstance("X.509")
                    .generateCertificate(File(dir, "ca.crt").inputStream()) as X509Certificate
            return IssuedTablet(certificatePem, caPem, ca, pair.public)
        }

        private fun writeExpiredCaAndTablet(
            dir: File,
            role: String,
        ) {
            File(dir, "ca-db").mkdirs()
            File(dir, "ca-db/index.txt").writeText("")
            File(dir, "ca-db/index.txt.attr").writeText("unique_subject = no\n")
            File(dir, "ca-db/serial").writeText("1000\n")
            File(dir, "ca-db/openssl.cnf").writeText(
                """
                [ ca ]
                default_ca = room_ca
                [ room_ca ]
                dir = ${dir.absolutePath}/ca-db
                database = ${'$'}dir/index.txt
                new_certs_dir = ${'$'}dir
                certificate = ${dir.absolutePath}/ca.crt
                private_key = ${dir.absolutePath}/ca.key
                serial = ${'$'}dir/serial
                default_md = sha256
                policy = room_policy
                unique_subject = no
                copy_extensions = copy
                [ room_policy ]
                commonName = supplied
                organizationalUnitName = optional
                organizationName = optional
                """.trimIndent() + "\n",
            )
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
            // Re-issue the CA and tablet cards with a window that has already closed.
            run(dir, "openssl", "genrsa", "-out", "expired-ca.key", "2048")
            run(
                dir,
                "openssl",
                "req",
                "-new",
                "-key",
                "ca.key",
                "-out",
                "ca.csr",
                "-subj",
                "/CN=KidsGalaxy-CA",
            )
            File(dir, "ca.ext").writeText("basicConstraints=critical,CA:TRUE\n")
            File(dir, "ca-db/openssl.cnf").writeText(
                File(dir, "ca-db/openssl.cnf")
                    .readText()
                    .replace("${dir.absolutePath}/ca.crt", "${dir.absolutePath}/issuer.crt")
                    .replace("${dir.absolutePath}/ca.key", "${dir.absolutePath}/expired-ca.key"),
            )
            run(
                dir,
                "openssl",
                "req",
                "-x509",
                "-new",
                "-key",
                "expired-ca.key",
                "-sha256",
                "-days",
                "2",
                "-out",
                "issuer.crt",
                "-subj",
                "/CN=KidsGalaxy-Issuer",
            )
            run(
                dir,
                "openssl",
                "ca",
                "-batch",
                "-config",
                "ca-db/openssl.cnf",
                "-in",
                "ca.csr",
                "-out",
                "ca.crt",
                "-startdate",
                "200101000000Z",
                "-enddate",
                "200102000000Z",
                "-extfile",
                "ca.ext",
                "-notext",
            )
            File(dir, "client.ext").writeText(
                "basicConstraints=critical,CA:FALSE\n" +
                    "extendedKeyUsage=clientAuth\n",
            )
            File(dir, "ca-db/openssl.cnf").writeText(
                File(dir, "ca-db/openssl.cnf")
                    .readText()
                    .replace("${dir.absolutePath}/issuer.crt", "${dir.absolutePath}/ca.crt")
                    .replace("${dir.absolutePath}/expired-ca.key", "${dir.absolutePath}/ca.key"),
            )
            run(
                dir,
                "openssl",
                "ca",
                "-batch",
                "-config",
                "ca-db/openssl.cnf",
                "-in",
                "tablet.csr",
                "-out",
                "tablet.crt",
                "-startdate",
                "200101000000Z",
                "-enddate",
                "200102000000Z",
                "-extfile",
                "client.ext",
                "-subj",
                "/O=Kids Galaxy/OU=$role/CN=tablet-test",
                "-notext",
            )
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

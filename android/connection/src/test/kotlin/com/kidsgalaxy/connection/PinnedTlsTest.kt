package com.kidsgalaxy.connection

import org.junit.Assert.assertTrue
import org.junit.Assert.fail
import org.junit.Test
import java.io.File
import java.nio.file.Files
import java.security.cert.CertificateException
import java.security.cert.CertificateFactory
import java.security.cert.X509Certificate

class PinnedTlsTest {
    @Test
    fun acceptsPinnedCaAndServerAuthLeaf() {
        val dir = Files.createTempDirectory("pin-ok").toFile()
        val pki = TestPki.write(dir, leafAsCa = false)
        val chain = arrayOf(pki.server, pki.ca)
        PinnedTls
            .PinningTrustManager(PinnedTls.sha256(pki.ca.encoded))
            .checkServerTrusted(chain, "ECDHE_RSA")
    }

    @Test
    fun rejectsChainSignedByLeafPkcs12Certificate() {
        val dir = Files.createTempDirectory("pin-leaf").toFile()
        val pki = TestPki.write(dir, leafAsCa = true)
        val chain = arrayOf(pki.server, pki.leafCa)
        try {
            PinnedTls
                .PinningTrustManager(PinnedTls.sha256(pki.leafCa.encoded))
                .checkServerTrusted(chain, "ECDHE_RSA")
            fail("A leaf certificate must not become a trust anchor.")
        } catch (error: CertificateException) {
            assertTrue(error.message!!.contains("not a CA") || error.message!!.isNotBlank())
        }
    }
}

private data class TestPki(
    val ca: X509Certificate,
    val server: X509Certificate,
    val leafCa: X509Certificate,
) {
    companion object {
        fun write(
            dir: File,
            leafAsCa: Boolean,
        ): TestPki {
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
            run(dir, "openssl", "genrsa", "-out", "server.key", "2048")
            run(
                dir,
                "openssl",
                "req",
                "-new",
                "-key",
                "server.key",
                "-out",
                "server.csr",
                "-subj",
                "/CN=kids-galaxy.local",
            )
            File(dir, "server.ext").writeText(
                "basicConstraints=critical,CA:FALSE\n" +
                    "extendedKeyUsage=serverAuth\n" +
                    "subjectAltName=DNS:kids-galaxy.local\n",
            )
            val issuerCert = if (leafAsCa) "leaf-ca.crt" else "ca.crt"
            val issuerKey = if (leafAsCa) "leaf-ca.key" else "ca.key"
            if (leafAsCa) {
                run(dir, "openssl", "genrsa", "-out", "leaf-ca.key", "2048")
                run(
                    dir,
                    "openssl",
                    "req",
                    "-new",
                    "-key",
                    "leaf-ca.key",
                    "-out",
                    "leaf-ca.csr",
                    "-subj",
                    "/CN=tablet-leaf",
                )
                File(dir, "leaf.ext").writeText(
                    "basicConstraints=critical,CA:FALSE\n" +
                        "extendedKeyUsage=clientAuth\n",
                )
                run(
                    dir,
                    "openssl",
                    "x509",
                    "-req",
                    "-in",
                    "leaf-ca.csr",
                    "-CA",
                    "ca.crt",
                    "-CAkey",
                    "ca.key",
                    "-CAcreateserial",
                    "-out",
                    "leaf-ca.crt",
                    "-days",
                    "2",
                    "-sha256",
                    "-extfile",
                    "leaf.ext",
                )
            }
            run(
                dir,
                "openssl",
                "x509",
                "-req",
                "-in",
                "server.csr",
                "-CA",
                issuerCert,
                "-CAkey",
                issuerKey,
                "-CAcreateserial",
                "-out",
                "server.crt",
                "-days",
                "2",
                "-sha256",
                "-extfile",
                "server.ext",
            )
            return TestPki(
                ca = load(File(dir, "ca.crt")),
                server = load(File(dir, "server.crt")),
                leafCa = if (leafAsCa) load(File(dir, "leaf-ca.crt")) else load(File(dir, "ca.crt")),
            )
        }

        private fun load(file: File): X509Certificate =
            CertificateFactory
                .getInstance("X.509")
                .generateCertificate(file.inputStream()) as X509Certificate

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

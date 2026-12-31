package com.kidsgalaxy.connection

import com.sun.net.httpserver.HttpsConfigurator
import com.sun.net.httpserver.HttpsServer
import okhttp3.OkHttpClient
import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertTrue
import org.junit.Test
import java.io.File
import java.net.InetSocketAddress
import java.nio.file.Files
import java.security.KeyPair
import java.security.KeyPairGenerator
import java.security.KeyStore
import java.security.MessageDigest
import java.security.PrivateKey
import java.security.PublicKey
import java.security.SecureRandom
import java.security.cert.CertificateFactory
import java.security.cert.X509Certificate
import java.security.spec.ECGenParameterSpec
import javax.net.ssl.KeyManagerFactory
import javax.net.ssl.SSLContext
import javax.net.ssl.TrustManager
import javax.net.ssl.X509TrustManager

class EnrollmentReplaceTest {
    @Test
    fun firstReplaceThenFailedSecondReplaceKeepsTheActiveAlias() {
        val fixture = ReplaceFixture()
        fixture.enroll(replace = false, succeed = true)
        assertEquals(TabletKeyStore.ALIAS, fixture.store.activeAlias())
        fixture.enroll(replace = true, succeed = true)
        assertEquals(TabletKeyStore.STAGING_ALIAS, fixture.store.activeAlias())
        assertTrue(fixture.keys.has(TabletKeyStore.STAGING_ALIAS))
        assertFalse(fixture.keys.has(TabletKeyStore.ALIAS))

        val activeBefore = fixture.store.activeAlias()
        val certBefore = fixture.store.clientCertFile().readText()
        fixture.enroll(replace = true, succeed = false)
        assertEquals(activeBefore, fixture.store.activeAlias())
        assertEquals(certBefore, fixture.store.clientCertFile().readText())
        assertTrue(fixture.keys.has(TabletKeyStore.STAGING_ALIAS))
        assertFalse(fixture.keys.has(TabletKeyStore.ALIAS))
    }

    @Test
    fun secondSuccessfulReplaceTogglesBackToThePrimaryAlias() {
        val fixture = ReplaceFixture()
        fixture.enroll(replace = false, succeed = true)
        fixture.enroll(replace = true, succeed = true)
        fixture.enroll(replace = true, succeed = true)
        assertEquals(TabletKeyStore.ALIAS, fixture.store.activeAlias())
        assertTrue(fixture.keys.has(TabletKeyStore.ALIAS))
        assertFalse(fixture.keys.has(TabletKeyStore.STAGING_ALIAS))
    }
}

internal class MemoryKeys : TabletIdentityStore {
    private val pairs = mutableMapOf<String, KeyPair>()

    override fun generate(alias: String): Pair<PrivateKey, PublicKey> {
        val generator = KeyPairGenerator.getInstance("EC")
        generator.initialize(ECGenParameterSpec("secp256r1"))
        val pair = generator.generateKeyPair()
        pairs[alias] = pair
        return pair.private to pair.public
    }

    override fun delete(alias: String) {
        pairs.remove(alias)
    }

    fun has(alias: String): Boolean = pairs.containsKey(alias)
}

private class ReplaceFixture {
    val dir: File = Files.createTempDirectory("enroll-replace").toFile()
    val store = EnrollmentStore.forDirectory(dir.resolve("enrollment"))
    val keys = MemoryKeys()
    private val ca = TestCa(dir)

    fun enroll(
        replace: Boolean,
        succeed: Boolean,
    ) {
        val server = startHttpsServer()
        server.createContext("/api/enroll") { exchange ->
            val body = exchange.requestBody.readBytes().decodeToString()
            val csr = EnrollmentClient.jsonField(body, "csr")
            if (!succeed) {
                exchange.sendResponseHeaders(403, -1)
                exchange.close()
                return@createContext
            }
            val issued = ca.issue(csr, "kid")
            val payload =
                (
                    "{" +
                        "\"certificate\":${EnrollmentClient.jsonString(issued)}," +
                        "\"ca_certificate\":${EnrollmentClient.jsonString(ca.pem)}," +
                        "\"enrollment_ca_certificate\":${EnrollmentClient.jsonString(ca.pem)}" +
                        "}"
                ).toByteArray()
            exchange.sendResponseHeaders(200, payload.size.toLong())
            exchange.responseBody.use { it.write(payload) }
        }
        server.start()
        try {
            val payload =
                QrPayload(
                    host = "127.0.0.1",
                    port = server.address.port,
                    caFingerprint = ca.fingerprint,
                    role = "kid",
                    token = "token-value-123456",
                )
            val client =
                EnrollmentClient(
                    store = store,
                    keys = keys,
                    clientFactory = { trustAllClient() },
                    persistTarget = {},
                )
            try {
                client.enroll(payload, expectedRole = "kid", replaceExisting = replace)
                if (!succeed) {
                    throw AssertionError("failed replace must throw")
                }
            } catch (error: EnrollmentException) {
                if (succeed) {
                    throw error
                }
            }
        } finally {
            server.stop(0)
        }
    }

    private fun startHttpsServer(): HttpsServer {
        val serverCert = dir.resolve("server")
        serverCert.mkdirs()
        ca.runIn(
            serverCert,
            "openssl",
            "req",
            "-x509",
            "-newkey",
            "rsa:2048",
            "-keyout",
            "server.key",
            "-out",
            "server.crt",
            "-days",
            "2",
            "-nodes",
            "-subj",
            "/CN=localhost",
        )
        ca.runIn(
            serverCert,
            "openssl",
            "pkcs12",
            "-export",
            "-inkey",
            "server.key",
            "-in",
            "server.crt",
            "-out",
            "server.p12",
            "-passout",
            "pass:test-pass",
        )
        val keyStore = KeyStore.getInstance("PKCS12")
        serverCert.resolve("server.p12").inputStream().use {
            keyStore.load(it, "test-pass".toCharArray())
        }
        val keys = KeyManagerFactory.getInstance(KeyManagerFactory.getDefaultAlgorithm())
        keys.init(keyStore, "test-pass".toCharArray())
        val ssl = SSLContext.getInstance("TLS")
        ssl.init(keys.keyManagers, null, SecureRandom())
        val server = HttpsServer.create(InetSocketAddress("127.0.0.1", 0), 0)
        server.httpsConfigurator = HttpsConfigurator(ssl)
        return server
    }

    private fun trustAllClient(): OkHttpClient {
        val trust =
            object : X509TrustManager {
                override fun checkClientTrusted(
                    chain: Array<X509Certificate>,
                    authType: String,
                ) = Unit

                override fun checkServerTrusted(
                    chain: Array<X509Certificate>,
                    authType: String,
                ) = Unit

                override fun getAcceptedIssuers(): Array<X509Certificate> = emptyArray()
            }
        val ssl = SSLContext.getInstance("TLS")
        ssl.init(null, arrayOf<TrustManager>(trust), SecureRandom())
        return OkHttpClient
            .Builder()
            .sslSocketFactory(ssl.socketFactory, trust)
            .hostnameVerifier { _, _ -> true }
            .build()
    }
}

internal class TestCa(
    private val dir: File,
) {
    val pem: String
    val fingerprint: String

    init {
        run("openssl", "genrsa", "-out", "ca.key", "2048")
        run(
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
        pem = File(dir, "ca.crt").readText()
        val cert =
            CertificateFactory
                .getInstance("X.509")
                .generateCertificate(File(dir, "ca.crt").inputStream()) as X509Certificate
        fingerprint =
            MessageDigest.getInstance("SHA-256").digest(cert.encoded).joinToString("") { byte ->
                "%02x".format(byte)
            }
    }

    fun issue(
        csrPem: String,
        role: String,
    ): String {
        File(dir, "tablet.csr").writeText(csrPem)
        File(dir, "client.ext").writeText(
            "basicConstraints=critical,CA:FALSE\n" +
                "extendedKeyUsage=critical,clientAuth\n",
        )
        run(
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
        return File(dir, "tablet.crt").readText()
    }

    /** What the server of a room on this computer shows, with a certificate that ends on [endDate]. */
    fun roomIdentity(endDate: String = "20490101000000Z"): SSLContext {
        File(dir, "server.ext").writeText(
            "basicConstraints=critical,CA:FALSE\nextendedKeyUsage=serverAuth\nsubjectAltName=IP:127.0.0.1\n",
        )
        // `openssl x509 -days` cannot make a certificate that is too old already.
        File(dir, "index.txt").writeText("")
        File(dir, "room.cnf").writeText(
            "[ca]\ndefault_ca=room\n[room]\ndatabase=index.txt\nnew_certs_dir=.\nrand_serial=yes\n" +
                "default_md=sha256\npolicy=names\n[names]\ncommonName=supplied\n",
        )
        listOf(
            "openssl req -new -newkey rsa:2048 -nodes -keyout server.key -out server.csr -subj /CN=room",
            "openssl ca -batch -notext -config room.cnf -cert ca.crt -keyfile ca.key -in server.csr " +
                "-out server.crt -extfile server.ext -startdate 20200101000000Z -enddate $endDate",
            "openssl pkcs12 -export -inkey server.key -in server.crt -certfile ca.crt -out server.p12 " +
                "-passout pass:test-pass",
        ).forEach { run(*it.split(" ").toTypedArray()) }
        val password = "test-pass".toCharArray()
        val keyStore = KeyStore.getInstance("PKCS12")
        File(dir, "server.p12").inputStream().use { keyStore.load(it, password) }
        val keys = KeyManagerFactory.getInstance(KeyManagerFactory.getDefaultAlgorithm())
        keys.init(keyStore, password)
        return SSLContext.getInstance("TLS").apply { init(keys.keyManagers, null, SecureRandom()) }
    }

    fun run(vararg command: String) = runIn(dir, *command)

    fun runIn(
        directory: File,
        vararg command: String,
    ) {
        val process =
            ProcessBuilder(*command)
                .directory(directory)
                .redirectErrorStream(true)
                .start()
        val output = process.inputStream.bufferedReader().readText()
        check(process.waitFor() == 0) { output }
    }
}

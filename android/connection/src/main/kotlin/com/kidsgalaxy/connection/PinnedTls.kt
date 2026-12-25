package com.kidsgalaxy.connection

import okhttp3.OkHttpClient
import java.security.KeyStore
import java.security.MessageDigest
import java.security.cert.CertificateException
import java.security.cert.X509Certificate
import javax.net.ssl.HostnameVerifier
import javax.net.ssl.SSLContext
import javax.net.ssl.TrustManagerFactory
import javax.net.ssl.X509TrustManager

/** First-contact TLS: pin the room CA fingerprint from the QR, never trust-all. */
object PinnedTls {
    private const val SERVER_AUTH = "1.3.6.1.5.5.7.3.1"

    fun apply(
        builder: OkHttpClient.Builder,
        fingerprintSha256: String,
        expectedHost: String,
    ) {
        val trustManager = PinningTrustManager(fingerprintSha256.lowercase())
        val sslContext =
            SSLContext.getInstance("TLS").apply {
                init(null, arrayOf(trustManager), null)
            }
        builder.sslSocketFactory(sslContext.socketFactory, trustManager)
        builder.hostnameVerifier(
            HostnameVerifier { hostname, session ->
                val peerHost = hostname ?: return@HostnameVerifier false
                if (peerHost != expectedHost && hostname != expectedHost) {
                    return@HostnameVerifier false
                }
                val certificates = session.peerCertificates
                if (certificates.isEmpty()) {
                    return@HostnameVerifier false
                }
                val leaf = certificates[0] as X509Certificate
                hostnameMatches(leaf, expectedHost)
            },
        )
    }

    internal fun hostnameMatches(
        certificate: X509Certificate,
        host: String,
    ): Boolean {
        val names = certificate.subjectAlternativeNames ?: return false
        val wanted = host.lowercase()
        return names.any { entry ->
            val type = entry[0] as Int
            val value = (entry[1] as String).lowercase()
            (type == 2 && value == wanted) || (type == 7 && value == wanted)
        }
    }

    internal fun sha256(bytes: ByteArray): String =
        MessageDigest.getInstance("SHA-256").digest(bytes).joinToString("") { byte ->
            "%02x".format(byte)
        }

    internal class PinningTrustManager(
        private val fingerprint: String,
    ) : X509TrustManager {
        override fun checkClientTrusted(
            chain: Array<X509Certificate>,
            authType: String,
        ): Unit = throw CertificateException("Client certificates are unused.")

        override fun checkServerTrusted(
            chain: Array<X509Certificate>,
            authType: String,
        ) {
            if (chain.isEmpty()) {
                throw CertificateException("Empty certificate chain.")
            }
            val pinned =
                chain.firstOrNull { certificate ->
                    sha256(certificate.encoded) == fingerprint
                } ?: throw CertificateException("The room fingerprint did not match.")
            if (pinned.basicConstraints < 0) {
                throw CertificateException("The pinned certificate is not a CA.")
            }
            val anchors = KeyStore.getInstance(KeyStore.getDefaultType())
            anchors.load(null)
            anchors.setCertificateEntry("room-ca", pinned)
            val factory = TrustManagerFactory.getInstance(TrustManagerFactory.getDefaultAlgorithm())
            factory.init(anchors)
            val pkix =
                factory.trustManagers.filterIsInstance<X509TrustManager>().firstOrNull()
                    ?: throw CertificateException("PKIX trust manager missing.")
            pkix.checkServerTrusted(chain, authType)
            val leaf = chain.first()
            val usages = leaf.extendedKeyUsage ?: emptyList()
            if (SERVER_AUTH !in usages) {
                throw CertificateException("The server certificate is missing serverAuth.")
            }
        }

        override fun getAcceptedIssuers(): Array<X509Certificate> = emptyArray()
    }
}

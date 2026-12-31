package com.kidsgalaxy.connection

import android.content.Context
import okhttp3.OkHttpClient
import java.io.ByteArrayInputStream
import java.io.IOException
import java.net.Socket
import java.security.KeyStore
import java.security.Principal
import java.security.PrivateKey
import java.security.cert.CertificateFactory
import java.security.cert.X509Certificate
import javax.net.ssl.KeyManager
import javax.net.ssl.KeyManagerFactory
import javax.net.ssl.SSLContext
import javax.net.ssl.TrustManagerFactory
import javax.net.ssl.X509KeyManager
import javax.net.ssl.X509TrustManager

/** Shared CA pinning and client-certificate setup for both tablet apps. */
object MutualTls {
    class CertificateSetupException(
        message: String,
        cause: Throwable? = null,
    ) : IOException(message, cause)

    fun hasIdentity(
        context: Context,
        clientCertificateAsset: String,
    ): Boolean {
        val store = EnrollmentStore(context)
        if (store.isEnrolled() && TabletKeyStore.hasKey(store.activeAlias())) {
            return true
        }
        return assetExists(context, clientCertificateAsset) && assetExists(context, "ca.crt")
    }

    fun apply(
        context: Context,
        builder: OkHttpClient.Builder,
        clientCertificateAsset: String,
        password: CharArray,
        caCertificateAsset: String = "ca.crt",
    ) {
        try {
            val enrolled = EnrollmentStore(context)
            val keyManagers: Array<KeyManager>
            val trustManager: X509TrustManager
            val alias = enrolled.activeAlias()
            if (enrolled.isEnrolled() && TabletKeyStore.hasKey(alias)) {
                keyManagers = arrayOf(AndroidKeystoreKeyManager(enrolled, alias))
                trustManager = trustManagerFromPem(enrolled.caCertFile().readText())
            } else {
                keyManagers =
                    loadClientIdentity(
                        context = context,
                        assetName = clientCertificateAsset,
                        password = password,
                    )
                trustManager = loadCaTrustManager(context, caCertificateAsset)
            }
            val sslContext =
                SSLContext.getInstance("TLS").apply {
                    init(keyManagers, arrayOf(trustManager), null)
                }
            builder.sslSocketFactory(sslContext.socketFactory, trustManager)
        } catch (error: CertificateSetupException) {
            throw error
        } catch (error: Exception) {
            throw CertificateSetupException(
                "Could not initialise mTLS with '$clientCertificateAsset' and '$caCertificateAsset'.",
                error,
            )
        }
    }

    private fun loadClientIdentity(
        context: Context,
        assetName: String,
        password: CharArray,
    ): Array<KeyManager> {
        val keyStore =
            KeyStore.getInstance("PKCS12").apply {
                try {
                    context.assets.open(assetName).use { load(it, password) }
                } catch (error: IOException) {
                    throw CertificateSetupException(
                        "Missing client certificate asset '$assetName'.",
                        error,
                    )
                }
            }

        return KeyManagerFactory
            .getInstance(KeyManagerFactory.getDefaultAlgorithm())
            .apply { init(keyStore, password) }
            .keyManagers
    }

    private fun loadCaTrustManager(
        context: Context,
        assetName: String,
    ): X509TrustManager {
        val caCertificate =
            try {
                context.assets.open(assetName).use { input ->
                    CertificateFactory.getInstance("X.509").generateCertificate(input)
                }
            } catch (error: IOException) {
                throw CertificateSetupException(
                    "Missing CA certificate asset '$assetName'.",
                    error,
                )
            }
        return trustManagerFor(caCertificate as X509Certificate)
    }

    internal fun trustManagerFromPem(pem: String): X509TrustManager {
        val certificate =
            CertificateFactory
                .getInstance("X.509")
                .generateCertificate(ByteArrayInputStream(pem.toByteArray()))
        return trustManagerFor(certificate as X509Certificate)
    }

    private fun trustManagerFor(caCertificate: X509Certificate): X509TrustManager {
        val trustStore =
            KeyStore.getInstance(KeyStore.getDefaultType()).apply {
                load(null, null)
                setCertificateEntry("kids-galaxy-ca", caCertificate)
            }
        val factory =
            TrustManagerFactory
                .getInstance(TrustManagerFactory.getDefaultAlgorithm())
                .apply { init(trustStore) }

        return factory.trustManagers.filterIsInstance<X509TrustManager>().firstOrNull()
            ?: throw CertificateSetupException("No X509TrustManager available for the Kids Galaxy CA.")
    }

    private fun assetExists(
        context: Context,
        name: String,
    ): Boolean =
        try {
            context.assets.open(name).close()
            true
        } catch (_: IOException) {
            false
        }

    private class AndroidKeystoreKeyManager(
        store: EnrollmentStore,
        private val alias: String,
    ) : X509KeyManager {
        private val privateKey: PrivateKey = TabletKeyStore.privateKey(alias)
        private val chain: Array<X509Certificate> = loadChain(store)

        override fun getClientAliases(
            keyType: String?,
            issuers: Array<Principal>?,
        ): Array<String> = arrayOf(alias)

        override fun chooseClientAlias(
            keyType: Array<out String>?,
            issuers: Array<out Principal>?,
            socket: Socket?,
        ): String = alias

        override fun getServerAliases(
            keyType: String?,
            issuers: Array<Principal>?,
        ): Array<String>? = null

        override fun chooseServerAlias(
            keyType: String?,
            issuers: Array<Principal>?,
            socket: Socket?,
        ): String? = null

        override fun getCertificateChain(alias: String?): Array<X509Certificate> = chain

        override fun getPrivateKey(alias: String?): PrivateKey = privateKey

        private fun loadChain(store: EnrollmentStore): Array<X509Certificate> {
            val factory = CertificateFactory.getInstance("X.509")
            val pem = if (store.chainFile().isFile) store.chainFile() else store.clientCertFile()
            val certificates =
                factory
                    .generateCertificates(pem.inputStream())
                    .map { it as X509Certificate }
                    .toTypedArray()
            if (certificates.isEmpty()) {
                throw CertificateSetupException("Missing enrolled tablet certificate.")
            }
            return certificates
        }
    }
}

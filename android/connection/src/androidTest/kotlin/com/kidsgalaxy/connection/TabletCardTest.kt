package com.kidsgalaxy.connection

import android.content.Context
import android.security.keystore.KeyGenParameterSpec
import android.security.keystore.KeyProperties
import androidx.test.core.app.ApplicationProvider
import mockwebserver3.MockResponse
import mockwebserver3.MockWebServer
import okhttp3.OkHttpClient
import okhttp3.Request
import okhttp3.tls.HandshakeCertificates
import okhttp3.tls.HeldCertificate
import org.junit.After
import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertThrows
import org.junit.Assert.assertTrue
import org.junit.Test
import java.security.InvalidKeyException
import java.security.KeyPair
import java.security.KeyPairGenerator
import java.security.Signature
import java.security.spec.ECGenParameterSpec

/**
 * The key store of a real Android. No test on a computer has one, so none of them saw that a
 * linked tablet could not show its card.
 */
class TabletCardTest {
    private val context: Context = ApplicationProvider.getApplicationContext()
    private val store = EnrollmentStore(context)
    private val ca = HeldCertificate.Builder().certificateAuthority(1).build()

    @After
    fun forget() {
        store.clear()
        TabletKeyStore.delete()
    }

    private fun link(keys: KeyPair) {
        val card =
            HeldCertificate
                .Builder()
                .keyPair(keys)
                .signedBy(ca)
                .build()
        store.save(card.certificatePem(), ca.certificatePem(), ca.certificatePem())
    }

    @Test
    fun aLinkedTabletShowsItsCardToTheRoom() {
        val (privateKey, publicKey) = TabletKeyStore.generate()
        assertTrue(CsrFactory.create(privateKey, publicKey).startsWith("-----BEGIN CERTIFICATE REQUEST"))
        link(KeyPair(publicKey, privateKey))
        assertTrue(MutualTls.hasIdentity(context, "none.p12"))

        val room =
            HeldCertificate
                .Builder()
                .addSubjectAlternativeName("localhost")
                .signedBy(ca)
                .build()
        val door =
            HandshakeCertificates
                .Builder()
                .heldCertificate(room)
                .addTrustedCertificate(ca.certificate)
                .build()
        val server = MockWebServer()
        server.useHttps(door.sslSocketFactory())
        server.requireClientAuth()
        server.enqueue(MockResponse(body = "hello"))
        server.start()
        try {
            val builder = OkHttpClient.Builder()
            MutualTls.apply(context, builder, "none.p12", CharArray(0))
            val request = Request.Builder().url("https://localhost:${server.port}/").build()
            builder
                .build()
                .newCall(request)
                .execute()
                .use { assertEquals("hello", it.body.string()) }
        } finally {
            server.close()
        }
    }

    @Test
    fun aKeyOfAnOlderAppAsksToBeLinkedAgain() {
        val generator = KeyPairGenerator.getInstance(KeyProperties.KEY_ALGORITHM_EC, "AndroidKeyStore")
        generator.initialize(
            KeyGenParameterSpec
                .Builder(TabletKeyStore.ALIAS, KeyProperties.PURPOSE_SIGN)
                .setAlgorithmParameterSpec(ECGenParameterSpec("secp256r1"))
                .setDigests(KeyProperties.DIGEST_SHA256)
                .build(),
        )
        val keys = generator.generateKeyPair()
        // What a TLS connection does with the key.
        assertThrows(InvalidKeyException::class.java) {
            Signature.getInstance("NONEwithECDSA").initSign(keys.private)
        }
        link(keys)
        assertFalse(MutualTls.hasIdentity(context, "none.p12"))
    }
}

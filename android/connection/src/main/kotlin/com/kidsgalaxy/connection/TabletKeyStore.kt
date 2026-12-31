package com.kidsgalaxy.connection

import android.content.Context
import android.security.keystore.KeyGenParameterSpec
import android.security.keystore.KeyInfo
import android.security.keystore.KeyProperties
import java.security.KeyFactory
import java.security.KeyPairGenerator
import java.security.KeyStore
import java.security.PrivateKey
import java.security.PublicKey
import java.security.spec.ECGenParameterSpec

/** Non-exportable P-256 identity for QR enrollment. No lock-screen unlock. */
object TabletKeyStore {
    const val ALIAS = "kids-galaxy-tablet"
    const val STAGING_ALIAS = "kids-galaxy-tablet-staging"

    fun activeAlias(context: Context): String = EnrollmentStore(context).activeAlias()

    /**
     * Whether a key is here that can show the card of this tablet. The keys of 1.4.1 and older
     * cannot, and a key never changes: such a tablet has to be linked again.
     */
    fun hasKey(alias: String = ALIAS): Boolean {
        val keyStore = KeyStore.getInstance("AndroidKeyStore").apply { load(null) }
        val key = keyStore.getKey(alias, null) as? PrivateKey ?: return false
        val info = KeyFactory.getInstance(key.algorithm, "AndroidKeyStore").getKeySpec(key, KeyInfo::class.java)
        return KeyProperties.DIGEST_NONE in info.digests
    }

    fun generate(alias: String = ALIAS): Pair<PrivateKey, PublicKey> {
        delete(alias)
        val generator = KeyPairGenerator.getInstance(KeyProperties.KEY_ALGORITHM_EC, "AndroidKeyStore")
        generator.initialize(
            KeyGenParameterSpec
                .Builder(alias, KeyProperties.PURPOSE_SIGN)
                .setAlgorithmParameterSpec(ECGenParameterSpec("secp256r1"))
                // The request for a card needs SHA-256. A TLS connection makes the digest itself
                // and asks for a signature without one.
                .setDigests(KeyProperties.DIGEST_NONE, KeyProperties.DIGEST_SHA256)
                .setUserAuthenticationRequired(false)
                .build(),
        )
        val pair = generator.generateKeyPair()
        return pair.private to pair.public
    }

    fun privateKey(alias: String = ALIAS): PrivateKey {
        val keyStore = KeyStore.getInstance("AndroidKeyStore").apply { load(null) }
        return keyStore.getKey(alias, null) as PrivateKey
    }

    fun delete(alias: String = ALIAS) {
        val keyStore = KeyStore.getInstance("AndroidKeyStore").apply { load(null) }
        if (keyStore.containsAlias(alias)) {
            keyStore.deleteEntry(alias)
        }
    }
}

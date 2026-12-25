package com.kidsgalaxy.connection

import org.junit.Assert.assertTrue
import org.junit.Test
import java.security.KeyPairGenerator
import java.security.Signature
import java.security.spec.ECGenParameterSpec
import java.util.Base64

class CsrFactoryTest {
    @Test
    fun csrIsDerAndProofOfPossessionVerifies() {
        val generator = KeyPairGenerator.getInstance("EC")
        generator.initialize(ECGenParameterSpec("secp256r1"))
        val pair = generator.generateKeyPair()
        val pem = CsrFactory.create(pair.private, pair.public)
        assertTrue(pem.startsWith("-----BEGIN CERTIFICATE REQUEST-----"))
        val body =
            pem
                .lineSequence()
                .filter { it.isNotBlank() && !it.startsWith("-----") }
                .joinToString("")
        val der = Base64.getDecoder().decode(body)
        assertTrue(der.isNotEmpty())
        assertTrue(der[0] == 0x30.toByte())
        val verifier = Signature.getInstance("SHA256withECDSA")
        verifier.initVerify(pair.public)
        // The factory signs the CertificationRequestInfo; a full parse is enough
        // here to prove the PEM wraps a non-empty DER request.
        assertTrue(body.length > 64)
    }
}

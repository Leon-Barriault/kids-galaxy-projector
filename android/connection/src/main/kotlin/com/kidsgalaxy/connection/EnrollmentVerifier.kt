package com.kidsgalaxy.connection

import java.io.ByteArrayInputStream
import java.security.MessageDigest
import java.security.PublicKey
import java.security.cert.CertificateFactory
import java.security.cert.X509Certificate
import java.util.Base64

/** Checks the enrollment response before any local identity is replaced. */
object EnrollmentVerifier {
    fun verify(
        certificatePem: String,
        caPem: String,
        expectedFingerprint: String,
        expectedRole: String,
        expectedPublicKey: PublicKey,
    ) {
        val ca = parse(caPem)
        val leaf = parse(certificatePem)
        val fingerprint = sha256(ca.encoded)
        if (fingerprint != expectedFingerprint.lowercase()) {
            throw EnrollmentException(EnrollmentFailure.SERVER)
        }
        val subject = leaf.subjectX500Principal.name
        if (!subject.contains("OU=$expectedRole")) {
            throw EnrollmentException(EnrollmentFailure.WRONG_ROLE)
        }
        if (!leaf.publicKey.encoded.contentEquals(expectedPublicKey.encoded)) {
            throw EnrollmentException(EnrollmentFailure.SERVER)
        }
    }

    internal fun parse(pem: String): X509Certificate {
        val body =
            pem
                .lineSequence()
                .filter { it.isNotBlank() && !it.startsWith("-----") }
                .joinToString("")
        val der = Base64.getDecoder().decode(body)
        return CertificateFactory
            .getInstance("X.509")
            .generateCertificate(ByteArrayInputStream(der)) as X509Certificate
    }

    private fun sha256(bytes: ByteArray): String =
        MessageDigest.getInstance("SHA-256").digest(bytes).joinToString("") { byte ->
            "%02x".format(byte)
        }
}

package com.kidsgalaxy.connection

import java.io.ByteArrayInputStream
import java.security.MessageDigest
import java.security.PublicKey
import java.security.cert.CertificateExpiredException
import java.security.cert.CertificateFactory
import java.security.cert.CertificateNotYetValidException
import java.security.cert.X509Certificate
import java.util.Base64
import javax.security.auth.x500.X500Principal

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
        try {
            ca.checkValidity()
            leaf.checkValidity()
        } catch (_: CertificateExpiredException) {
            throw EnrollmentException(EnrollmentFailure.EXPIRED)
        } catch (_: CertificateNotYetValidException) {
            throw EnrollmentException(EnrollmentFailure.EXPIRED)
        }
        val fingerprint = sha256(ca.encoded)
        if (fingerprint != expectedFingerprint.lowercase()) {
            throw EnrollmentException(EnrollmentFailure.SERVER)
        }
        if (expectedRole !in organizationalUnits(leaf)) {
            throw EnrollmentException(EnrollmentFailure.WRONG_ROLE)
        }
        if (!leaf.publicKey.encoded.contentEquals(expectedPublicKey.encoded)) {
            throw EnrollmentException(EnrollmentFailure.SERVER)
        }
    }

    internal fun organizationalUnits(certificate: X509Certificate): List<String> {
        val rfc2253 = certificate.subjectX500Principal.getName(X500Principal.RFC2253)
        return splitRdns(rfc2253).mapNotNull { rdn ->
            val separator = rdn.indexOf('=')
            if (separator <= 0) {
                return@mapNotNull null
            }
            val key = rdn.substring(0, separator)
            val value = rdn.substring(separator + 1)
            if (key.equals("OU", ignoreCase = true)) value else null
        }
    }

    private fun splitRdns(name: String): List<String> {
        val parts = mutableListOf<String>()
        val current = StringBuilder()
        var escaped = false
        for (character in name) {
            when {
                escaped -> {
                    current.append(character)
                    escaped = false
                }
                character == '\\' -> {
                    current.append(character)
                    escaped = true
                }
                character == ',' -> {
                    parts.add(current.toString())
                    current.clear()
                }
                else -> current.append(character)
            }
        }
        if (current.isNotEmpty()) {
            parts.add(current.toString())
        }
        return parts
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

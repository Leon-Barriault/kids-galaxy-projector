package com.kidsgalaxy.connection

import java.security.PrivateKey
import java.security.PublicKey
import java.security.Signature
import java.util.Base64

/** Builds a PKCS#10 request. The server ignores the subject and keeps the key. */
object CsrFactory {
    fun create(
        privateKey: PrivateKey,
        publicKey: PublicKey,
    ): String {
        val subject = derSequence(byteArrayOf())
        val version = byteArrayOf(0x02, 0x01, 0x00)
        val spki = publicKey.encoded
        val attributes = byteArrayOf(0xA0.toByte(), 0x00)
        val info = derSequence(version + subject + spki + attributes)
        val signer = Signature.getInstance("SHA256withECDSA")
        signer.initSign(privateKey)
        signer.update(info)
        val signature = signer.sign()
        val algorithm =
            derSequence(
                byteArrayOf(
                    0x06,
                    0x08,
                    0x2A,
                    0x86.toByte(),
                    0x48,
                    0xCE.toByte(),
                    0x3D,
                    0x04,
                    0x03,
                    0x02,
                ),
            )
        val bitString = derBitString(signature)
        val csr = derSequence(info + algorithm + bitString)
        val body = Base64.getEncoder().encodeToString(csr)
        return buildString {
            append("-----BEGIN CERTIFICATE REQUEST-----\n")
            body.chunked(64).forEach { line ->
                append(line)
                append('\n')
            }
            append("-----END CERTIFICATE REQUEST-----\n")
        }
    }

    private fun derSequence(content: ByteArray): ByteArray = byteArrayOf(0x30) + derLength(content.size) + content

    private fun derBitString(content: ByteArray): ByteArray =
        byteArrayOf(0x03) + derLength(content.size + 1) + byteArrayOf(0x00) + content

    private fun derLength(length: Int): ByteArray =
        when {
            length < 128 -> byteArrayOf(length.toByte())
            length < 256 -> byteArrayOf(0x81.toByte(), length.toByte())
            else ->
                byteArrayOf(
                    0x82.toByte(),
                    (length shr 8).toByte(),
                    (length and 0xFF).toByte(),
                )
        }
}

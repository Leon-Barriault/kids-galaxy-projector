package com.kidsgalaxy.connection

import java.security.MessageDigest
import java.security.SecureRandom

/**
 * The six digits that the tablet and the manager page both show.
 *
 * The tablet has never seen this room, so nothing on the network proves who answers. Somebody in
 * between would have another certificate or another key, and the two numbers would differ. The
 * tablet first sends the hash of its word only: nobody can then try words until the numbers match.
 * `houston/app/domain/joining.py` does the same sum.
 */
object JoinNumber {
    fun newWord(): String = hex(ByteArray(16).also { SecureRandom().nextBytes(it) })

    fun commitment(word: String): String = hex(sha256(word))

    fun of(
        role: String,
        fingerprint: String,
        csr: String,
        tabletWord: String,
        roomWord: String,
    ): String {
        val parts = listOf("KG-JOIN-1", role, fingerprint.lowercase(), hex(sha256(csr)), tabletWord, roomWord)
        val start = sha256(parts.joinToString("\n")).take(7)
        val value = start.fold(0L) { sum, byte -> (sum shl 8) or (byte.toLong() and 0xFF) }
        return (value % 1_000_000).toString().padStart(6, '0')
    }

    private fun sha256(text: String): ByteArray = MessageDigest.getInstance("SHA-256").digest(text.toByteArray())

    private fun hex(bytes: ByteArray): String = bytes.joinToString("") { "%02x".format(it) }
}

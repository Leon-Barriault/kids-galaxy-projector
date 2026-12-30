package com.kidsgalaxy.connection

import org.junit.Assert.assertEquals
import org.junit.Assert.assertNotEquals
import org.junit.Test

class JoinNumberTest {
    private val csr = "-----BEGIN CERTIFICATE REQUEST-----\nabc\n-----END CERTIFICATE REQUEST-----\n"

    private fun number(fingerprint: String) =
        JoinNumber.of(
            role = "kid",
            fingerprint = fingerprint,
            csr = csr,
            tabletWord = "00112233445566778899aabbccddeeff",
            roomWord = "ffeeddccbbaa99887766554433221100",
        )

    /** The same example stands in test_joining.py of the server. */
    @Test
    fun `the room does the same sum`() = assertEquals("648572", number("AB".repeat(32)))

    @Test
    fun `another room gives another number`() = assertNotEquals(number("ab".repeat(32)), number("ac".repeat(32)))

    @Test
    fun `a word is 128 bits that nobody can guess`() {
        val word = JoinNumber.newWord()
        assertEquals(32, word.length)
        assertNotEquals(word, JoinNumber.newWord())
        assertEquals(64, JoinNumber.commitment(word).length)
    }
}

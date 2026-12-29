package com.kidsgalaxy.connection

import com.google.zxing.BarcodeFormat
import com.google.zxing.qrcode.QRCodeWriter
import org.junit.Assert.assertEquals
import org.junit.Assert.assertNull
import org.junit.Test

private const val WIDTH = 1280
private const val HEIGHT = 720
private const val WORDS =
    "KG1|kids-galaxy.local|8443|abababababababababababababababababababababababababababababababab|kid|token-value-1234"
private const val WIFI = "WIFI:T:WPA;S:KidsGalaxy;P:planets4ever;;"
private const val APP = "http://192.168.0.52:8443/get/Zp3_w-8hQk2mT5vXy7RbNc"

class QrCodeReaderTest {
    @Test
    fun `the code in a picture is read`() {
        assertEquals(WORDS, read(photo(WORDS)))
    }

    @Test
    fun `a camera may put extra bytes at the end of every line`() {
        val lineLength = WIDTH + 64
        assertEquals(WORDS, readQrCode(photo(WORDS, lineLength = lineLength), lineLength, WIDTH, HEIGHT))
    }

    @Test
    fun `a picture without a code gives nothing`() {
        assertNull(read(ByteArray(WIDTH * HEIGHT) { 120 }))
    }

    @Test
    fun `the page for a new tablet shows three codes, and only one is for the app`() {
        assertEquals(WORDS, read(photo(WIFI, APP, WORDS)))
        assertEquals(WORDS, read(photo(APP, WORDS)))
    }

    @Test
    fun `the codes for the camera are passed over`() {
        assertNull(read(photo(WIFI)))
        assertNull(read(photo(APP)))
        assertNull(read(photo(WIFI, APP)))
    }

    @Test
    fun `any other code is told apart, so the app can say that it is a wrong one`() {
        assertEquals("https://example.com/menu", read(photo("https://example.com/menu")))
    }

    private fun read(photo: ByteArray): String? = readQrCode(photo, WIDTH, WIDTH, HEIGHT)

    /** What a camera gives: one byte for each point. The last line ends with the picture. */
    private fun photo(
        vararg codes: String,
        lineLength: Int = WIDTH,
    ): ByteArray {
        val photo = ByteArray(lineLength * (HEIGHT - 1) + WIDTH) { WHITE }
        val room = WIDTH / codes.size
        codes.forEachIndexed { place, words ->
            val code = QRCodeWriter().encode(words, BarcodeFormat.QR_CODE, room, HEIGHT)
            for (y in 0 until HEIGHT) {
                for (x in 0 until room) {
                    if (code[x, y]) photo[y * lineLength + place * room + x] = BLACK
                }
            }
        }
        return photo
    }

    private companion object {
        const val BLACK: Byte = 20
        const val WHITE: Byte = -30
    }
}

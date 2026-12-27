package com.kidsgalaxy.connection

import com.google.zxing.BarcodeFormat
import com.google.zxing.qrcode.QRCodeWriter
import org.junit.Assert.assertEquals
import org.junit.Assert.assertNull
import org.junit.Test

private const val WIDTH = 640
private const val HEIGHT = 480
private const val WORDS =
    "KG1|kids-galaxy.local|8443|abababababababababababababababababababababababababababababababab|kid|token-value-1234"

class QrCodeReaderTest {
    @Test
    fun `the code in a picture is read`() {
        assertEquals(WORDS, readQrCode(photo(lineLength = WIDTH), WIDTH, WIDTH, HEIGHT))
    }

    @Test
    fun `a camera may put extra bytes at the end of every line`() {
        val lineLength = WIDTH + 64
        assertEquals(WORDS, readQrCode(photo(lineLength), lineLength, WIDTH, HEIGHT))
    }

    @Test
    fun `a picture without a code gives nothing`() {
        assertNull(readQrCode(ByteArray(WIDTH * HEIGHT) { 120 }, WIDTH, WIDTH, HEIGHT))
    }

    /** What a camera gives: one byte for each point. The last line ends with the picture. */
    private fun photo(lineLength: Int): ByteArray {
        val code = QRCodeWriter().encode(WORDS, BarcodeFormat.QR_CODE, WIDTH, HEIGHT)
        val photo = ByteArray(lineLength * (HEIGHT - 1) + WIDTH)
        for (y in 0 until HEIGHT) {
            for (x in 0 until WIDTH) {
                photo[y * lineLength + x] = if (code[x, y]) 20 else -30
            }
        }
        return photo
    }
}

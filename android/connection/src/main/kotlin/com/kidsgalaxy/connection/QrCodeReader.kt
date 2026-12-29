package com.kidsgalaxy.connection

import com.google.zxing.BinaryBitmap
import com.google.zxing.PlanarYUVLuminanceSource
import com.google.zxing.common.HybridBinarizer
import com.google.zxing.multi.qrcode.QRCodeMultiReader
import com.google.zxing.qrcode.QRCodeReader

/**
 * Reads the QR code in one picture of the camera, or gives null when there is none.
 *
 * [brightness] has [height] lines. Some cameras put extra bytes at the end of each, so a line is
 * [rowStride] bytes long and the first [width] of them are the picture.
 *
 * The page for a new tablet shows three codes side by side. The Wi-Fi and the app are for the
 * tablet's own camera, so this passes over them and looks for the third one.
 */
internal fun readQrCode(
    brightness: ByteArray,
    rowStride: Int,
    width: Int,
    height: Int,
): String? {
    val picture = PlanarYUVLuminanceSource(brightness, rowStride, height, 0, 0, width, height, false)
    val dots = BinaryBitmap(HybridBinarizer(picture))
    val single = wordsIn { listOf(QRCodeReader().decode(dots).text) }.firstOrNull()
    if (single != null && single.isForThisApp()) return single
    val all = wordsIn { QRCodeMultiReader().decodeMultiple(dots).map { it.text } }
    return all.firstOrNull { it.isForThisApp() } ?: single?.takeUnless { it.isForTheCamera() }
}

/** Most pictures have no code, or half of one. The next picture follows at once. */
private fun wordsIn(read: () -> List<String>): List<String> = runCatching(read).getOrDefault(emptyList())

private fun String.isForThisApp(): Boolean = startsWith("KG1|")

private fun String.isForTheCamera(): Boolean = startsWith("WIFI:") || (startsWith("http://") && "/get/" in this)

package com.kidsgalaxy.connection

import com.google.zxing.BinaryBitmap
import com.google.zxing.PlanarYUVLuminanceSource
import com.google.zxing.common.HybridBinarizer
import com.google.zxing.qrcode.QRCodeReader

/**
 * The words of the QR code in a picture of the camera, or nothing.
 *
 * [brightness] has [height] lines. Some cameras put extra bytes at the end of each, so a line is
 * [rowStride] bytes long and the first [width] of them are the picture.
 */
internal fun readQrCode(
    brightness: ByteArray,
    rowStride: Int,
    width: Int,
    height: Int,
): String? {
    val picture = PlanarYUVLuminanceSource(brightness, rowStride, height, 0, 0, width, height, false)
    return try {
        QRCodeReader().decode(BinaryBitmap(HybridBinarizer(picture))).text
    } catch (_: Exception) {
        // Most pictures have no code, or half of one. The next picture follows at once.
        null
    }
}

package com.kidsgalaxy.manager.data

import android.content.Context
import kotlinx.coroutines.CoroutineDispatcher
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.withContext

class PlanetExportHttpException(
    val statusCode: Int,
    exportName: String,
) : IllegalStateException("$exportName export failed (HTTP $statusCode)")

class PlanetExportPayloadException(
    val exportName: String,
    detail: String,
) : IllegalStateException("$exportName export returned invalid data: $detail")

/** Print and STL downloads used by [com.kidsgalaxy.manager.ManagerViewModel]. */
interface PlanetExports {
    suspend fun printPdf(planetId: String): ByteArray

    suspend fun stl(
        planetId: String,
        diameterMm: Double = 80.0,
    ): ByteArray
}

class PlanetExportClient(
    private val printApi: ManagerApi,
    private val stlApi: ManagerApi,
    private val ioDispatcher: CoroutineDispatcher = Dispatchers.IO,
) : PlanetExports {
    constructor(
        context: Context,
        baseUrl: String,
    ) : this(
        printApi =
            ApiFactory.create(
                context.applicationContext,
                baseUrl,
                readTimeoutSeconds = PRINT_READ_TIMEOUT_SECONDS,
            ),
        stlApi =
            ApiFactory.create(
                context.applicationContext,
                baseUrl,
                readTimeoutSeconds = STL_READ_TIMEOUT_SECONDS,
            ),
    )

    companion object {
        const val PRINT_READ_TIMEOUT_SECONDS = 60L
        const val STL_READ_TIMEOUT_SECONDS = 300L
        private const val BINARY_STL_HEADER_BYTES = 84
        private const val BINARY_STL_TRIANGLE_BYTES = 50L
        private val PDF_SIGNATURE = "%PDF".encodeToByteArray()
    }

    /**
     * The galaxy server always has a sheet to give us now, so this asks once.
     *
     * It used to poll for a 409 to clear - forty attempts, 250 ms apart. When
     * the projector browser was not going to publish a render for this planet
     * (nobody has the projector open, or it is past the twelfth planet the
     * projector holds while we list thirty) the 409 never cleared, so tapping
     * Print froze the app for ten seconds and then showed "HTTP 409". Waiting
     * longer was never going to help; the server now answers with its own
     * render instead, and says which one it sent in X-Kids-Galaxy-Render-Source.
     */
    override suspend fun printPdf(planetId: String): ByteArray =
        withContext(ioDispatcher) {
            val response = printApi.printPdf(planetId)

            if (!response.isSuccessful) {
                throw PlanetExportHttpException(response.code(), "Print")
            }
            val bytes =
                requireNotNull(response.body()) { "Galaxy server returned an empty print export" }
                    .bytes()
            if (!bytes.hasPrefix(PDF_SIGNATURE)) {
                throw PlanetExportPayloadException("Print", "PDF signature is missing")
            }
            bytes
        }

    override suspend fun stl(
        planetId: String,
        diameterMm: Double,
    ): ByteArray =
        withContext(ioDispatcher) {
            val response = stlApi.exportStl(planetId, diameterMm)
            if (!response.isSuccessful) {
                throw PlanetExportHttpException(response.code(), "STL")
            }
            val bytes =
                requireNotNull(response.body()) { "Galaxy server returned an empty STL export" }
                    .bytes()
            if (!bytes.isValidBinaryStl()) {
                throw PlanetExportPayloadException("STL", "binary STL structure is invalid")
            }
            bytes
        }

    private fun ByteArray.isValidBinaryStl(): Boolean {
        if (size < BINARY_STL_HEADER_BYTES) return false

        var triangleCount = 0L
        repeat(4) { byteOffset ->
            triangleCount =
                triangleCount or
                ((this[80 + byteOffset].toLong() and 0xffL) shl (byteOffset * 8))
        }
        if (triangleCount <= 0L) return false

        val expectedSize = BINARY_STL_HEADER_BYTES + triangleCount * BINARY_STL_TRIANGLE_BYTES
        return expectedSize == size.toLong()
    }
}

private fun ByteArray.hasPrefix(prefix: ByteArray): Boolean =
    size >= prefix.size && prefix.indices.all { index -> this[index] == prefix[index] }

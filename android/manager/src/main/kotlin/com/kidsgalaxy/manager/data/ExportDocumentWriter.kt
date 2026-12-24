package com.kidsgalaxy.manager.data

import android.content.ContentResolver
import android.net.Uri
import kotlinx.coroutines.CoroutineDispatcher
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.withContext

/** Writes a SAF export document away from the main thread. */
object ExportDocumentWriter {
    suspend fun write(
        resolver: ContentResolver,
        uri: Uri,
        bytes: ByteArray,
        ioDispatcher: CoroutineDispatcher = Dispatchers.IO,
    ) {
        withContext(ioDispatcher) {
            val output = resolver.openOutputStream(uri) ?: error("Could not open export document")
            output.use { stream -> stream.write(bytes) }
        }
    }
}

package com.kidsgalaxy.connection

import android.content.Context
import java.io.File

/** Files that survive process death after a successful QR enrollment. */
class EnrollmentStore(
    context: Context,
) {
    private val dir = File(context.applicationContext.filesDir, "enrollment")

    fun isEnrolled(): Boolean = clientCertFile().isFile && caCertFile().isFile

    fun clientCertFile(): File = File(dir, "client.crt")

    fun chainFile(): File = File(dir, "chain.crt")

    fun caCertFile(): File = File(dir, "ca.crt")

    fun save(
        certificatePem: String,
        caPem: String,
        enrollmentCaPem: String,
    ) {
        dir.mkdirs()
        clientCertFile().writeText(certificatePem)
        caCertFile().writeText(caPem)
        chainFile().writeText(certificatePem.trim() + "\n" + enrollmentCaPem.trim() + "\n")
    }

    fun clear() {
        dir.deleteRecursively()
    }
}

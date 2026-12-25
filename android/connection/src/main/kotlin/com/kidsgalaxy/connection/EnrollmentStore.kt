package com.kidsgalaxy.connection

import android.content.Context
import java.io.File

/** Files that survive process death after a successful QR enrollment. */
class EnrollmentStore private constructor(
    private val dir: File,
) {
    constructor(context: Context) : this(File(context.applicationContext.filesDir, "enrollment"))

    companion object {
        fun forDirectory(dir: File): EnrollmentStore = EnrollmentStore(dir)
    }

    fun isEnrolled(): Boolean = clientCertFile().isFile && caCertFile().isFile

    fun activeAlias(): String {
        val aliasFile = File(dir, "alias.txt")
        return if (aliasFile.isFile) {
            aliasFile.readText().trim().ifBlank { TabletKeyStore.ALIAS }
        } else {
            TabletKeyStore.ALIAS
        }
    }

    fun saveActiveAlias(alias: String) {
        dir.mkdirs()
        File(dir, "alias.txt").writeText(alias)
    }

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

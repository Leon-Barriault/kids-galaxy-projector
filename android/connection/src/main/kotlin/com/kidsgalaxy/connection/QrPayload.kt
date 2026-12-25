package com.kidsgalaxy.connection

/** Compact one-time enrollment payload shown as a QR code. */
data class QrPayload(
    val host: String,
    val port: Int,
    val caFingerprint: String,
    val role: String,
    val token: String,
) {
    fun baseUrl(): String = "https://$host:$port/"

    companion object {
        fun parse(raw: String): QrPayload? {
            val parts = raw.trim().split('|')
            if (parts.size != 6 || parts[0] != "KG1") {
                return null
            }
            val port = parts[2].toIntOrNull() ?: return null
            val fingerprint = parts[3].lowercase()
            if (fingerprint.length != 64 || fingerprint.any { it !in "0123456789abcdef" }) {
                return null
            }
            val role = parts[4]
            if (role != "kid" && role != "manager") {
                return null
            }
            val token = parts[5]
            if (token.length < 16) {
                return null
            }
            return QrPayload(
                host = parts[1],
                port = port,
                caFingerprint = fingerprint,
                role = role,
                token = token,
            )
        }
    }
}

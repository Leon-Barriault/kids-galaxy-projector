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
        private val LOCAL_HOST = Regex("^[A-Za-z0-9]([A-Za-z0-9-]{0,61}[A-Za-z0-9])?\\.local$")
        private val FORBIDDEN = setOf('@', '/', '?', '#')

        fun parse(raw: String): QrPayload? {
            val parts = raw.trim().split('|')
            if (parts.size != 6 || parts[0] != "KG1") {
                return null
            }
            val host = parts[1]
            if (!isAllowedHost(host)) {
                return null
            }
            val port = parts[2].toIntOrNull() ?: return null
            if (port !in 1..65535) {
                return null
            }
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
                host = host,
                port = port,
                caFingerprint = fingerprint,
                role = role,
                token = token,
            )
        }

        internal fun isAllowedHost(host: String): Boolean {
            if (host.isBlank() || host.any { it.isWhitespace() || it in FORBIDDEN }) {
                return false
            }
            if (LOCAL_HOST.matches(host)) {
                return true
            }
            val octets = host.split('.')
            if (octets.size != 4) {
                return false
            }
            val numbers = octets.map { it.toIntOrNull() ?: return false }
            if (numbers.any { it !in 0..255 }) {
                return false
            }
            val first = numbers[0]
            val second = numbers[1]
            return first == 10 ||
                (first == 192 && second == 168) ||
                (first == 172 && second in 16..31)
        }
    }
}

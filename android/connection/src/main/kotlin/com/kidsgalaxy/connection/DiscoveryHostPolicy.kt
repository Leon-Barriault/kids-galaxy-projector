package com.kidsgalaxy.connection

/**
 * Hosts a tablet may take from mDNS.
 *
 * Discovery is unauthenticated. A neighbour can advertise any name, so the
 * tablet only accepts the room local names or a literal address. TLS still
 * checks that name against the project certificate and fails closed.
 */
object DiscoveryHostPolicy {
    const val ROOM_HOSTNAME = "kids-galaxy.local"
    const val ROOM_ALIAS = "galaxy.local"

    private val allowedNames = setOf(ROOM_HOSTNAME, ROOM_ALIAS)

    fun acceptedConnectHost(
        advertisedHost: String?,
        resolvedAddress: String?,
    ): String? {
        val advertised = normalize(advertisedHost)
        if (advertised != null) {
            return advertised.takeIf { isAllowedName(it) }
        }
        val resolved = normalize(resolvedAddress) ?: return null
        return resolved.takeIf { isLiteralAddress(it) }
    }

    fun isAllowedName(host: String): Boolean = normalize(host) in allowedNames

    fun isLiteralAddress(host: String): Boolean {
        val value = normalize(host) ?: return false
        if (IPV4.matches(value)) {
            return value.split('.').all { octet -> octet.toInt() in 0..255 }
        }
        return value.contains(':') && value.all { it.isDigit() || it in "abcdef:" }
    }

    private fun normalize(raw: String?): String? =
        raw
            ?.trim()
            ?.lowercase()
            ?.removePrefix("[")
            ?.removeSuffix("]")
            ?.removeSuffix(".")
            ?.takeIf { it.isNotBlank() }

    private val IPV4 = Regex("""\d{1,3}(?:\.\d{1,3}){3}""")
}

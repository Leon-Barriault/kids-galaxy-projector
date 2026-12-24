package com.kidsgalaxy.connection

/** One resolved mDNS announcement, already stripped of Android NSD types. */
data class DiscoveryAnnouncement(
    val serviceMarker: String?,
    val name: String?,
    val scheme: String?,
    val advertisedHost: String?,
    val resolvedAddress: String?,
    val port: Int,
    val fallbackScheme: String,
    val fallbackName: String,
)

data class GalaxyHostBinding(
    val hostname: String,
    val address: String,
)

data class ParsedDiscovery(
    val target: GalaxyTarget,
    val binding: GalaxyHostBinding?,
)

/**
 * Turns a DNS-SD announcement into a galaxy target.
 *
 * Prefer the advertised local name so certificate hostname checks stay stable
 * when the router hands out a new address. Keep the resolved IP as a DNS
 * binding because many tablets cannot resolve `.local` names on their own.
 */
object DiscoveredGalaxyParser {
    const val SERVICE_MARKER = "kids-galaxy-projector"

    fun parse(announcement: DiscoveryAnnouncement): ParsedDiscovery? {
        if (announcement.serviceMarker != SERVICE_MARKER) return null
        if (announcement.port !in 1..65535) return null
        val host =
            DiscoveryHostPolicy.acceptedConnectHost(
                advertisedHost = announcement.advertisedHost,
                resolvedAddress = announcement.resolvedAddress,
            ) ?: return null
        val scheme = announcement.scheme?.takeIf { it.isNotBlank() } ?: announcement.fallbackScheme
        val name = announcement.name?.takeIf { it.isNotBlank() } ?: announcement.fallbackName
        val target =
            try {
                GalaxyTarget.fromEndpoint(name, scheme, host, announcement.port)
            } catch (_error: IllegalArgumentException) {
                return null
            }
        val resolved = announcement.resolvedAddress?.trim()?.takeIf { it.isNotBlank() }
        val binding =
            if (DiscoveryHostPolicy.isAllowedName(host) &&
                resolved != null &&
                DiscoveryHostPolicy.isLiteralAddress(resolved)
            ) {
                GalaxyHostBinding(hostname = host, address = resolved)
            } else {
                null
            }
        return ParsedDiscovery(target = target, binding = binding)
    }
}

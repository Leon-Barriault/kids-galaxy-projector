package com.kidsgalaxy.connection

import android.content.Context
import okhttp3.Dns
import java.net.InetAddress
import java.net.UnknownHostException

/** Last mDNS address for a room hostname, used when the tablet cannot resolve `.local`. */
interface GalaxyHostBindingStore {
    fun save(binding: GalaxyHostBinding)

    fun addressFor(hostname: String): String?

    fun clear()
}

class SharedPreferencesGalaxyHostBindingStore(
    context: Context,
) : GalaxyHostBindingStore {
    private val preferences =
        context.applicationContext.getSharedPreferences(
            PREFERENCE_FILE,
            Context.MODE_PRIVATE,
        )

    override fun save(binding: GalaxyHostBinding) {
        val hostname = binding.hostname.trim().lowercase()
        val address = binding.address.trim()
        if (!DiscoveryHostPolicy.isAllowedName(hostname)) return
        if (!DiscoveryHostPolicy.isLiteralAddress(address)) return
        preferences.edit().putString(hostname, address).apply()
    }

    override fun addressFor(hostname: String): String? {
        val key = hostname.trim().lowercase().removeSuffix(".")
        return preferences.getString(key, null)?.takeIf { DiscoveryHostPolicy.isLiteralAddress(it) }
    }

    override fun clear() {
        preferences.edit().clear().apply()
    }

    private companion object {
        const val PREFERENCE_FILE = "kids_galaxy_host_bindings"
    }
}

/**
 * Resolves the room local names through the last discovery result.
 *
 * Hostname verification still uses the URL host, so a stale or hostile binding
 * cannot skip the certificate check. System DNS remains the fallback.
 */
class GalaxyDiscoveryDns(
    private val bindings: GalaxyHostBindingStore,
    private val system: Dns = Dns.SYSTEM,
) : Dns {
    override fun lookup(hostname: String): List<InetAddress> {
        val bound = bindings.addressFor(hostname)
        if (bound != null) {
            return listOf(InetAddress.getByName(bound))
        }
        return try {
            system.lookup(hostname)
        } catch (error: UnknownHostException) {
            throw error
        }
    }
}

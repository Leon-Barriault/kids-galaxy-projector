package com.kidsgalaxy.connection

import java.net.URI

/** The emulator reaches the host loopback through this alias, not through a LAN address. */
internal const val EMULATOR_HOST_ALIAS = "10.0.2.2"

internal fun unreachableMessage(baseUrl: String): Int {
    val host =
        runCatching { URI(baseUrl).host }
            .getOrNull()
            ?.lowercase()
            ?.removePrefix("[")
            ?.removeSuffix("]")
    return if (host == EMULATOR_HOST_ALIAS) {
        R.string.galaxy_could_not_be_reached_emulator
    } else {
        R.string.galaxy_could_not_be_reached
    }
}

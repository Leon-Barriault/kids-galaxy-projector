package com.kidsgalaxy.connection

/**
 * Chooses a rediscovered galaxy after the saved address stops answering.
 *
 * The tablet stays on the current room when that name is still advertised.
 * A different nearby galaxy is ignored so a classroom does not jump rooms
 * because another projector answered first.
 */
object GalaxyRediscovery {
    fun matchingTarget(
        current: GalaxyTarget,
        discovered: List<GalaxyTarget>,
    ): GalaxyTarget? {
        if (discovered.isEmpty()) return null
        discovered.firstOrNull { it.baseUrl == current.baseUrl }?.let { return it }
        discovered.firstOrNull { namesMatch(it.name, current.name) }?.let { return it }
        return discovered.singleOrNull()
    }

    private fun namesMatch(
        left: String,
        right: String,
    ): Boolean = left.trim().equals(right.trim(), ignoreCase = true)
}

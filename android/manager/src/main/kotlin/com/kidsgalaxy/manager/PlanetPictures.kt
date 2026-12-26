package com.kidsgalaxy.manager

import com.kidsgalaxy.manager.data.ManagerApi
import com.kidsgalaxy.manager.data.PlanetDto
import kotlinx.coroutines.CancellationException
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.flow.asStateFlow
import kotlinx.coroutines.flow.update

private const val FIRST_WAIT_MILLIS = 6_000L
private const val LONGEST_WAIT_MILLIS = 60_000L
private const val RENDER_SOURCE = "X-Kids-Galaxy-Render-Source"

/**
 * Pictures of the planets as the wall shows them.
 *
 * The wall needs a moment to send the picture of a new planet. Until then the server answers with a
 * stand-in, which is asked for again, but less and less often: the server draws it each time.
 */
internal class PlanetPictures(
    private val api: ManagerApi,
    private val decode: suspend (ByteArray) -> PlanetPhoto?,
    private val now: () -> Long,
) {
    private val _all = MutableStateFlow<Map<String, PlanetPhoto>>(emptyMap())

    /** By the id of the planet. */
    val all: StateFlow<Map<String, PlanetPhoto>> = _all.asStateFlow()

    private class Attempt(
        val isFinished: Boolean,
        val wait: Long,
        val againAt: Long,
    )

    private val attempts = mutableMapOf<String, Attempt>()

    /** Load what is missing for [planets], one after the other, and forget the planets that have left. */
    suspend fun load(planets: List<PlanetDto>) {
        val ids = planets.map { it.id }.toSet()
        attempts.keys.retainAll(ids)
        _all.update { pictures -> pictures.filterKeys { it in ids } }
        ids.filter(::isDue).forEach { loadOne(it) }
    }

    /** The wall is going to photograph every planet again. The old pictures stay until then. */
    fun askAgain() = attempts.clear()

    private fun isDue(id: String): Boolean {
        val attempt = attempts[id] ?: return true
        return !attempt.isFinished && now() >= attempt.againAt
    }

    private suspend fun loadOne(id: String) {
        val wait = attempts[id]?.let { minOf(it.wait * 2, LONGEST_WAIT_MILLIS) } ?: FIRST_WAIT_MILLIS
        var isFinished = false
        try {
            val answer = api.planetPicture(id)
            val photo = answer.body()?.let { decode(it.bytes()) }
            if (photo != null) {
                _all.update { it + (id to photo) }
                isFinished = answer.headers()[RENDER_SOURCE] == "webgl"
            }
        } catch (cancelled: CancellationException) {
            throw cancelled
        } catch (_: Exception) {
            // The next look tries again.
        }
        attempts[id] = Attempt(isFinished, wait, againAt = now() + wait)
    }
}

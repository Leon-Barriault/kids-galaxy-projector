package com.kidsgalaxy.connection

import android.content.Context
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.channels.awaitClose
import kotlinx.coroutines.coroutineScope
import kotlinx.coroutines.delay
import kotlinx.coroutines.flow.Flow
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.callbackFlow
import kotlinx.coroutines.flow.catch
import kotlinx.coroutines.flow.flowOn
import kotlinx.coroutines.launch
import kotlinx.coroutines.withContext
import java.net.URI
import java.util.Calendar

/** A new tablet finds its room and waits until an adult lets it in. */
fun interface RoomJoin {
    /** [onNumber] shows the number that the adult compares. */
    suspend fun join(
        role: String,
        onNumber: (String) -> Unit,
    ): JoinAnswer
}

class AndroidRoomJoin(
    context: Context,
) : RoomJoin {
    private val appContext = context.applicationContext

    override suspend fun join(
        role: String,
        onNumber: (String) -> Unit,
    ): JoinAnswer =
        coroutineScope {
            val client = JoinClient(appContext)
            val found = MutableStateFlow<List<GalaxyTarget>>(emptyList())
            // The QR code stays on the screen for a tablet that cannot search.
            val search = launch { rooms().catch { }.collect { found.value = it } }
            try {
                val question = firstOpenRoom(client, found, role)
                onNumber(question.number)
                answerTo(client, question)
            } finally {
                search.cancel()
            }
        }

    /** A room says no until an adult opens "Add a tablet". The tablet asks quietly until then. */
    private suspend fun firstOpenRoom(
        client: JoinClient,
        found: MutableStateFlow<List<GalaxyTarget>>,
        role: String,
    ): JoinQuestion {
        while (true) {
            for (room in found.value) {
                val address = URI(room.baseUrl)
                val host = address.host ?: continue
                if (address.scheme != "https" || !QrPayload.isAllowedHost(host) || !clockIsRight()) continue
                val port = if (address.port == -1) 443 else address.port
                val question = withContext(Dispatchers.IO) { runCatching { client.ask(host, port, role) }.getOrNull() }
                // Asking once more tells the room the word of this tablet. Then both know the number.
                if (question != null && hear(client, question) == JoinAnswer.WAITING) return question
            }
            delay(ASK_AGAIN_MS)
        }
    }

    private suspend fun answerTo(
        client: JoinClient,
        question: JoinQuestion,
    ): JoinAnswer {
        repeat(ASK_TIMES) {
            val answer = hear(client, question)
            if (answer != JoinAnswer.WAITING) return answer
            delay(ASK_AGAIN_MS)
        }
        return JoinAnswer.GONE
    }

    /** A Wi-Fi that drops for a moment changes nothing. A card that is not right does. */
    private suspend fun hear(
        client: JoinClient,
        question: JoinQuestion,
    ): JoinAnswer =
        withContext(Dispatchers.IO) {
            try {
                client.hear(question)
            } catch (error: EnrollmentException) {
                throw error
            } catch (_: Exception) {
                JoinAnswer.WAITING
            }
        }

    /** With a wrong date, no certificate is valid. The QR code explains that to the adult. */
    private fun clockIsRight(): Boolean = Calendar.getInstance().get(Calendar.YEAR) in 2024..2100

    private fun rooms(): Flow<List<GalaxyTarget>> =
        callbackFlow {
            val discovery = AndroidGalaxyDiscovery(appContext, "https")
            discovery.start(
                object : AndroidGalaxyDiscovery.Listener {
                    override fun onTargetsChanged(targets: List<GalaxyTarget>) {
                        trySend(targets)
                    }

                    override fun onError(failure: DiscoveryFailure) = Unit
                },
            )
            awaitClose { discovery.stop() }
        }.flowOn(Dispatchers.Main)

    private companion object {
        const val ASK_AGAIN_MS = 2_000L

        /** A little longer than the room keeps a question. */
        const val ASK_TIMES = 100
    }
}

package com.kidsgalaxy.connection

import android.content.Context
import android.os.Handler
import android.os.Looper
import androidx.compose.runtime.Composable
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.ui.platform.LocalContext
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.suspendCancellableCoroutine
import kotlinx.coroutines.withContext
import kotlinx.coroutines.withTimeoutOrNull
import okhttp3.OkHttpClient
import kotlin.coroutines.resume

/**
 * If the saved galaxy is unreachable, browse mDNS and adopt the same room
 * at its new address. Manual entry stays available from the picker.
 */
@Composable
fun GalaxyAutoReconnect(
    current: GalaxyTarget,
    fallbackScheme: String,
    httpClient: OkHttpClient,
    onUpdated: (GalaxyTarget) -> Unit,
) {
    val context = LocalContext.current
    LaunchedEffect(current.baseUrl, fallbackScheme) {
        val verifier = GalaxyTargetVerifier(httpClient)
        val reachable =
            withContext(Dispatchers.IO) {
                verifier.verify(current).reachable
            }
        if (reachable) return@LaunchedEffect

        val found =
            withTimeoutOrNull(DISCOVERY_WAIT_MS) {
                awaitDiscovery(context, fallbackScheme)
            }.orEmpty()
        val candidate = GalaxyRediscovery.matchingTarget(current, found) ?: return@LaunchedEffect
        val verified =
            withContext(Dispatchers.IO) {
                verifier.verify(candidate).reachable
            }
        if (verified) {
            onUpdated(candidate)
        }
    }
}

private suspend fun awaitDiscovery(
    context: Context,
    fallbackScheme: String,
): List<GalaxyTarget> =
    suspendCancellableCoroutine { continuation ->
        val discovery = AndroidGalaxyDiscovery(context, fallbackScheme)
        val collected = linkedMapOf<String, GalaxyTarget>()
        val handler = Handler(Looper.getMainLooper())
        val finish =
            Runnable {
                if (continuation.isActive) {
                    discovery.stop()
                    continuation.resume(collected.values.toList())
                }
            }
        continuation.invokeOnCancellation {
            handler.removeCallbacks(finish)
            discovery.stop()
        }
        discovery.start(
            object : AndroidGalaxyDiscovery.Listener {
                override fun onTargetsChanged(targets: List<GalaxyTarget>) {
                    targets.forEach { collected[it.baseUrl] = it }
                }

                override fun onError(failure: DiscoveryFailure) {
                    handler.removeCallbacks(finish)
                    if (continuation.isActive) {
                        discovery.stop()
                        continuation.resume(emptyList())
                    }
                }
            },
        )
        handler.postDelayed(finish, DISCOVERY_COLLECT_MS)
    }

private const val DISCOVERY_WAIT_MS = 8_000L
private const val DISCOVERY_COLLECT_MS = 4_000L

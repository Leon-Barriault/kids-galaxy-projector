package com.kidsgalaxy.manager.data

import kotlinx.coroutines.CancellationException
import retrofit2.Response

/** @return what the room answered, also when it refused, or null when it said nothing */
internal suspend fun <T> responseOrNull(request: suspend () -> Response<T>): Response<T>? =
    try {
        request()
    } catch (cancelled: CancellationException) {
        throw cancelled
    } catch (_: Exception) {
        null
    }

/** @return what the room answered, or null when it refused or said nothing */
internal suspend fun <T> answerOrNull(request: suspend () -> Response<T>): T? =
    responseOrNull(request)?.takeIf { it.isSuccessful }?.body()

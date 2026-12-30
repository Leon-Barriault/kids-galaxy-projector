package com.kidsgalaxy.connection

import android.content.Context
import okhttp3.MediaType.Companion.toMediaType
import okhttp3.OkHttpClient
import okhttp3.Request
import okhttp3.RequestBody.Companion.toRequestBody
import java.security.PrivateKey
import java.security.PublicKey
import java.util.Calendar
import java.util.concurrent.TimeUnit

enum class EnrollmentFailure {
    UNKNOWN_CODE,
    WRONG_ROLE,
    EXPIRED,
    USED,
    NETWORK,
    CLOCK,
    SERVER,
}

class EnrollmentException(
    val failure: EnrollmentFailure,
) : Exception(failure.name)

interface TabletIdentityStore {
    fun generate(alias: String): Pair<PrivateKey, PublicKey>

    fun delete(alias: String)
}

internal object AndroidTabletIdentityStore : TabletIdentityStore {
    override fun generate(alias: String): Pair<PrivateKey, PublicKey> = TabletKeyStore.generate(alias)

    override fun delete(alias: String) = TabletKeyStore.delete(alias)
}

/** First-contact enrollment over pinned TLS. */
class EnrollmentClient internal constructor(
    private val store: EnrollmentStore,
    private val keys: TabletIdentityStore,
    private val clientFactory: (QrPayload) -> OkHttpClient,
    private val persistTarget: (QrPayload) -> Unit,
) {
    constructor(context: Context) : this(
        store = EnrollmentStore(context),
        keys = AndroidTabletIdentityStore,
        clientFactory = { payload -> pinnedClient(context, payload) },
        persistTarget = { payload -> remember(context, payload) },
    )

    fun enroll(
        payload: QrPayload,
        expectedRole: String,
        replaceExisting: Boolean,
    ) {
        if (payload.role != expectedRole) {
            throw EnrollmentException(EnrollmentFailure.WRONG_ROLE)
        }
        val year = Calendar.getInstance().get(Calendar.YEAR)
        if (year < 2024 || year > 2100) {
            throw EnrollmentException(EnrollmentFailure.CLOCK)
        }
        if (store.isEnrolled() && !replaceExisting) {
            throw EnrollmentException(EnrollmentFailure.SERVER)
        }
        val workingAlias = store.activeAlias()
        val enrollAlias =
            if (replaceExisting && store.isEnrolled()) {
                EnrollmentAliases.stagingAlias(workingAlias)
            } else {
                workingAlias
            }
        val (privateKey, publicKey) = keys.generate(enrollAlias)
        val csr = CsrFactory.create(privateKey, publicKey)
        val client = clientFactory(payload)
        val body =
            """{"token":${jsonString(payload.token)},"csr":${jsonString(csr)}}"""
                .toRequestBody("application/json".toMediaType())
        val request =
            Request
                .Builder()
                .url(payload.baseUrl() + "api/enroll")
                .post(body)
                .header("Cache-Control", "no-store")
                .build()
        try {
            client.newCall(request).execute().use { response ->
                val text = response.body.string()
                when (response.code) {
                    200 -> {
                        try {
                            keepCard(store, text, payload, publicKey)
                        } catch (error: EnrollmentException) {
                            failStaging(enrollAlias, workingAlias)
                            throw error
                        }
                        store.saveActiveAlias(enrollAlias)
                        persistTarget(payload)
                        if (replaceExisting && workingAlias != enrollAlias) {
                            keys.delete(workingAlias)
                        }
                    }
                    403, 404, 409, 410 -> {
                        failStaging(enrollAlias, workingAlias)
                        throw EnrollmentException(EnrollmentFailure.UNKNOWN_CODE)
                    }
                    429 -> {
                        failStaging(enrollAlias, workingAlias)
                        throw EnrollmentException(EnrollmentFailure.SERVER)
                    }
                    else -> {
                        failStaging(enrollAlias, workingAlias)
                        throw EnrollmentException(EnrollmentFailure.SERVER)
                    }
                }
            }
        } catch (error: EnrollmentException) {
            failStaging(enrollAlias, workingAlias)
            throw error
        } catch (_: Exception) {
            failStaging(enrollAlias, workingAlias)
            throw EnrollmentException(EnrollmentFailure.NETWORK)
        }
    }

    private fun failStaging(
        enrollAlias: String,
        workingAlias: String,
    ) {
        if (enrollAlias != workingAlias) {
            keys.delete(enrollAlias)
        }
    }

    companion object {
        /** Checks the answer of the room, and keeps it only when everything in it is right. */
        internal fun keepCard(
            store: EnrollmentStore,
            answer: String,
            room: QrPayload,
            publicKey: PublicKey,
        ) {
            val certificate = jsonField(answer, "certificate")
            val ca = jsonField(answer, "ca_certificate")
            EnrollmentVerifier.verify(
                certificatePem = certificate,
                caPem = ca,
                expectedFingerprint = room.caFingerprint,
                expectedRole = room.role,
                expectedPublicKey = publicKey,
            )
            store.save(
                certificatePem = certificate,
                caPem = ca,
                enrollmentCaPem = jsonField(answer, "enrollment_ca_certificate", required = false),
            )
        }

        internal fun remember(
            context: Context,
            room: QrPayload,
        ) {
            SharedPreferencesGalaxyTargetStore(context).save(GalaxyTarget.create(room.host, room.baseUrl()))
        }

        internal fun jsonString(value: String): String =
            buildString {
                append('"')
                value.forEach { character ->
                    when (character) {
                        '\\' -> append("\\\\")
                        '"' -> append("\\\"")
                        '\n' -> append("\\n")
                        '\r' -> append("\\r")
                        else -> append(character)
                    }
                }
                append('"')
            }

        internal fun jsonField(
            body: String,
            key: String,
            required: Boolean = true,
        ): String {
            val marker = "\"$key\""
            val keyIndex = body.indexOf(marker)
            if (keyIndex < 0) {
                if (required) {
                    throw EnrollmentException(EnrollmentFailure.SERVER)
                }
                return ""
            }
            val colon = body.indexOf(':', keyIndex + marker.length)
            val startQuote = body.indexOf('"', colon + 1)
            if (colon < 0 || startQuote < 0) {
                throw EnrollmentException(EnrollmentFailure.SERVER)
            }
            val value = StringBuilder()
            var index = startQuote + 1
            while (index < body.length) {
                val character = body[index]
                if (character == '\\' && index + 1 < body.length) {
                    when (val escaped = body[index + 1]) {
                        'n' -> value.append('\n')
                        'r' -> value.append('\r')
                        else -> value.append(escaped)
                    }
                    index += 2
                    continue
                }
                if (character == '"') {
                    return value.toString()
                }
                value.append(character)
                index += 1
            }
            throw EnrollmentException(EnrollmentFailure.SERVER)
        }

        private fun pinnedClient(
            context: Context,
            payload: QrPayload,
        ): OkHttpClient {
            val builder =
                OkHttpClient
                    .Builder()
                    .connectTimeout(8, TimeUnit.SECONDS)
                    .readTimeout(20, TimeUnit.SECONDS)
            PinnedTls.apply(builder, payload.caFingerprint, payload.host)
            builder.dns(
                GalaxyDiscoveryDns(
                    SharedPreferencesGalaxyHostBindingStore(context.applicationContext),
                ),
            )
            return builder.build()
        }
    }
}

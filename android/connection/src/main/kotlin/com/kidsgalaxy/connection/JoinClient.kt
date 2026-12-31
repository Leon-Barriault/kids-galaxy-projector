package com.kidsgalaxy.connection

import android.content.Context
import okhttp3.MediaType.Companion.toMediaType
import okhttp3.OkHttpClient
import okhttp3.Request
import okhttp3.RequestBody.Companion.toRequestBody
import java.security.PublicKey
import java.util.concurrent.TimeUnit

enum class JoinAnswer {
    WAITING,
    LINKED,
    REFUSED,
    GONE,
}

/** What the tablet keeps while an adult compares the number. */
class JoinQuestion internal constructor(
    val number: String,
    internal val id: String,
    internal val word: String,
    internal val room: QrPayload,
    internal val publicKey: PublicKey,
    internal val alias: String,
    internal val client: OkHttpClient,
)

/** The key is made once: a tablet may ask many times before an adult opens the door. */
private class NewIdentity(
    val alias: String,
    keys: TabletIdentityStore,
) {
    val publicKey: PublicKey
    val csr: String

    init {
        val (privateKey, public) = keys.generate(alias)
        publicKey = public
        csr = CsrFactory.create(privateKey, public)
    }
}

/**
 * Asks a room that this tablet found by itself. No code was scanned, so the first contact only
 * learns the certificate of whoever answers. That certificate is part of the number, and every
 * later request must come from the same one.
 */
class JoinClient internal constructor(
    private val store: EnrollmentStore,
    private val keys: TabletIdentityStore,
    private val clientFactory: () -> OkHttpClient.Builder,
    private val persistTarget: (QrPayload) -> Unit,
) {
    constructor(context: Context) : this(
        store = EnrollmentStore(context),
        keys = AndroidTabletIdentityStore,
        clientFactory = {
            OkHttpClient.Builder().dns(
                GalaxyDiscoveryDns(SharedPreferencesGalaxyHostBindingStore(context.applicationContext)),
            )
        },
        persistTarget = { room -> EnrollmentClient.remember(context, room) },
    )

    /** A removed tablet keeps its former key until the new card is here. */
    private val identity by lazy {
        val active = store.activeAlias()
        NewIdentity(if (store.isEnrolled()) EnrollmentAliases.stagingAlias(active) else active, keys)
    }

    /** Null when no adult lets a tablet in now. Throws when nobody answers. */
    fun ask(
        host: String,
        port: Int,
        role: String,
    ): JoinQuestion? {
        val seen = QrPayload(host = host, port = port, caFingerprint = "", role = role, token = "")
        val room = seen.copy(caFingerprint = certificateOf(seen))
        val client = builder().also { PinnedTls.apply(it, room.caFingerprint, host) }.build()
        val csr = identity.csr
        val word = JoinNumber.newWord()
        val question =
            """{"role":${text(role)},"csr":${text(csr)},"commitment":${text(JoinNumber.commitment(word))}}"""
        return client.newCall(post(room, "api/join", question)).execute().use { response ->
            if (response.code != 200) return null
            val answer = response.body.string()
            val roomWord = EnrollmentClient.jsonField(answer, "word")
            JoinQuestion(
                number = JoinNumber.of(role, room.caFingerprint, csr, word, roomWord),
                id = EnrollmentClient.jsonField(answer, "id"),
                word = word,
                room = room,
                publicKey = identity.publicKey,
                alias = identity.alias,
                client = client,
            )
        }
    }

    fun hear(question: JoinQuestion): JoinAnswer {
        val request = post(question.room, "api/join/${question.id}", """{"word":${text(question.word)}}""")
        return question.client.newCall(request).execute().use { response ->
            if (response.code == 404) return JoinAnswer.GONE
            if (response.code != 200) return JoinAnswer.WAITING
            val answer = response.body.string()
            when (EnrollmentClient.jsonField(answer, "state")) {
                "allowed" -> {
                    EnrollmentClient.keepCard(store, answer, question.room, question.publicKey)
                    val former = store.activeAlias()
                    store.saveActiveAlias(question.alias)
                    if (former != question.alias) keys.delete(former)
                    persistTarget(question.room)
                    JoinAnswer.LINKED
                }
                "refused" -> JoinAnswer.REFUSED
                else -> JoinAnswer.WAITING
            }
        }
    }

    private fun certificateOf(room: QrPayload): String {
        var fingerprint = ""
        val client = builder().also { PinnedTls.learn(it, room.host) { seen -> fingerprint = seen } }.build()
        // The path only knows POST. The handshake alone matters here.
        client.newCall(Request.Builder().url(room.baseUrl() + "api/join").build()).execute().close()
        return fingerprint
    }

    private fun builder(): OkHttpClient.Builder =
        clientFactory()
            .connectTimeout(5, TimeUnit.SECONDS)
            .readTimeout(20, TimeUnit.SECONDS)

    private fun post(
        room: QrPayload,
        path: String,
        body: String,
    ): Request =
        Request
            .Builder()
            .url(room.baseUrl() + path)
            .post(body.toRequestBody("application/json".toMediaType()))
            .header("Cache-Control", "no-store")
            .build()

    private fun text(value: String): String = EnrollmentClient.jsonString(value)
}

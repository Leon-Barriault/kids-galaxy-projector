package com.kidsgalaxy.connection

import android.content.Context
import okhttp3.MediaType.Companion.toMediaType
import okhttp3.OkHttpClient
import okhttp3.Request
import okhttp3.RequestBody.Companion.toRequestBody
import org.json.JSONObject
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

/** First-contact enrollment over pinned TLS. */
class EnrollmentClient(
    private val context: Context,
) {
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
        val store = EnrollmentStore(context)
        if (store.isEnrolled() && !replaceExisting) {
            throw EnrollmentException(EnrollmentFailure.SERVER)
        }
        if (replaceExisting) {
            TabletKeyStore.delete()
            store.clear()
        }
        val (privateKey, publicKey) =
            if (TabletKeyStore.hasKey()) {
                val generatedPublic =
                    java.security.KeyStore
                        .getInstance("AndroidKeyStore")
                        .apply { load(null) }
                        .getCertificate(TabletKeyStore.ALIAS)
                        ?.publicKey
                        ?: TabletKeyStore.generate().second
                TabletKeyStore.privateKey() to generatedPublic
            } else {
                TabletKeyStore.generate()
            }
        val csr = CsrFactory.create(privateKey, publicKey)
        val client = pinnedClient(payload)
        val body =
            JSONObject()
                .put("token", payload.token)
                .put("csr", csr)
                .toString()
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
                val text = response.body?.string().orEmpty()
                when (response.code) {
                    200 -> {
                        val json = JSONObject(text)
                        store.save(
                            certificatePem = json.getString("certificate"),
                            caPem = json.getString("ca_certificate"),
                            enrollmentCaPem = json.optString("enrollment_ca_certificate"),
                        )
                    }
                    409 -> throw EnrollmentException(EnrollmentFailure.USED)
                    410 -> throw EnrollmentException(EnrollmentFailure.EXPIRED)
                    404 -> throw EnrollmentException(EnrollmentFailure.UNKNOWN_CODE)
                    429 -> throw EnrollmentException(EnrollmentFailure.SERVER)
                    else -> throw EnrollmentException(EnrollmentFailure.SERVER)
                }
            }
        } catch (error: EnrollmentException) {
            throw error
        } catch (_: Exception) {
            throw EnrollmentException(EnrollmentFailure.NETWORK)
        }
    }

    private fun pinnedClient(payload: QrPayload): OkHttpClient {
        val builder =
            OkHttpClient
                .Builder()
                .connectTimeout(8, TimeUnit.SECONDS)
                .readTimeout(20, TimeUnit.SECONDS)
        PinnedTls.apply(builder, payload.caFingerprint, payload.host)
        builder.dns(
            GalaxyDiscoveryDns(SharedPreferencesGalaxyHostBindingStore(context.applicationContext)),
        )
        return builder.build()
    }
}

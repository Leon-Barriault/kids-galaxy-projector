package com.kidsgalaxy.manager.data

import com.google.gson.annotations.SerializedName
import okhttp3.ResponseBody
import retrofit2.Response
import retrofit2.http.Body
import retrofit2.http.DELETE
import retrofit2.http.GET
import retrofit2.http.POST
import retrofit2.http.PUT
import retrofit2.http.Path
import retrofit2.http.Query

data class PlanetDto(
    @SerializedName("id") val id: String,
    @SerializedName("name") val name: String,
    @SerializedName("url") val url: String,
    @SerializedName("timestamp") val timestamp: Double? = null,
    @SerializedName("has_planet") val hasPlanet: Boolean? = null,
    @SerializedName("style") val style: String = "classic",
)

data class PlanetListResponse(
    @SerializedName("planets") val planets: List<PlanetDto>,
)

data class DeleteResponse(
    @SerializedName("status") val status: String,
    @SerializedName("planet_id") val planetId: String? = null,
    @SerializedName("name") val name: String? = null,
)

data class ClearResponse(
    @SerializedName("status") val status: String,
    @SerializedName("removed") val removed: Int = 0,
)

data class ClearNamesResponse(
    @SerializedName("status") val status: String,
    @SerializedName("planets") val planets: Int = 0,
)

/** Every sky that the room knows, in its own order. */
internal val GalaxyThemes =
    listOf(
        "default",
        "halloween",
        "easter",
        "christmas",
        "remembrance-day",
        "canada-day",
        "fete-nationale",
        "thanksgiving",
        "new-year",
        "family-day",
        "valentine",
        "saint-patrick",
        "birthday",
        "night-sky",
    )

/** One sky for one day, with a few words for the wall. The room says which day it is there. */
data class OneDaySkyDto(
    @SerializedName("theme") val theme: String,
    @SerializedName("words") val words: String = "",
    @SerializedName("day") val day: String? = null,
)

data class BehaviorSettingsDto(
    @SerializedName("mode") val mode: String = "auto",
    @SerializedName("manual_theme") val manualTheme: String = "default",
    @SerializedName("region") val region: String = "ca-qc",
    @SerializedName("planet_speed") val planetSpeed: Double = 1.0,
    @SerializedName("ambient_effects") val ambientEffects: Boolean = true,
    @SerializedName("projector_language") val projectorLanguage: String = "en",
    @SerializedName("asteroid_belt_enabled") val asteroidBeltEnabled: Boolean = false,
    @SerializedName("comets_enabled") val cometsEnabled: Boolean = false,
    @SerializedName("comet_frequency") val cometFrequency: String = "normal",
    @SerializedName("flyby_asteroids_enabled") val flybyAsteroidsEnabled: Boolean = false,
    @SerializedName("flyby_frequency") val flybyFrequency: String = "normal",
    /** "classic" or "front-view". Older servers omit it, which reads as classic. */
    @SerializedName("planet_rendering") val planetRendering: String = "classic",
    @SerializedName("calm_mode") val calmMode: Boolean = true,
    @SerializedName("clean_wall") val cleanWall: Boolean = false,
    @SerializedName("planet_visits") val planetVisits: Boolean = true,
    @SerializedName("newest_name_seconds") val newestNameSeconds: Int = 30,
    @SerializedName("enabled_themes") val enabledThemes: List<String> = GalaxyThemes,
    /** It wins over the calendar and over the sky chosen by hand. At midnight the room forgets it. */
    @SerializedName("today_only") val todayOnly: OneDaySkyDto? = null,
)

data class RoomHealthErrorDto(
    @SerializedName("status_code") val statusCode: Int = 0,
    @SerializedName("path") val path: String = "",
    @SerializedName("recorded_at") val recordedAt: Double = 0.0,
)

data class RoomHealthDto(
    @SerializedName("server_reachable") val serverReachable: Boolean = false,
    @SerializedName("wall_connected") val wallConnected: Boolean = false,
    @SerializedName("wall_listeners") val wallListeners: Int = 0,
    @SerializedName("kid_tablets") val kidTablets: Int = 0,
    @SerializedName("manager_tablets") val managerTablets: Int = 0,
    @SerializedName("recent_errors") val recentErrors: List<RoomHealthErrorDto> = emptyList(),
)

/** What the wall does now. With the calendar, the sky is not the one of the settings. */
data class EffectiveBehaviorDto(
    @SerializedName("theme") val theme: String = "default",
)

/** One holiday, the next time it comes: the first and the last day on which it has the wall. */
data class HolidayDto(
    @SerializedName("theme") val theme: String,
    @SerializedName("from") val from: String,
    @SerializedName("until") val until: String,
)

data class CalendarDto(
    /** What the wall shows by the calendar, or null for an everyday sky. */
    @SerializedName("now") val now: HolidayDto? = null,
    @SerializedName("next") val next: HolidayDto? = null,
    @SerializedName("holidays") val holidays: List<HolidayDto> = emptyList(),
)

data class BehaviorStateDto(
    @SerializedName("settings") val settings: BehaviorSettingsDto,
    @SerializedName("effective") val effective: EffectiveBehaviorDto? = null,
    /** An older room does not say it. */
    @SerializedName("calendar") val calendar: CalendarDto? = null,
)

interface ManagerApi {
    @GET("api/planets")
    suspend fun listPlanets(
        @Query("limit") limit: Int = 30,
    ): Response<PlanetListResponse>

    /** The planets the wall shows now: the newest ones. */
    @GET("api/scene")
    suspend fun scene(): Response<PlanetListResponse>

    /** The planet as the wall shows it. The server draws a stand-in until the wall has sent its own. */
    @GET("api/admin/planets/{id}/preview.png")
    suspend fun planetPicture(
        @Path("id") id: String,
    ): Response<ResponseBody>

    @GET("api/admin/planets/{id}/print.pdf")
    suspend fun printPdf(
        @Path("id") id: String,
    ): Response<ResponseBody>

    @GET("api/admin/planets/{id}/model.stl")
    suspend fun exportStl(
        @Path("id") id: String,
        @Query("diameter_mm") diameterMm: Double = 80.0,
    ): Response<ResponseBody>

    @DELETE("api/planets/{id}")
    suspend fun deletePlanet(
        @Path("id") id: String,
    ): Response<DeleteResponse>

    /** Empties the whole gallery. The server publishes one clear event. */
    @DELETE("api/planets")
    suspend fun clearPlanets(): Response<ClearResponse>

    /** Blanks planet names and keeps the drawings. A second call is safe. */
    @POST("api/planets/clear-names")
    suspend fun clearPlanetNames(): Response<ClearNamesResponse>

    @GET("api/behavior")
    suspend fun getBehavior(): Response<BehaviorStateDto>

    @PUT("api/behavior")
    suspend fun updateBehavior(
        @Body settings: BehaviorSettingsDto,
    ): Response<BehaviorStateDto>

    @GET("api/admin/room-health")
    suspend fun roomHealth(): Response<RoomHealthDto>

    @GET("api/admin/tablets")
    suspend fun tablets(): Response<TabletListDto>

    @POST("api/admin/tablets/enroll-tokens")
    suspend fun mintEnrollToken(
        @Body body: MintTokenDto,
    ): Response<MintedTokenDto>

    @DELETE("api/admin/tablets/enroll-tokens")
    suspend fun cancelEnrollTokens(
        @Query("role") role: String? = null,
    ): Response<ResponseBody>

    @POST("api/admin/tablets/{id}/remove")
    suspend fun removeTablet(
        @Path("id") id: String,
    ): Response<TabletStatusDto>

    @DELETE("api/admin/tablets/removed")
    suspend fun forgetRemovedTablets(): Response<ForgottenDto>

    @POST("api/admin/tablets/{id}/relink")
    suspend fun relinkTablet(
        @Path("id") id: String,
    ): Response<MintedTokenDto>

    /** Tablets of this kind may ask to join for a little longer. An older room answers 404. */
    @POST("api/admin/join")
    suspend fun watchForTablets(
        @Body body: JoinWatchDto,
    ): Response<JoinRequestsDto>

    @POST("api/admin/join/{id}/allow")
    suspend fun allowTablet(
        @Path("id") id: String,
    ): Response<ResponseBody>

    @POST("api/admin/join/{id}/refuse")
    suspend fun refuseTablet(
        @Path("id") id: String,
    ): Response<ResponseBody>

    /** What the room can give to a new tablet now. An older room answers 404. */
    @GET("api/admin/apps")
    suspend fun sharedApps(): Response<SharedAppsDto>

    /** Opens the link to one app. It closes by itself. */
    @POST("api/admin/apps/{role}/link")
    suspend fun shareApp(
        @Path("role") role: String,
    ): Response<AppLinkDto>

    @DELETE("api/admin/apps/{role}/link")
    suspend fun stopSharing(
        @Path("role") role: String,
    ): Response<ResponseBody>

    @GET("api/admin/wifi")
    suspend fun wifiCode(): Response<WifiCodeDto>

    @PUT("api/admin/wifi")
    suspend fun rememberWifi(
        @Body wifi: WifiDto,
    ): Response<WifiCodeDto>
}

data class SharedAppsDto(
    /** By role: "kid" and "manager". */
    @SerializedName("apps") val apps: Map<String, SharedAppDto> = emptyMap(),
    @SerializedName("wifi_name") val wifiName: String? = null,
)

data class SharedAppDto(
    @SerializedName("version") val version: String? = null,
    @SerializedName("size") val size: Long? = null,
    /** Why this app cannot be shared, in the language of this tablet. */
    @SerializedName("problem") val problem: String? = null,
    @SerializedName("link") val link: OpenLinkDto? = null,
)

data class OpenLinkDto(
    @SerializedName("seconds_left") val secondsLeft: Int = 0,
    @SerializedName("downloads") val downloads: Int = 0,
)

data class AppLinkDto(
    @SerializedName("url") val url: String,
    @SerializedName("qr_png_base64") val qrPngBase64: String,
    @SerializedName("ttl_seconds") val ttlSeconds: Int,
)

data class WifiDto(
    @SerializedName("name") val name: String,
    @SerializedName("password") val password: String,
)

data class WifiCodeDto(
    @SerializedName("name") val name: String,
    @SerializedName("qr_png_base64") val qrPngBase64: String,
)

/** What the room says when it refuses, in the language of this tablet. */
data class RefusalDto(
    @SerializedName("detail") val detail: String? = null,
)

data class TabletListDto(
    @SerializedName("tablets") val tablets: List<TabletDto> = emptyList(),
)

data class TabletDto(
    @SerializedName("tablet_id") val tabletId: String,
    @SerializedName("role") val role: String,
    @SerializedName("name") val name: String,
    @SerializedName("status") val status: String,
    @SerializedName("serial") val serial: String = "",
    /** An older room does not say this. */
    @SerializedName("in_use") val inUse: Boolean? = null,
    @SerializedName("last_seen_at") val lastSeenAt: String? = null,
    /** The name that the owner gave to the device. */
    @SerializedName("device_name") val deviceName: String? = null,
) {
    val isLinked: Boolean get() = status == "linked"
}

data class ForgottenDto(
    @SerializedName("forgotten") val forgotten: Int = 0,
)

data class JoinWatchDto(
    @SerializedName("role") val role: String,
)

data class JoinRequestsDto(
    @SerializedName("requests") val requests: List<JoinRequestDto> = emptyList(),
)

/** A tablet that waits for an adult. It shows the same number. */
data class JoinRequestDto(
    @SerializedName("id") val id: String,
    @SerializedName("number") val number: String,
)

data class MintTokenDto(
    @SerializedName("role") val role: String,
)

data class MintedTokenDto(
    @SerializedName("token") val token: String,
    @SerializedName("role") val role: String,
    @SerializedName("ttl_seconds") val ttlSeconds: Int,
    @SerializedName("qr_png_base64") val qrPngBase64: String,
    @SerializedName("qr_payload") val qrPayload: String,
)

data class TabletStatusDto(
    @SerializedName("tablet_id") val tabletId: String,
    @SerializedName("status") val status: String,
)

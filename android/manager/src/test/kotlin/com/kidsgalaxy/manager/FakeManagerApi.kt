package com.kidsgalaxy.manager

import com.kidsgalaxy.manager.data.AppLinkDto
import com.kidsgalaxy.manager.data.BehaviorSettingsDto
import com.kidsgalaxy.manager.data.BehaviorStateDto
import com.kidsgalaxy.manager.data.CalendarDto
import com.kidsgalaxy.manager.data.ClearNamesResponse
import com.kidsgalaxy.manager.data.ClearResponse
import com.kidsgalaxy.manager.data.DeleteResponse
import com.kidsgalaxy.manager.data.EffectiveBehaviorDto
import com.kidsgalaxy.manager.data.ForgottenDto
import com.kidsgalaxy.manager.data.HolidayDto
import com.kidsgalaxy.manager.data.JoinRequestDto
import com.kidsgalaxy.manager.data.JoinRequestsDto
import com.kidsgalaxy.manager.data.JoinWatchDto
import com.kidsgalaxy.manager.data.ManagerApi
import com.kidsgalaxy.manager.data.MintTokenDto
import com.kidsgalaxy.manager.data.MintedTokenDto
import com.kidsgalaxy.manager.data.OpenLinkDto
import com.kidsgalaxy.manager.data.PlanetDto
import com.kidsgalaxy.manager.data.PlanetExports
import com.kidsgalaxy.manager.data.PlanetListResponse
import com.kidsgalaxy.manager.data.RoomHealthDto
import com.kidsgalaxy.manager.data.SharedAppDto
import com.kidsgalaxy.manager.data.SharedAppsDto
import com.kidsgalaxy.manager.data.TabletDto
import com.kidsgalaxy.manager.data.TabletListDto
import com.kidsgalaxy.manager.data.TabletStatusDto
import com.kidsgalaxy.manager.data.WifiCodeDto
import com.kidsgalaxy.manager.data.WifiDto
import okhttp3.Headers
import okhttp3.MediaType.Companion.toMediaType
import okhttp3.ResponseBody
import okhttp3.ResponseBody.Companion.toResponseBody
import retrofit2.Response
import java.io.IOException

class FakeManagerApi : ManagerApi {
    var planets: List<PlanetDto> = emptyList()
    var listCode: Int = 200
    var deleteCode: Int = 200
    var clearCode: Int = 200
    var namesCode: Int = 200
    var behaviorCode: Int = 200
    var updateBehaviorCode: Int = 200
    var throwOnList: Boolean = false

    /** How many of the newest planets the wall shows. */
    var placesOnWall: Int = 12
    var behavior: BehaviorSettingsDto = BehaviorSettingsDto()
    var themeToday: String = "christmas"

    /** The holidays of Québec, on a day in December. */
    var calendar: CalendarDto = calendarInDecember()

    /** What happens while an answer is on its way. */
    var beforeListAnswer: suspend () -> Unit = {}
    var beforeBehaviorAnswer: suspend () -> Unit = {}
    val sentBehaviors = mutableListOf<BehaviorSettingsDto>()

    /** The wall's pictures by planet. For the others the server draws a stand-in. */
    var finishedPictures: Map<String, ByteArray> = emptyMap()
    val askedPictures = mutableListOf<String>()
    var tablets: List<TabletDto> = emptyList()
    var throwOnTablets: Boolean = false
    var removeTabletCode: Int = 200
    val cancelledRoles = mutableListOf<String?>()
    var printResponse: Response<ResponseBody> = Response.success(pdfBytes().toResponseBody(PDF))
    var stlResponse: Response<ResponseBody> = Response.success(stlBytes().toResponseBody(STL))
    var lastDeletedId: String? = null
    var lastPrintId: String? = null
    var lastStlId: String? = null
    var mintFailure: MintFailure? = null
    var lastMintRole: String? = null
    var lastRelinkId: String? = null
    var mintCalls: Int = 0
    var relinkCalls: Int = 0
    var relinkRole: String = "kid"
    var throwOnMint: Exception? = null
    var beforeMintAnswer: suspend () -> Unit = {}

    /** The app files in the room, by role. */
    var apps: Map<String, SharedAppDto> =
        mapOf(
            "kid" to SharedAppDto(version = "1.3.0", size = 9_400_000),
            "manager" to SharedAppDto(version = "1.3.0", size = 7_100_000),
        )
    var wifi: WifiDto? = null

    /** The room is older than this app: it knows no links, no Wi-Fi and no dates of the holidays. */
    var isOlder: Boolean = false
    var throwOnSharing: Boolean = false

    /** The tablets that wait for an adult, by role. */
    var asking: Map<String, List<JoinRequestDto>> = emptyMap()
    var beforeWatchAnswer: suspend () -> Unit = {}
    var beforeDecideAnswer: suspend () -> Unit = {}
    val watchedRoles = mutableListOf<String>()
    val allowed = mutableListOf<String>()
    val refused = mutableListOf<String>()

    /** Why the room opens no link, keeps no Wi-Fi and lets no tablet in. */
    var refusal: String? = null
    var beforeAppsAnswer: suspend () -> Unit = {}
    var beforeLinkAnswer: suspend () -> Unit = {}
    val stoppedRoles = mutableListOf<String>()
    var codePicture: String = TINY_PNG
    var roomHealthCode: Int = 200
    var roomHealth: RoomHealthDto =
        RoomHealthDto(
            serverReachable = true,
            wallConnected = true,
            wallListeners = 1,
            kidTablets = 1,
            managerTablets = 1,
        )

    override suspend fun listPlanets(limit: Int): Response<PlanetListResponse> {
        if (throwOnList) error("network down")
        val answer = PlanetListResponse(planets)
        beforeListAnswer()
        return if (listCode in 200..299) {
            Response.success(answer)
        } else {
            Response.error(listCode, "{}".toResponseBody(JSON))
        }
    }

    override suspend fun scene(): Response<PlanetListResponse> =
        Response.success(PlanetListResponse(planets.take(placesOnWall)))

    override suspend fun planetPicture(id: String): Response<ResponseBody> {
        askedPictures += id
        val finished = finishedPictures[id]
        val source = if (finished == null) "fallback" else "webgl"
        return Response.success(
            (finished ?: "stand-in of $id".encodeToByteArray()).toResponseBody(PNG),
            Headers.headersOf("X-Kids-Galaxy-Render-Source", source),
        )
    }

    override suspend fun printPdf(id: String): Response<ResponseBody> {
        lastPrintId = id
        return printResponse
    }

    override suspend fun exportStl(
        id: String,
        diameterMm: Double,
    ): Response<ResponseBody> {
        lastStlId = id
        return stlResponse
    }

    override suspend fun deletePlanet(id: String): Response<DeleteResponse> {
        lastDeletedId = id
        return if (deleteCode in 200..299) {
            val name = planets.firstOrNull { it.id == id }?.name
            planets = planets.filterNot { it.id == id }
            Response.success(DeleteResponse(status = "deleted", planetId = id, name = name))
        } else {
            Response.error(deleteCode, "{}".toResponseBody(JSON))
        }
    }

    override suspend fun clearPlanets(): Response<ClearResponse> =
        if (clearCode in 200..299) {
            val removed = planets.size
            planets = emptyList()
            Response.success(ClearResponse(status = "cleared", removed = removed))
        } else {
            Response.error(clearCode, "{}".toResponseBody(JSON))
        }

    override suspend fun clearPlanetNames(): Response<ClearNamesResponse> =
        if (namesCode in 200..299) {
            planets = planets.map { it.copy(name = "") }
            Response.success(ClearNamesResponse(status = "cleared", planets = planets.size))
        } else {
            Response.error(namesCode, "{}".toResponseBody(JSON))
        }

    override suspend fun getBehavior(): Response<BehaviorStateDto> =
        if (behaviorCode in 200..299) {
            Response.success(behaviorState())
        } else {
            Response.error(behaviorCode, "{}".toResponseBody(JSON))
        }

    override suspend fun tablets(): Response<TabletListDto> {
        if (throwOnTablets) throw IOException("network down")
        return Response.success(TabletListDto(tablets))
    }

    override suspend fun cancelEnrollTokens(role: String?): Response<ResponseBody> {
        cancelledRoles += role
        return Response.success("{}".toResponseBody(JSON))
    }

    override suspend fun mintEnrollToken(body: MintTokenDto): Response<MintedTokenDto> {
        mintCalls += 1
        lastMintRole = body.role
        return mintedResponse(body.role)
    }

    override suspend fun removeTablet(id: String): Response<TabletStatusDto> {
        if (throwOnTablets) throw IOException("network down")
        if (removeTabletCode !in 200..299) return Response.error(removeTabletCode, "{}".toResponseBody(JSON))
        tablets = tablets.map { if (it.tabletId == id) it.copy(status = "removed") else it }
        return Response.success(TabletStatusDto(id, "removed"))
    }

    override suspend fun forgetRemovedTablets(): Response<ForgottenDto> {
        if (throwOnTablets) throw IOException("network down")
        val before = tablets.size
        tablets = tablets.filter { it.isLinked }
        return Response.success(ForgottenDto(before - tablets.size))
    }

    override suspend fun relinkTablet(id: String): Response<MintedTokenDto> {
        relinkCalls += 1
        lastRelinkId = id
        return mintedResponse(relinkRole)
    }

    override suspend fun watchForTablets(body: JoinWatchDto): Response<JoinRequestsDto> {
        if (isOlder) return Response.error(404, "{}".toResponseBody(JSON))
        watchedRoles += body.role
        val answer = JoinRequestsDto(asking[body.role].orEmpty())
        beforeWatchAnswer()
        return Response.success(answer)
    }

    override suspend fun allowTablet(id: String): Response<ResponseBody> = decide(id, allowed)

    override suspend fun refuseTablet(id: String): Response<ResponseBody> = decide(id, refused)

    private suspend fun decide(
        id: String,
        answers: MutableList<String>,
    ): Response<ResponseBody> {
        if (isOlder) return Response.error(404, "{}".toResponseBody(JSON))
        return unlessRefused {
            answers += id
            asking = asking.mapValues { (_, waiting) -> waiting.filter { it.id != id } }
            beforeDecideAnswer()
            "{}".toResponseBody(JSON)
        }
    }

    override suspend fun sharedApps(): Response<SharedAppsDto> {
        if (throwOnSharing) throw IOException("network down")
        if (isOlder) return Response.error(404, "{}".toResponseBody(JSON))
        val answer = SharedAppsDto(apps, wifi?.name)
        beforeAppsAnswer()
        return Response.success(answer)
    }

    override suspend fun shareApp(role: String): Response<AppLinkDto> =
        unlessRefused {
            beforeLinkAnswer()
            setLink(role, OpenLinkDto(secondsLeft = 600))
            AppLinkDto(url = "http://192.168.0.20:8443/get/example", qrPngBase64 = codePicture, ttlSeconds = 600)
        }

    override suspend fun stopSharing(role: String): Response<ResponseBody> {
        stoppedRoles += role
        setLink(role, null)
        return Response.success("{}".toResponseBody(JSON))
    }

    override suspend fun wifiCode(): Response<WifiCodeDto> {
        val name = wifi?.name ?: return Response.error(404, "{}".toResponseBody(JSON))
        return Response.success(WifiCodeDto(name, codePicture))
    }

    override suspend fun rememberWifi(wifi: WifiDto): Response<WifiCodeDto> =
        unlessRefused {
            this.wifi = wifi
            WifiCodeDto(wifi.name, codePicture)
        }

    /** A phone gets the app over the open link. */
    fun download(role: String) {
        val link = checkNotNull(apps.getValue(role).link)
        setLink(role, link.copy(downloads = link.downloads + 1))
    }

    fun setLink(
        role: String,
        link: OpenLinkDto?,
    ) {
        apps = apps + (role to apps.getValue(role).copy(link = link))
    }

    private suspend fun <T> unlessRefused(answer: suspend () -> T): Response<T> {
        if (throwOnSharing) throw IOException("network down")
        val reason = refusal ?: return Response.success(answer())
        return Response.error(409, """{"detail":"$reason"}""".toResponseBody(JSON))
    }

    private suspend fun mintedResponse(role: String): Response<MintedTokenDto> {
        beforeMintAnswer()
        throwOnMint?.let { throw it }
        return when (val failure = mintFailure) {
            is MintFailure.Http -> mintFailureResponse(failure)
            MintFailure.Network -> throw IOException("network down")
            null ->
                Response.success(
                    MintedTokenDto(
                        token = "token",
                        role = role,
                        ttlSeconds = 300,
                        qrPngBase64 = codePicture,
                        qrPayload = "KG1",
                    ),
                )
        }
    }

    override suspend fun roomHealth(): Response<RoomHealthDto> =
        if (roomHealthCode in 200..299) {
            Response.success(roomHealth)
        } else {
            Response.error(roomHealthCode, "{}".toResponseBody(JSON))
        }

    override suspend fun updateBehavior(settings: BehaviorSettingsDto): Response<BehaviorStateDto> {
        sentBehaviors += settings
        beforeBehaviorAnswer()
        if (updateBehaviorCode !in 200..299) {
            return Response.error(updateBehaviorCode, "{}".toResponseBody(JSON))
        }
        behavior = settings
        return Response.success(behaviorState())
    }

    /** The sky for one day wins, then the one chosen by hand. */
    private fun behaviorState(): BehaviorStateDto {
        val byHand = if (behavior.mode == "manual") behavior.manualTheme else themeToday
        return BehaviorStateDto(
            settings = behavior,
            effective = EffectiveBehaviorDto(behavior.todayOnly?.theme ?: byHand),
            calendar = if (isOlder) null else calendar,
        )
    }

    companion object {
        val JSON = "application/json".toMediaType()
        val PNG = "image/png".toMediaType()
        val PDF = "application/pdf".toMediaType()
        val STL = "model/stl".toMediaType()

        const val TINY_PNG =
            "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mP8z8BQDwAEhQGAhKmMIQAAAABJRU5ErkJggg=="

        fun calendarInDecember(): CalendarDto {
            val christmas = HolidayDto("christmas", from = "2026-12-01", until = "2026-12-26")
            val newYear = HolidayDto("new-year", from = "2026-12-27", until = "2027-01-06")
            return CalendarDto(
                now = christmas,
                next = newYear,
                holidays =
                    listOf(
                        christmas,
                        newYear,
                        HolidayDto("valentine", from = "2027-02-07", until = "2027-02-14"),
                        HolidayDto("saint-patrick", from = "2027-03-10", until = "2027-03-17"),
                        HolidayDto("easter", from = "2027-03-14", until = "2027-03-29"),
                        HolidayDto("fete-nationale", from = "2027-06-17", until = "2027-06-24"),
                        HolidayDto("canada-day", from = "2027-06-25", until = "2027-07-02"),
                        HolidayDto("thanksgiving", from = "2027-10-04", until = "2027-10-11"),
                        HolidayDto("halloween", from = "2027-10-15", until = "2027-11-01"),
                        HolidayDto("remembrance-day", from = "2027-11-08", until = "2027-11-11"),
                    ),
            )
        }

        fun pdfBytes(): ByteArray = "%PDF-1.4 fake-print".encodeToByteArray()

        fun stlBytes(triangles: Int = 1): ByteArray {
            val bytes = ByteArray(84 + triangles * 50)
            bytes[80] = (triangles and 0xff).toByte()
            bytes[81] = ((triangles shr 8) and 0xff).toByte()
            bytes[82] = ((triangles shr 16) and 0xff).toByte()
            bytes[83] = ((triangles shr 24) and 0xff).toByte()
            return bytes
        }
    }
}

/** A file of src/test/resources. */
internal fun testFile(name: String): ByteArray =
    checkNotNull(FakeManagerApi::class.java.getResourceAsStream("/$name")).use { it.readBytes() }

class FakePlanetExports : PlanetExports {
    var printBytes: ByteArray = FakeManagerApi.pdfBytes()
    var stlBytes: ByteArray = FakeManagerApi.stlBytes()
    var printError: Exception? = null
    var stlError: Exception? = null
    var lastPrintId: String? = null
    var lastStlId: String? = null

    override suspend fun printPdf(planetId: String): ByteArray {
        lastPrintId = planetId
        printError?.let { throw it }
        return printBytes
    }

    override suspend fun stl(
        planetId: String,
        diameterMm: Double,
    ): ByteArray {
        lastStlId = planetId
        stlError?.let { throw it }
        return stlBytes
    }
}

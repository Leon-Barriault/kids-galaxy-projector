package com.kidsgalaxy.manager

import com.kidsgalaxy.manager.data.BehaviorSettingsDto
import com.kidsgalaxy.manager.data.BehaviorStateDto
import com.kidsgalaxy.manager.data.ClearNamesResponse
import com.kidsgalaxy.manager.data.ClearResponse
import com.kidsgalaxy.manager.data.DeleteResponse
import com.kidsgalaxy.manager.data.ManagerApi
import com.kidsgalaxy.manager.data.MintTokenDto
import com.kidsgalaxy.manager.data.MintedTokenDto
import com.kidsgalaxy.manager.data.PlanetDto
import com.kidsgalaxy.manager.data.PlanetExports
import com.kidsgalaxy.manager.data.PlanetListResponse
import com.kidsgalaxy.manager.data.RoomHealthDto
import com.kidsgalaxy.manager.data.TabletListDto
import com.kidsgalaxy.manager.data.TabletStatusDto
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
    var behavior: BehaviorSettingsDto = BehaviorSettingsDto()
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
        return if (listCode in 200..299) {
            Response.success(PlanetListResponse(planets))
        } else {
            Response.error(listCode, "{}".toResponseBody(JSON))
        }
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
            Response.success(BehaviorStateDto(behavior))
        } else {
            Response.error(behaviorCode, "{}".toResponseBody(JSON))
        }

    override suspend fun tablets(): Response<TabletListDto> = Response.success(TabletListDto())

    override suspend fun cancelEnrollTokens(role: String?): Response<ResponseBody> =
        Response.success("{}".toResponseBody(JSON))

    override suspend fun mintEnrollToken(body: MintTokenDto): Response<MintedTokenDto> {
        mintCalls += 1
        lastMintRole = body.role
        return mintedResponse(body.role)
    }

    override suspend fun removeTablet(id: String): Response<TabletStatusDto> =
        Response.success(TabletStatusDto(id, "removed"))

    override suspend fun relinkTablet(id: String): Response<MintedTokenDto> {
        relinkCalls += 1
        lastRelinkId = id
        return mintedResponse(relinkRole)
    }

    private fun mintedResponse(role: String): Response<MintedTokenDto> {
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
                        qrPngBase64 = TINY_PNG,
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

    override suspend fun updateBehavior(settings: BehaviorSettingsDto): Response<BehaviorStateDto> =
        if (updateBehaviorCode in 200..299) {
            behavior = settings
            Response.success(BehaviorStateDto(settings))
        } else {
            Response.error(updateBehaviorCode, "{}".toResponseBody(JSON))
        }

    companion object {
        val JSON = "application/json".toMediaType()
        val PDF = "application/pdf".toMediaType()
        val STL = "model/stl".toMediaType()

        const val TINY_PNG =
            "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mP8z8BQDwAEhQGAhKmMIQAAAABJRU5ErkJggg=="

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

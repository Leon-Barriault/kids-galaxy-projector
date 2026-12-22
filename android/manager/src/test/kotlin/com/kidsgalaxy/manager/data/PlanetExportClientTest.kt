package com.kidsgalaxy.manager.data

import com.kidsgalaxy.manager.FakeManagerApi
import kotlinx.coroutines.test.runTest
import okhttp3.ResponseBody.Companion.toResponseBody
import org.junit.Assert.assertArrayEquals
import org.junit.Assert.assertEquals
import org.junit.Assert.assertTrue
import org.junit.Assert.fail
import org.junit.Test
import retrofit2.Response

class PlanetExportClientTest {
    @Test
    fun `printPdf returns PDF bytes from the print API`() =
        runTest {
            val api = FakeManagerApi()
            val client = PlanetExportClient(printApi = api, stlApi = api)

            val bytes = client.printPdf("planet-1")

            assertEquals("planet-1", api.lastPrintId)
            assertArrayEquals(FakeManagerApi.pdfBytes(), bytes)
        }

    @Test
    fun `printPdf rejects HTTP failures`() =
        runTest {
            val api =
                FakeManagerApi().apply {
                    printResponse = Response.error(403, "{}".toResponseBody(FakeManagerApi.JSON))
                }
            val client = PlanetExportClient(printApi = api, stlApi = api)

            try {
                client.printPdf("planet-1")
                fail("expected HTTP failure")
            } catch (error: PlanetExportHttpException) {
                assertEquals(403, error.statusCode)
            }
        }

    @Test
    fun `printPdf rejects a payload that is not a PDF`() =
        runTest {
            val api =
                FakeManagerApi().apply {
                    printResponse =
                        Response.success(
                            "not-a-pdf".encodeToByteArray().toResponseBody(FakeManagerApi.PDF),
                        )
                }
            val client = PlanetExportClient(printApi = api, stlApi = api)

            try {
                client.printPdf("planet-1")
                fail("expected invalid PDF")
            } catch (error: PlanetExportPayloadException) {
                assertEquals("Print", error.exportName)
            }
        }

    @Test
    fun `stl returns a structurally valid binary mesh`() =
        runTest {
            val api = FakeManagerApi()
            val client = PlanetExportClient(printApi = api, stlApi = api)

            val bytes = client.stl("planet-2")

            assertEquals("planet-2", api.lastStlId)
            assertArrayEquals(FakeManagerApi.stlBytes(), bytes)
        }

    @Test
    fun `stl rejects HTTP failures`() =
        runTest {
            val api =
                FakeManagerApi().apply {
                    stlResponse = Response.error(500, "{}".toResponseBody(FakeManagerApi.JSON))
                }
            val client = PlanetExportClient(printApi = api, stlApi = api)

            try {
                client.stl("planet-2")
                fail("expected HTTP failure")
            } catch (error: PlanetExportHttpException) {
                assertEquals(500, error.statusCode)
            }
        }

    @Test
    fun `stl rejects a truncated mesh`() =
        runTest {
            val api =
                FakeManagerApi().apply {
                    stlResponse = Response.success(ByteArray(20).toResponseBody(FakeManagerApi.STL))
                }
            val client = PlanetExportClient(printApi = api, stlApi = api)

            try {
                client.stl("planet-2")
                fail("expected invalid STL")
            } catch (error: PlanetExportPayloadException) {
                assertEquals("STL", error.exportName)
                assertTrue(error.message!!.contains("binary STL"))
            }
        }
}

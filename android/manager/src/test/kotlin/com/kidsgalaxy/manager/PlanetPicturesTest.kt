package com.kidsgalaxy.manager

import androidx.compose.ui.graphics.ImageBitmap
import com.kidsgalaxy.manager.data.PlanetDto
import kotlinx.coroutines.test.runTest
import org.junit.Assert.assertEquals
import org.junit.Assert.assertTrue
import org.junit.Test
import org.junit.runner.RunWith
import org.robolectric.RobolectricTestRunner
import org.robolectric.annotation.GraphicsMode

@RunWith(RobolectricTestRunner::class)
@GraphicsMode(GraphicsMode.Mode.NATIVE)
class PlanetPicturesTest {
    private val api = FakeManagerApi()
    private var now = 0L

    /** A picture as wide as its text is long tells one from the other. */
    private val pictures =
        PlanetPictures(
            api = api,
            decode = { bytes -> PlanetPhoto(ImageBitmap(width = bytes.size, height = 1), reach = 1f) },
            now = { now },
        )

    private val nova = PlanetDto(id = "nova", name = "Nova", url = "/uploads/nova.png")
    private val lava = PlanetDto(id = "lava", name = "Lava", url = "/uploads/lava.png")

    private fun widthOf(planet: PlanetDto): Int? =
        pictures.all.value[planet.id]
            ?.picture
            ?.width

    @Test
    fun `every planet gets its picture once`() =
        runTest {
            api.finishedPictures = mapOf("nova" to ByteArray(5), "lava" to ByteArray(7))

            pictures.load(listOf(nova, lava))
            now += 3_600_000
            pictures.load(listOf(nova, lava))

            assertEquals(listOf("nova", "lava"), api.askedPictures)
            assertEquals(5, widthOf(nova))
            assertEquals(7, widthOf(lava))
        }

    @Test
    fun `a stand-in is asked for again until the wall has sent the picture`() =
        runTest {
            pictures.load(listOf(nova))
            assertTrue("nova" in pictures.all.value)

            // Not at every look: the server draws a stand-in each time.
            now += 5_000
            pictures.load(listOf(nova))
            assertEquals(1, api.askedPictures.size)

            now += 1_000
            pictures.load(listOf(nova))
            assertEquals(2, api.askedPictures.size)

            // The second wait is twice as long as the first.
            now += 11_000
            pictures.load(listOf(nova))
            assertEquals(2, api.askedPictures.size)

            api.finishedPictures = mapOf("nova" to ByteArray(5))
            now += 1_000
            pictures.load(listOf(nova))
            assertEquals(3, api.askedPictures.size)
            assertEquals(5, widthOf(nova))

            now += 3_600_000
            pictures.load(listOf(nova))
            assertEquals(3, api.askedPictures.size)
        }

    @Test
    fun `nothing stays of a planet that has left`() =
        runTest {
            api.finishedPictures = mapOf("nova" to ByteArray(5), "lava" to ByteArray(7))
            pictures.load(listOf(nova, lava))

            pictures.load(listOf(lava))

            assertEquals(setOf("lava"), pictures.all.value.keys)
        }

    @Test
    fun `another look of the planets brings new pictures and keeps the old ones until then`() =
        runTest {
            api.finishedPictures = mapOf("nova" to ByteArray(5))
            pictures.load(listOf(nova))

            pictures.askAgain()
            assertEquals(5, widthOf(nova))

            api.finishedPictures = mapOf("nova" to ByteArray(9))
            pictures.load(listOf(nova))
            assertEquals(9, widthOf(nova))
        }
}

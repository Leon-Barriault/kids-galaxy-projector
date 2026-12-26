package com.kidsgalaxy.domain

import com.kidsgalaxy.domain.model.BrushSize
import com.kidsgalaxy.domain.model.CanvasSize
import com.kidsgalaxy.domain.model.PlanetGuide
import org.junit.Assert.assertEquals
import org.junit.Assert.assertTrue
import org.junit.Test

class BrushSizeTest {
    private val cheapTablet = PlanetGuide.forCanvas(CanvasSize(800f, 700f))
    private val sharpTablet = PlanetGuide.forCanvas(CanvasSize(1600f, 1400f))

    @Test
    fun `a line is as thick on every tablet`() {
        BrushSize.entries.forEach { brush ->
            assertEquals(2 * brush.widthOn(cheapTablet), brush.widthOn(sharpTablet), 0.001f)
        }
    }

    @Test
    fun `every brush is clearly thicker than the one before`() {
        BrushSize.entries.zipWithNext().forEach { (thin, thick) ->
            assertTrue(thick.widthOn(cheapTablet) > 1.5f * thin.widthOn(cheapTablet))
        }
    }
}

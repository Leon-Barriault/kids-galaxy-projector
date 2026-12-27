package com.kidsgalaxy.connection

import org.junit.Assert.assertEquals
import org.junit.Test

class UnreachableHintTest {
    @Test
    fun `emulator alias gets the cold boot hint`() {
        assertEquals(
            R.string.galaxy_could_not_be_reached_emulator,
            unreachableMessage("http://10.0.2.2:8000/"),
        )
    }

    @Test
    fun `a LAN address keeps the plain unreachable message`() {
        assertEquals(
            R.string.galaxy_could_not_be_reached,
            unreachableMessage("http://192.168.0.18:8000/"),
        )
    }
}

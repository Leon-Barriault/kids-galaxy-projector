package com.kidsgalaxy.manager.ui

import org.junit.Assert.assertEquals
import org.junit.Test
import java.util.Locale

/** The room sends 2026-12-27. People say it in words. */
class HolidayDatesTest {
    private val english = HolidayDates(Locale.CANADA)
    private val french = HolidayDates(Locale.CANADA_FRENCH)

    @Test
    fun `a day is said in full`() {
        assertEquals("December 27", english.day("2026-12-27"))
        assertEquals("27 décembre", french.day("2026-12-27"))
        assertEquals("1er juillet", french.day("2027-07-01"))
        assertEquals("11 octobre", french.day("2027-10-11"))
    }

    @Test
    fun `days in one month name it once`() {
        assertEquals("Feb 7–14", english.days("2027-02-07", "2027-02-14").withoutDots())
        assertEquals("7 – 14 févr", french.days("2027-02-07", "2027-02-14").withoutDots())
        assertEquals("1er – 26 déc", french.days("2026-12-01", "2026-12-26").withoutDots())
    }

    @Test
    fun `days in two months name both, and never the year`() {
        assertEquals("Oct 15 – Nov 1", english.days("2027-10-15", "2027-11-01").withoutDots())
        assertEquals("Dec 27 – Jan 6", english.days("2026-12-27", "2027-01-06").withoutDots())
        assertEquals("27 déc – 6 janv", french.days("2026-12-27", "2027-01-06").withoutDots())
        assertEquals("15 oct – 1er nov", french.days("2027-10-15", "2027-11-01").withoutDots())
    }

    /** The dictionary of the device decides whether a short month ends with a dot. */
    private fun String.withoutDots() = replace(".", "")
}

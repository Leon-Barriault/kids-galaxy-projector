package com.kidsgalaxy.manager.ui

import java.time.LocalDate
import java.time.format.DateTimeFormatter
import java.util.Locale

private val FirstOfTheMonth = Regex("\\b1(?= )")

/** The dates of the holidays, as people say them. The room sends a day as 2026-12-27. */
internal class HolidayDates(
    locale: Locale,
) {
    private val isFrench = locale.language == "fr"
    private val inFull = DateTimeFormatter.ofPattern(if (isFrench) "d MMMM" else "MMMM d", locale)
    private val short = DateTimeFormatter.ofPattern(if (isFrench) "d MMM" else "MMM d", locale)

    /** December 27, or 27 décembre. */
    fun day(day: String): String = said(LocalDate.parse(day).format(inFull))

    /** Feb 7–14, or Oct 15 – Nov 1. */
    fun days(
        from: String,
        until: String,
    ): String {
        val first = LocalDate.parse(from)
        val last = LocalDate.parse(until)
        return said(
            when {
                first.month != last.month -> "${first.format(short)} – ${last.format(short)}"
                isFrench -> "${first.dayOfMonth} – ${last.format(short)}"
                else -> "${first.format(short)}–${last.dayOfMonth}"
            },
        )
    }

    /** The first of a month has its own word in French: 1er juillet. */
    private fun said(words: String): String = if (isFrench) words.replace(FirstOfTheMonth, "1er") else words
}

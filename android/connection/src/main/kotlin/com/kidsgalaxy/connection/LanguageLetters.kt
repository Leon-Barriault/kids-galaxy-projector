package com.kidsgalaxy.connection

import androidx.compose.ui.text.AnnotatedString
import androidx.compose.ui.text.SpanStyle
import androidx.compose.ui.text.buildAnnotatedString
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.withStyle
import com.kidsgalaxy.look.GalaxyColors

/** The letters of both languages. The one that is spoken now stands out. */
fun languageLetters(spoken: UiLanguage): AnnotatedString =
    buildAnnotatedString {
        UiLanguage.entries.forEachIndexed { index, language ->
            if (index > 0) append(" / ")
            val isSpoken = language == spoken
            val style =
                SpanStyle(
                    color = if (isSpoken) GalaxyColors.text else GalaxyColors.softText.copy(alpha = 0.75f),
                    fontWeight = if (isSpoken) FontWeight.ExtraBold else FontWeight.SemiBold,
                )
            withStyle(style) { append(language.tag.uppercase()) }
        }
    }

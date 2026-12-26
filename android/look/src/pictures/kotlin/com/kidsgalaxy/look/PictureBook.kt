package com.kidsgalaxy.look

import android.graphics.Bitmap
import java.io.ByteArrayOutputStream
import java.io.File
import java.util.Base64

/**
 * One page with a picture of every screen, for the tests of all modules.
 *
 * GitHub puts the page beside the checks of a pull request, so everybody can see how a tablet looks
 * before it is merged. Here: build/pictures/[page].html of the module. Every test adds its own
 * device, in any order.
 */
class PictureBook(
    private val page: String,
    private val title: String,
) {
    private val folder = File("build/pictures")

    /** The first letter of [device] is its place on the page. */
    fun add(
        device: String,
        pictures: List<Pair<String, Bitmap>>,
    ) {
        val figures =
            pictures.joinToString("\n") { (screen, picture) ->
                val jpeg = ByteArrayOutputStream().also { picture.compress(Bitmap.CompressFormat.JPEG, 86, it) }
                val data = Base64.getEncoder().encodeToString(jpeg.toByteArray())
                "<figure><img src=\"data:image/jpeg;base64,$data\"><figcaption>$screen</figcaption></figure>"
            }
        val parts = File(folder, "$page-parts").apply { mkdirs() }
        File(parts, "$device.html").writeText("<h2>${device.drop(2)}</h2>\n<section>\n$figures\n</section>\n")
        val devices = parts.listFiles().orEmpty().sortedBy { it.name }
        File(folder, "$page.html").writeText(start() + devices.joinToString("\n") { it.readText() })
    }

    private fun start() =
        """<!doctype html><meta charset="utf-8"><title>$title</title>
<style>
body { margin: 24px; background: #0e1538; color: #f4f7ff; font: 16px system-ui, sans-serif; }
section { display: flex; flex-wrap: wrap; gap: 20px; }
figure { margin: 0; } img { height: 460px; border-radius: 12px; display: block; }
figcaption { padding: 6px 2px; color: #c5d4f0; }
</style>
"""
}

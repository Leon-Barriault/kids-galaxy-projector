package com.kidsgalaxy.domain.model

/**
 * How thick a line is: a share of the planet's radius. A line is then as thick on the
 * wall as the child painted it, whatever the size and the sharpness of the tablet.
 */
enum class BrushSize(
    private val share: Float,
) {
    SMALL(0.06f),
    MEDIUM(0.10f),
    BIG(0.17f),
    ;

    fun widthOn(planet: PlanetGuide): Float = planet.radius * share
}

package ba.unsa.etf.detection

/** One detected object. Coordinates are fractions (0 to 1) of the visible camera image. */
data class Detection(
    val classId: Int,
    val score: Float,
    val left: Float,
    val top: Float,
    val right: Float,
    val bottom: Float,
) {
    fun iou(other: Detection): Float {
        val width = minOf(right, other.right) - maxOf(left, other.left)
        val height = minOf(bottom, other.bottom) - maxOf(top, other.top)
        if (width <= 0 || height <= 0) return 0f
        val shared = width * height
        return shared / (area() + other.area() - shared)
    }

    private fun area() = (right - left) * (bottom - top)
}

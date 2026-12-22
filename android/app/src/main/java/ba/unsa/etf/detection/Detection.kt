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
    val width get() = right - left
    val height get() = bottom - top
    val centerX get() = (left + right) / 2
    val centerY get() = (top + bottom) / 2

    fun iou(other: Detection): Float {
        val sharedWidth = minOf(right, other.right) - maxOf(left, other.left)
        val sharedHeight = minOf(bottom, other.bottom) - maxOf(top, other.top)
        if (sharedWidth <= 0 || sharedHeight <= 0) return 0f
        val shared = sharedWidth * sharedHeight
        return shared / (area() + other.area() - shared)
    }

    private fun area() = width * height
}

package ba.unsa.etf.detection

/** Frames per second over the last [window] frames. */
class FrameRate(private val window: Int = 30) {
    private val times = ArrayDeque<Long>()

    /** Adds a frame timestamp in nanoseconds and returns the current rate (0 for the first frame). */
    fun add(timeNs: Long): Double {
        times.addLast(timeNs)
        if (times.size > window + 1) times.removeFirst()
        val elapsed = times.last() - times.first()
        return if (elapsed > 0) (times.size - 1) * 1e9 / elapsed else 0.0
    }
}

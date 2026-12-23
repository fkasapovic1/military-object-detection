package ba.unsa.etf.detection

import java.io.File

/**
 * Lets the speed test choose a model and read the time of every live frame.
 * The app itself never changes these values, so it uses its own model with tracking.
 */
internal object SpeedProbe {
    /** Times are in nanoseconds; [startNs] is when the frame processing began. */
    class Frame(val startNs: Long, val detectNs: Long, val trackNs: Long, val objects: Int)

    @Volatile var modelFile: File? = null
    @Volatile var tracking = true
    @Volatile var onFrame: ((Frame) -> Unit)? = null
}

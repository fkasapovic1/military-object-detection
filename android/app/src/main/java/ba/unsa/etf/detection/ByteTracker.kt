/*
 * Our implementation of the ByteTrack method: Zhang et al., "ByteTrack: Multi-Object Tracking by
 * Associating Every Detection Box", ECCV 2022, https://arxiv.org/abs/2110.06864
 */
package ba.unsa.etf.detection

/** A detection with an [id] that stays the same while the object is being followed. */
data class TrackedObject(val id: Int, val detection: Detection)

/**
 * Connects detections from consecutive frames.
 *
 * Certain detections (from [highScore]) are matched first. The uncertain ones can only continue an
 * object that was visible in the previous frame, so they never start a new one. An object gets its
 * id in the second frame in a row and is forgotten after [maxLostNs] without a detection.
 */
class ByteTracker(private val highScore: Float = 0.35f, private val maxLostNs: Long = 1_000_000_000) {
    private var tracks = emptyList<Track>()
    private var nextId = 1

    /** Returns the objects visible in this frame. [timeNs] is the time of the frame. */
    fun update(detections: List<Detection>, timeNs: Long): List<TrackedObject> {
        tracks = tracks.filter { timeNs - it.lastSeenNs <= maxLostNs }
        tracks.forEach(Track::predict)
        val (certain, uncertain) = detections.partition { it.score >= highScore }
        val (confirmed, unconfirmed) = tracks.partition { it.id != 0 }

        val first = match(confirmed, certain, minIou = 0.2f, timeNs)
        val second = match(first.tracks.filter { it.visible }, uncertain, minIou = 0.5f, timeNs)
        val third = match(unconfirmed, first.detections, minIou = 0.3f, timeNs)

        second.tracks.forEach { it.visible = false }
        val continued = unconfirmed - third.tracks.toSet()
        continued.forEach { it.id = nextId++ }
        tracks = confirmed + continued + third.detections.map { Track(it, timeNs) }
        return tracks.filter { it.id != 0 && it.visible }.map { TrackedObject(it.id, it.detection()) }
    }

    /** Updates the matched tracks and returns what was left without a pair. */
    private fun match(tracks: List<Track>, detections: List<Detection>, minIou: Float, timeNs: Long): Unmatched {
        val gain = Array(tracks.size) { t ->
            FloatArray(detections.size) { (tracks[t].predicted.iou(detections[it]) - minIou).coerceAtLeast(0f) }
        }
        val pairs = bestPairs(gain)
        pairs.forEachIndexed { t, d -> if (d >= 0) tracks[t].update(detections[d], timeNs) }
        val used = pairs.toSet()
        return Unmatched(
            tracks.filterIndexed { t, _ -> pairs[t] < 0 },
            detections.filterIndexed { d, _ -> d !in used },
        )
    }

    private class Unmatched(val tracks: List<Track>, val detections: List<Detection>)

    private class Track(private var last: Detection, var lastSeenNs: Long) {
        var id = 0 // 0 until the object is confirmed
        var visible = true
        var predicted = last
            private set
        private val motion = MotionFilter(last)
        private val classScores = hashMapOf(last.classId to last.score)

        fun predict() {
            motion.predict(visible)
            predicted = motion.place(last)
        }

        fun update(detection: Detection, timeNs: Long) {
            motion.correct(detection)
            last = detection
            lastSeenNs = timeNs
            visible = true
            classScores[detection.classId] = (classScores[detection.classId] ?: 0f) + detection.score
        }

        /** The last box, with the class that has the highest total score so far. */
        fun detection() = last.copy(classId = classScores.maxBy { it.value }.key)
    }
}

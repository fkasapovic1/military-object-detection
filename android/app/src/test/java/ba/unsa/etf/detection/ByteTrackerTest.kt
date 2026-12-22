package ba.unsa.etf.detection

import org.junit.Assert.assertEquals
import org.junit.Assert.assertNotEquals
import org.junit.Test

class ByteTrackerTest {
    private val tracker = ByteTracker()

    private fun box(x: Float, y: Float = 0.5f, score: Float = 0.8f, classId: Int = 0) =
        Detection(classId, score, x - 0.1f, y - 0.1f, x + 0.1f, y + 0.1f)

    /** Frames come at 10 per second. */
    private fun frame(number: Int, vararg boxes: Detection) = tracker.update(boxes.toList(), number * 100_000_000L)

    private fun ids(objects: List<TrackedObject>) = objects.map { it.id }

    @Test
    fun movingObjectKeepsItsId() {
        frame(0, box(0.2f))
        for (i in 1..20) assertEquals(listOf(1), ids(frame(i, box(0.2f + 0.03f * i))))
    }

    @Test
    fun objectsThatPassEachOtherKeepTheirIds() {
        var last = emptyList<TrackedObject>()
        for (i in 0..20) last = frame(i, box(0.2f + 0.03f * i, y = 0.42f), box(0.8f - 0.03f * i, y = 0.58f))
        val byId = last.associate { it.id to it.detection.left }
        assertEquals(setOf(1, 2), byId.keys)
        assertEquals(0.7f, byId.getValue(1), 1e-4f)
        assertEquals(0.1f, byId.getValue(2), 1e-4f)
    }

    @Test
    fun objectKeepsItsIdAfterShortOcclusion() {
        for (i in 0..9) frame(i, box(0.2f + 0.03f * i))
        for (i in 10..14) assertEquals(0, frame(i).size)
        // It moved 0.18 while hidden, so without the predicted motion the overlap would be too small.
        assertEquals(listOf(1), ids(frame(15, box(0.2f + 0.03f * 15))))
    }

    @Test
    fun objectThatDisappearedGetsNewId() {
        for (i in 0..5) frame(i, box(0.5f))
        for (i in 6..16) assertEquals(0, frame(i).size)
        frame(17, box(0.5f))
        assertEquals(listOf(2), ids(frame(18, box(0.5f))))
    }

    @Test
    fun uncertainDetectionContinuesObjectButDoesNotStartOne() {
        for (i in 0..3) frame(i, box(0.3f))
        for (i in 4..8) assertEquals(listOf(1), ids(frame(i, box(0.3f, score = 0.2f), box(0.7f, score = 0.2f))))
    }

    @Test
    fun singleFalseDetectionIsNotShown() {
        assertEquals(0, frame(0, box(0.5f)).size)
        assertEquals(0, frame(1).size)
        assertEquals(0, frame(2, box(0.5f)).size)
    }

    @Test
    fun shortClassChangeIsIgnored() {
        for (i in 0..4) frame(i, box(0.5f, classId = 2))
        val shown = frame(5, box(0.5f, classId = 3)).single()
        assertEquals(1, shown.id)
        assertEquals(2, shown.detection.classId)
    }

    @Test
    fun distantObjectsAreNotConnected() {
        for (i in 0..3) frame(i, box(0.2f))
        frame(4, box(0.8f))
        assertNotEquals(1, frame(5, box(0.8f)).single().id)
    }
}

package ba.unsa.etf.detection

import org.junit.Assert.assertEquals
import org.junit.Assert.assertThrows
import org.junit.Test

class YoloDecoderTest {
    private val square = Letterbox(100, 100, 100)

    /** Each candidate is (x, y, width, height, score of class 0, score of class 1). */
    private fun output(vararg candidates: FloatArray) =
        FloatArray(6 * candidates.size) { candidates[it % candidates.size][it / candidates.size] }

    private fun decode(vararg candidates: FloatArray, letterbox: Letterbox = square) =
        YoloDecoder(2, candidates.size).decode(output(*candidates), letterbox)

    @Test
    fun readsBoxAndBestClass() {
        val found = decode(floatArrayOf(0.5f, 0.4f, 0.2f, 0.4f, 0.1f, 0.9f)).single()
        assertEquals(1, found.classId)
        assertEquals(0.9f, found.score, 1e-6f)
        assertEquals(0.4f, found.left, 1e-5f)
        assertEquals(0.2f, found.top, 1e-5f)
        assertEquals(0.6f, found.right, 1e-5f)
        assertEquals(0.6f, found.bottom, 1e-5f)
    }

    @Test
    fun dropsLowScores() = assertEquals(0, decode(floatArrayOf(0.5f, 0.5f, 0.2f, 0.2f, 0.09f, 0.05f)).size)

    @Test
    fun keepsBestOfOverlappingBoxesPerClass() {
        val found = decode(
            floatArrayOf(0.5f, 0.5f, 0.4f, 0.4f, 0.6f, 0f),
            floatArrayOf(0.51f, 0.5f, 0.4f, 0.4f, 0.8f, 0f),
            floatArrayOf(0.5f, 0.5f, 0.4f, 0.4f, 0f, 0.7f),
        )
        assertEquals(listOf(0 to 0.8f, 1 to 0.7f), found.map { it.classId to it.score })
    }

    @Test
    fun keepsNeighboursButMergesDuplicates() {
        // Shifting a 0.4 wide box by 0.08 gives IoU 0.67, by 0.12 gives 0.54.
        fun pair(shift: Float) = decode(
            floatArrayOf(0.4f, 0.5f, 0.4f, 0.4f, 0.8f, 0f),
            floatArrayOf(0.4f + shift, 0.5f, 0.4f, 0.4f, 0.6f, 0f),
        ).size
        assertEquals(1, pair(0.08f))
        assertEquals(2, pair(0.12f))
    }

    @Test
    fun removesPaddingOfWideImage() {
        // A 200 x 100 image fills the middle half of the square input.
        val found = decode(
            floatArrayOf(0.5f, 0.5f, 1f, 0.5f, 0.9f, 0f), letterbox = Letterbox(200, 100, 640),
        ).single()
        assertEquals(listOf(0f, 0f, 1f, 1f), listOf(found.left, found.top, found.right, found.bottom))
    }

    @Test
    fun rejectsWrongOutputSize() {
        assertThrows(IllegalArgumentException::class.java) { YoloDecoder(2, 3).decode(FloatArray(5), square) }
    }
}

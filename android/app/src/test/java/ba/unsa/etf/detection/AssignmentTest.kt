package ba.unsa.etf.detection

import org.junit.Assert.assertArrayEquals
import org.junit.Assert.assertEquals
import org.junit.Test
import kotlin.random.Random

class AssignmentTest {
    @Test
    fun choosesBestTotalInsteadOfBestSinglePair() {
        // Taking 0.9 first would leave the second row without a pair.
        val gain = arrayOf(floatArrayOf(0.9f, 0.8f), floatArrayOf(0.8f, 0f))
        assertArrayEquals(intArrayOf(1, 0), bestPairs(gain))
    }

    @Test
    fun leavesOutPairsWithoutGain() =
        assertArrayEquals(intArrayOf(-1, 0), bestPairs(arrayOf(floatArrayOf(0f), floatArrayOf(0.5f))))

    @Test
    fun handlesEmptyInput() {
        assertEquals(0, bestPairs(emptyArray()).size)
        assertArrayEquals(intArrayOf(-1, -1), bestPairs(Array(2) { FloatArray(0) }))
    }

    @Test
    fun agreesWithTryingEveryCombination() {
        val random = Random(1)
        repeat(300) {
            val columns = random.nextInt(1, 6)
            val gain = Array(random.nextInt(1, 6)) {
                FloatArray(columns) { if (random.nextBoolean()) random.nextFloat() else 0f }
            }
            val pairs = bestPairs(gain)
            val used = pairs.filter { it >= 0 }
            assertEquals(used.size, used.toSet().size)
            val total = pairs.withIndex().sumOf { (row, c) -> if (c >= 0) gain[row][c].toDouble() else 0.0 }
            assertEquals(bestTotal(gain, 0, emptySet()), total, 1e-6)
        }
    }

    private fun bestTotal(gain: Array<FloatArray>, row: Int, used: Set<Int>): Double {
        if (row == gain.size) return 0.0
        val skipped = bestTotal(gain, row + 1, used)
        return gain[row].indices.filter { it !in used }
            .maxOfOrNull { gain[row][it] + bestTotal(gain, row + 1, used + it) }
            ?.coerceAtLeast(skipped) ?: skipped
    }
}

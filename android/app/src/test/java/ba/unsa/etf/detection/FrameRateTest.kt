package ba.unsa.etf.detection

import org.junit.Assert.assertEquals
import org.junit.Test

class FrameRateTest {
    @Test
    fun firstFrameHasNoRate() = assertEquals(0.0, FrameRate().add(5), 0.0)

    @Test
    fun steadyFramesGiveTheirRate() {
        val rate = FrameRate()
        val last = (0..60).map { rate.add(it * 50_000_000L) }.last()
        assertEquals(20.0, last, 1e-9)
    }

    @Test
    fun oldFramesAreForgotten() {
        val rate = FrameRate(window = 2)
        rate.add(0)
        rate.add(1_000_000_000)
        rate.add(1_100_000_000)
        assertEquals(10.0, rate.add(1_200_000_000), 1e-9)
    }
}

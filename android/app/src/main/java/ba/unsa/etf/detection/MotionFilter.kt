package ba.unsa.etf.detection

/**
 * Kalman filter that predicts where a box will be in the next frame, assuming constant speed.
 * The noise is proportional to the box size, with the factors used by ByteTrack.
 */
class MotionFilter(box: Detection) {
    private val x = Axis(box.centerX, box.width)
    private val y = Axis(box.centerY, box.height)
    private val width = Axis(box.width, box.width)
    private val height = Axis(box.height, box.height)

    /** Moves the box one frame ahead. The size of an object that is not visible stays the same. */
    fun predict(visible: Boolean) {
        if (!visible) {
            width.speed = 0f
            height.speed = 0f
        }
        val w = boxWidth()
        val h = boxHeight()
        x.predict(w)
        y.predict(h)
        width.predict(w)
        height.predict(h)
    }

    fun correct(box: Detection) {
        val w = boxWidth()
        val h = boxHeight()
        x.correct(box.centerX, w)
        y.correct(box.centerY, h)
        width.correct(box.width, w)
        height.correct(box.height, h)
    }

    /** Returns [detection] moved to the estimated position. */
    fun place(detection: Detection): Detection {
        val halfWidth = boxWidth() / 2
        val halfHeight = boxHeight() / 2
        return detection.copy(
            left = x.value - halfWidth, top = y.value - halfHeight,
            right = x.value + halfWidth, bottom = y.value + halfHeight,
        )
    }

    private fun boxWidth() = width.value.coerceAtLeast(MIN_SIZE)

    private fun boxHeight() = height.value.coerceAtLeast(MIN_SIZE)

    /** The four box values do not affect each other, so each has its own value and speed. */
    private class Axis(var value: Float, size: Float) {
        var speed = 0f
        private var valueVariance = square(2 * POSITION_NOISE * size)
        private var speedVariance = square(10 * SPEED_NOISE * size)
        private var covariance = 0f

        fun predict(size: Float) {
            value += speed
            valueVariance += 2 * covariance + speedVariance + square(POSITION_NOISE * size)
            covariance += speedVariance
            speedVariance += square(SPEED_NOISE * size)
        }

        fun correct(measured: Float, size: Float) {
            val total = valueVariance + square(POSITION_NOISE * size)
            val valueGain = valueVariance / total
            val speedGain = covariance / total
            val error = measured - value
            value += valueGain * error
            speed += speedGain * error
            speedVariance -= speedGain * covariance
            covariance *= 1 - valueGain
            valueVariance *= 1 - valueGain
        }
    }

    private companion object {
        const val POSITION_NOISE = 1f / 20
        const val SPEED_NOISE = 1f / 160
        const val MIN_SIZE = 1e-3f

        fun square(value: Float) = value * value
    }
}

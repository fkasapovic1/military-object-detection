package ba.unsa.etf.detection

/** Fits an image into a square model input without distortion; the rest is padding. */
class Letterbox(private val imageWidth: Int, private val imageHeight: Int, private val inputSize: Int) {
    val scale = minOf(inputSize.toFloat() / imageWidth, inputSize.toFloat() / imageHeight)
    val padX = (inputSize - imageWidth * scale) / 2
    val padY = (inputSize - imageHeight * scale) / 2

    /** Converts a coordinate from the model input (0 to 1) to the image (0 to 1). */
    fun toImageX(x: Float) = ((x * inputSize - padX) / (imageWidth * scale)).coerceIn(0f, 1f)

    fun toImageY(y: Float) = ((y * inputSize - padY) / (imageHeight * scale)).coerceIn(0f, 1f)
}

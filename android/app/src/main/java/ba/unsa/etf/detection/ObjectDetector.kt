package ba.unsa.etf.detection

import android.content.Context
import android.graphics.Bitmap
import android.graphics.Canvas
import android.graphics.Color
import android.graphics.Matrix
import android.graphics.Paint
import android.graphics.Rect
import org.tensorflow.lite.DataType
import org.tensorflow.lite.Interpreter
import java.io.FileInputStream
import java.nio.ByteBuffer
import java.nio.ByteOrder
import java.nio.channels.FileChannel

/** Runs the LiteRT model from the app's assets. Use it from one thread only. */
class ObjectDetector(context: Context, threads: Int = 4) : AutoCloseable {
    val labels = context.assets.open("labels.txt").bufferedReader().useLines { lines ->
        lines.filter(String::isNotBlank).toList()
    }
    private val interpreter = Interpreter(loadModel(context), Interpreter.Options().setNumThreads(threads))
    private val inputSize: Int
    private val decoder: YoloDecoder
    private val inputBitmap: Bitmap
    private val pixels: IntArray
    private val planes: FloatArray
    private val input: ByteBuffer
    private val outputBuffer: ByteBuffer
    private val output: FloatArray
    private val paint = Paint(Paint.FILTER_BITMAP_FLAG)

    init {
        val inputTensor = interpreter.getInputTensor(0)
        val outputTensor = interpreter.getOutputTensor(0)
        val inShape = inputTensor.shape()
        val outShape = outputTensor.shape()
        check(inputTensor.dataType() == DataType.FLOAT32 && outputTensor.dataType() == DataType.FLOAT32) {
            "Only models with float input and output are supported"
        }
        check(inShape.size == 4 && inShape[1] == 3 && inShape[2] == inShape[3]) {
            "Unexpected input shape ${inShape.contentToString()}"
        }
        check(outShape.size == 3 && outShape[1] == 4 + labels.size) {
            "Output shape ${outShape.contentToString()} does not match ${labels.size} labels"
        }
        inputSize = inShape[2]
        decoder = YoloDecoder(labels.size, outShape[2])
        inputBitmap = Bitmap.createBitmap(inputSize, inputSize, Bitmap.Config.ARGB_8888)
        pixels = IntArray(inputSize * inputSize)
        planes = FloatArray(3 * pixels.size)
        input = ByteBuffer.allocateDirect(inputTensor.numBytes()).order(ByteOrder.nativeOrder())
        outputBuffer = ByteBuffer.allocateDirect(outputTensor.numBytes()).order(ByteOrder.nativeOrder())
        output = FloatArray(outShape[1] * outShape[2])
    }

    /** Detects objects in the [crop] part of [frame], turned upright by [rotation] degrees. */
    fun detect(frame: Bitmap, crop: Rect, rotation: Int): List<Detection> {
        val sideways = rotation % 180 != 0
        val width = if (sideways) crop.height() else crop.width()
        val height = if (sideways) crop.width() else crop.height()
        val letterbox = Letterbox(width, height, inputSize)
        drawInput(frame, crop, rotation, width, height, letterbox)
        fillInput()
        outputBuffer.rewind()
        interpreter.run(input, outputBuffer)
        outputBuffer.rewind()
        outputBuffer.asFloatBuffer().get(output)
        return decoder.decode(output, letterbox)
    }

    private fun drawInput(frame: Bitmap, crop: Rect, rotation: Int, width: Int, height: Int, box: Letterbox) {
        val matrix = Matrix().apply {
            postTranslate(-crop.exactCenterX(), -crop.exactCenterY())
            postRotate(rotation.toFloat())
            postTranslate(width / 2f, height / 2f)
            postScale(box.scale, box.scale)
            postTranslate(box.padX, box.padY)
        }
        val canvas = Canvas(inputBitmap)
        canvas.drawColor(PADDING)
        canvas.clipRect(box.padX, box.padY, inputSize - box.padX, inputSize - box.padY)
        canvas.drawBitmap(frame, matrix, paint)
    }

    /** Writes the pixels as separate red, green and blue planes with values from 0 to 1. */
    private fun fillInput() {
        inputBitmap.getPixels(pixels, 0, inputSize, 0, 0, inputSize, inputSize)
        val green = pixels.size
        val blue = 2 * pixels.size
        for (i in pixels.indices) {
            val pixel = pixels[i]
            planes[i] = (pixel shr 16 and 0xFF) / 255f
            planes[green + i] = (pixel shr 8 and 0xFF) / 255f
            planes[blue + i] = (pixel and 0xFF) / 255f
        }
        input.rewind()
        input.asFloatBuffer().put(planes) // one copy is much faster than one call per value
    }

    override fun close() = interpreter.close()

    private companion object {
        val PADDING = Color.rgb(114, 114, 114) // the grey used by Ultralytics

        fun loadModel(context: Context): ByteBuffer =
            context.assets.openFd("model.tflite").use { file ->
                FileInputStream(file.fileDescriptor).channel.use {
                    it.map(FileChannel.MapMode.READ_ONLY, file.startOffset, file.declaredLength)
                }
            }
    }
}

package ba.unsa.etf.detection

import android.content.Context
import android.graphics.Bitmap
import android.graphics.Canvas
import android.graphics.Color
import android.graphics.Matrix
import android.graphics.Paint
import android.graphics.Rect
import android.util.Log
import com.google.ai.edge.litert.Accelerator
import com.google.ai.edge.litert.CompiledModel
import com.google.ai.edge.litert.LiteRtException
import com.google.ai.edge.litert.TensorBuffer
import com.google.ai.edge.litert.TensorType
import java.io.File

/**
 * Runs the LiteRT model from the app's assets, or from [modelFile] when one is given.
 * It uses the GPU if possible. Use it from one thread only.
 */
class ObjectDetector(context: Context, private val modelFile: File? = null) : AutoCloseable {
    val labels = context.assets.open("labels.txt").bufferedReader().useLines { lines ->
        lines.filter(String::isNotBlank).toList()
    }
    var accelerator = Accelerator.GPU
        private set
    private val model = loadModel(context)
    private val input: List<TensorBuffer> = model.createInputBuffers()
    private val output: List<TensorBuffer> = model.createOutputBuffers()
    private val inputSize: Int
    private val decoder: YoloDecoder
    private val inputBitmap: Bitmap
    private val pixels: IntArray
    private val planes: FloatArray
    private val paint = Paint(Paint.FILTER_BITMAP_FLAG)

    init {
        val inputType = model.getInputTensorType(INPUT_NAME)
        val outputType = model.getOutputTensorType(OUTPUT_NAME)
        val inShape = inputType.layout?.dimensions.orEmpty()
        val outShape = outputType.layout?.dimensions.orEmpty()
        val float = TensorType.ElementType.FLOAT
        check(inputType.elementType == float && outputType.elementType == float) {
            "Only models with float input and output are supported"
        }
        check(inShape.size == 4 && inShape[1] == 3 && inShape[2] == inShape[3]) { "Unexpected input shape $inShape" }
        check(outShape.size == 3 && outShape[1] == 4 + labels.size) {
            "Output shape $outShape does not match ${labels.size} labels"
        }
        inputSize = inShape[2]
        decoder = YoloDecoder(labels.size, outShape[2])
        inputBitmap = Bitmap.createBitmap(inputSize, inputSize, Bitmap.Config.ARGB_8888)
        pixels = IntArray(inputSize * inputSize)
        planes = FloatArray(3 * pixels.size)
    }

    /** Detects objects in the [crop] part of [frame], turned upright by [rotation] degrees. */
    fun detect(frame: Bitmap, crop: Rect, rotation: Int): List<Detection> {
        val sideways = rotation % 180 != 0
        val width = if (sideways) crop.height() else crop.width()
        val height = if (sideways) crop.width() else crop.height()
        val letterbox = Letterbox(width, height, inputSize)
        drawInput(frame, crop, rotation, width, height, letterbox)
        fillInput()
        input[0].writeFloat(planes)
        model.run(input, output)
        return decoder.decode(output[0].readFloat(), letterbox) // reading waits for the GPU to finish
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
    }

    private fun loadModel(context: Context): CompiledModel {
        try {
            return createModel(context, Accelerator.GPU)
        } catch (e: LiteRtException) {
            Log.w("ObjectDetector", "GPU is not available, using the CPU", e)
        }
        accelerator = Accelerator.CPU
        return createModel(context, Accelerator.CPU)
    }

    private fun createModel(context: Context, accelerator: Accelerator): CompiledModel {
        val options = CompiledModel.Options(accelerator)
        return if (modelFile == null) CompiledModel.create(context.assets, MODEL_FILE, options)
        else CompiledModel.create(modelFile.path, options)
    }

    override fun close() {
        (input + output).forEach(TensorBuffer::close)
        model.close()
    }

    private companion object {
        val PADDING = Color.rgb(114, 114, 114) // the grey used by Ultralytics
        const val MODEL_FILE = "model.tflite"
        const val INPUT_NAME = "args_0"
        const val OUTPUT_NAME = "output_0"
    }
}

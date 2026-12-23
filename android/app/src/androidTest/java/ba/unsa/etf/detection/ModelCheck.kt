package ba.unsa.etf.detection

import android.graphics.BitmapFactory
import android.graphics.Rect
import android.os.SystemClock
import androidx.test.platform.app.InstrumentationRegistry
import org.json.JSONArray
import org.json.JSONObject
import org.junit.Assume.assumeTrue
import org.junit.Test
import java.io.File

/**
 * Runs every model from the app's "check" folder on the images in it and writes results.json.
 * scripts/check_android.py prepares the folder and compares the results with Python.
 */
class ModelCheck {
    @Test
    fun runModelsOnImages() {
        val context = InstrumentationRegistry.getInstrumentation().targetContext
        val folder = context.getExternalFilesDir("check")
        val files = folder?.listFiles().orEmpty().sortedBy(File::getName)
        val models = files.filter { it.extension == "tflite" }
        val images = files.filter { it.extension == "jpg" }
        assumeTrue("Run scripts/check_android.py prepare first", models.isNotEmpty() && images.isNotEmpty())

        val bitmaps = images.associate { it.name to BitmapFactory.decodeFile(it.path) }
        val results = JSONObject()
        for (file in models) {
            ObjectDetector(context, file).use { detector ->
                val detections = JSONObject()
                for ((name, bitmap) in bitmaps) {
                    val found = detector.detect(bitmap, Rect(0, 0, bitmap.width, bitmap.height), 0)
                    detections.put(name, JSONArray(found.map { toJson(it, detector.labels) }))
                }
                val times = JSONArray()
                for (i in 0 until TIMED_RUNS) {
                    val bitmap = bitmaps.values.elementAt(i % bitmaps.size)
                    val start = SystemClock.elapsedRealtimeNanos()
                    detector.detect(bitmap, Rect(0, 0, bitmap.width, bitmap.height), 0)
                    times.put((SystemClock.elapsedRealtimeNanos() - start) / 1e6)
                }
                results.put(file.nameWithoutExtension, JSONObject()
                    .put("accelerator", detector.accelerator.name)
                    .put("detections", detections)
                    .put("ms", times))
            }
        }
        File(folder, "results.json").writeText(results.toString())
    }

    private fun toJson(detection: Detection, labels: List<String>) = JSONObject()
        .put("class", labels[detection.classId])
        .put("score", detection.score.toDouble())
        .put("box", JSONArray(listOf(detection.left, detection.top, detection.right, detection.bottom).map(Float::toDouble)))

    private companion object {
        const val TIMED_RUNS = 50
    }
}

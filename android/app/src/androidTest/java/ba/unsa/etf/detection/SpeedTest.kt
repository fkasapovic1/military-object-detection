package ba.unsa.etf.detection

import android.content.Intent
import android.content.IntentFilter
import android.os.BatteryManager
import android.os.Build
import android.os.PowerManager
import androidx.test.platform.app.InstrumentationRegistry
import org.json.JSONArray
import org.json.JSONObject
import org.junit.Assert.assertTrue
import org.junit.Assume.assumeTrue
import org.junit.Test
import java.io.File
import java.util.concurrent.ConcurrentLinkedQueue

/**
 * Measures live camera frames for every variant in the "variants" argument, for example
 * "best_512_fp32:track,best_512_int8:plain". Models come from the app's "check" folder.
 * The results are written to speed_<round>.json; scripts/report_speed.py summarises them.
 */
class SpeedTest {
    private val instrumentation = InstrumentationRegistry.getInstrumentation()
    private val context = instrumentation.targetContext

    @Test
    fun measureLiveFrames() {
        val arguments = InstrumentationRegistry.getArguments()
        val variants = arguments.getString("variants")
        assumeTrue("Pass the variants argument", variants != null)
        val folder = context.getExternalFilesDir("check")!!
        val target = File(folder, "speed_${arguments.getString("round", "1")}.json")
        val runs = JSONArray()
        for (variant in variants!!.split(",")) {
            val (model, mode) = variant.split(":")
            runs.put(measure(File(folder, "$model.tflite"), mode == "track").put("model", model))
            target.writeText(runs.toString()) // an interrupted test keeps the finished variants
        }
    }

    private fun measure(model: File, tracking: Boolean): JSONObject {
        assertTrue("$model is missing", model.exists())
        val frames = ConcurrentLinkedQueue<SpeedProbe.Frame>()
        SpeedProbe.modelFile = model
        SpeedProbe.tracking = tracking
        SpeedProbe.onFrame = frames::add
        val intent = Intent(context, MainActivity::class.java).addFlags(Intent.FLAG_ACTIVITY_NEW_TASK)
        val activity = instrumentation.startActivitySync(intent)
        try {
            val deadline = System.nanoTime() + LOAD_LIMIT_NS
            while (frames.isEmpty() && System.nanoTime() < deadline) Thread.sleep(50)
            assertTrue("No camera frames for ${model.name}", frames.isNotEmpty())
            Thread.sleep(WARM_UP_MS)
            frames.clear()
            Thread.sleep(MEASURE_MS)
            val measured = frames.toList()
            return JSONObject()
                .put("tracking", tracking)
                .put("start_ms", JSONArray(measured.map { it.startNs / 1e6 }))
                .put("detect_ms", JSONArray(measured.map { it.detectNs / 1e6 }))
                .put("track_ms", JSONArray(measured.map { it.trackNs / 1e6 }))
                .put("objects", JSONArray(measured.map { it.objects }))
                .put("battery_celsius", batteryTemperature())
                .put("thermal_status", thermalStatus())
        } finally {
            SpeedProbe.onFrame = null
            instrumentation.runOnMainSync(activity::finish)
            Thread.sleep(PAUSE_MS) // the camera and the old model are released
        }
    }

    private fun batteryTemperature(): Double {
        val battery = context.registerReceiver(null, IntentFilter(Intent.ACTION_BATTERY_CHANGED))
        return (battery?.getIntExtra(BatteryManager.EXTRA_TEMPERATURE, 0) ?: 0) / 10.0
    }

    private fun thermalStatus() =
        if (Build.VERSION.SDK_INT >= 29) context.getSystemService(PowerManager::class.java).currentThermalStatus else -1

    private companion object {
        const val LOAD_LIMIT_NS = 20_000_000_000
        const val WARM_UP_MS = 3_000L
        const val MEASURE_MS = 8_000L
        const val PAUSE_MS = 1_000L
    }
}

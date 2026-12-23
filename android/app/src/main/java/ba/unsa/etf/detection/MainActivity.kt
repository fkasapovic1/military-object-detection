package ba.unsa.etf.detection

import android.Manifest
import android.content.Intent
import android.content.pm.PackageManager
import android.net.Uri
import android.os.Bundle
import android.provider.Settings
import android.util.Log
import android.view.View
import android.view.WindowManager
import android.widget.TextView
import androidx.activity.ComponentActivity
import androidx.activity.enableEdgeToEdge
import androidx.activity.result.contract.ActivityResultContracts
import androidx.camera.core.ImageProxy
import androidx.core.content.ContextCompat
import androidx.core.view.ViewCompat
import androidx.core.view.WindowInsetsCompat
import androidx.core.view.isVisible

class MainActivity : ComponentActivity() {
    private lateinit var camera: CameraStream
    private lateinit var streamInfo: TextView
    private lateinit var overlay: OverlayView
    private val frameRate = FrameRate()

    // Used only on the camera thread.
    private var detector: ObjectDetector? = null
    private var modelFailed = false
    private val tracker = ByteTracker()

    private val permissionRequest =
        registerForActivityResult(ActivityResultContracts.RequestPermission()) { updateCamera() }

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        enableEdgeToEdge()
        setContentView(R.layout.activity_main)
        window.addFlags(WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON)
        ViewCompat.setOnApplyWindowInsetsListener(findViewById(R.id.root)) { view, insets ->
            val bars = insets.getInsets(WindowInsetsCompat.Type.systemBars() or WindowInsetsCompat.Type.displayCutout())
            view.setPadding(bars.left, bars.top, bars.right, bars.bottom)
            insets
        }

        streamInfo = findViewById(R.id.stream_info)
        overlay = findViewById(R.id.overlay)
        camera = CameraStream(this, findViewById(R.id.preview), ::onFrame, ::onCameraError)
        findViewById<View>(R.id.permission_button).setOnClickListener { askForPermission() }
        if (savedInstanceState == null && !hasPermission()) permissionRequest.launch(Manifest.permission.CAMERA)
    }

    override fun onResume() {
        super.onResume()
        updateCamera() // also covers returning from the system settings
    }

    override fun onDestroy() {
        camera.close { detector?.close() }
        super.onDestroy()
    }

    private fun hasPermission() =
        ContextCompat.checkSelfPermission(this, Manifest.permission.CAMERA) == PackageManager.PERMISSION_GRANTED

    private fun updateCamera() {
        val granted = hasPermission()
        showMessage(if (granted) null else R.string.permission_needed, withButton = true)
        if (granted) camera.start()
    }

    /** After a permanent refusal Android no longer shows the dialog, so open the app settings. */
    private fun askForPermission() {
        if (shouldShowRequestPermissionRationale(Manifest.permission.CAMERA)) {
            permissionRequest.launch(Manifest.permission.CAMERA)
        } else {
            startActivity(Intent(Settings.ACTION_APPLICATION_DETAILS_SETTINGS, Uri.fromParts("package", packageName, null)))
        }
    }

    private fun showMessage(text: Int?, withButton: Boolean) {
        findViewById<View>(R.id.message_panel).isVisible = text != null
        findViewById<View>(R.id.permission_button).isVisible = withButton
        text?.let { findViewById<TextView>(R.id.message).setText(it) }
    }

    /** Runs on the camera thread. */
    private fun onFrame(image: ImageProxy) {
        val detector = loadDetector() ?: return
        val start = System.nanoTime()
        val detections = detector.detect(image.toBitmap(), image.cropRect, image.imageInfo.rotationDegrees)
        val detected = System.nanoTime()
        val objects = if (SpeedProbe.tracking) tracker.update(detections, start)
        else detections.map { TrackedObject(0, it) }
        val end = System.nanoTime()
        SpeedProbe.onFrame?.invoke(SpeedProbe.Frame(start, detected - start, end - detected, objects.size))
        val info = getString(R.string.stream_info, frameRate.add(end), (end - start) / 1_000_000, detector.accelerator)
        runOnUiThread {
            overlay.show(objects, detector.labels)
            streamInfo.isVisible = true
            streamInfo.text = info
        }
    }

    private fun loadDetector(): ObjectDetector? {
        if (detector == null && !modelFailed) {
            try {
                detector = ObjectDetector(this, SpeedProbe.modelFile)
            } catch (e: Exception) { // missing file, wrong shape or unsupported model
                modelFailed = true
                Log.e("MainActivity", "Model could not be loaded", e)
                runOnUiThread { showMessage(R.string.model_error, withButton = false) }
            }
        }
        return detector
    }

    private fun onCameraError(error: Exception) {
        Log.e("MainActivity", "Camera could not start", error)
        showMessage(R.string.camera_error, withButton = false)
    }
}

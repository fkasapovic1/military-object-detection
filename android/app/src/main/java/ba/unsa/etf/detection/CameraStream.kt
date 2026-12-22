/*
 * Based on CameraScreen.kt from the LiteRT object detection sample,
 * https://github.com/google-ai-edge/litert-samples
 * Copyright 2024 The Google AI Edge Authors, Apache License 2.0 (see android/LICENSE-APACHE-2.0).
 * Changed: Views instead of Compose, a shared view port, current CameraX API and error handling.
 */
package ba.unsa.etf.detection

import androidx.activity.ComponentActivity
import androidx.camera.core.CameraSelector
import androidx.camera.core.ImageAnalysis
import androidx.camera.core.ImageProxy
import androidx.camera.core.Preview
import androidx.camera.core.UseCaseGroup
import androidx.camera.core.resolutionselector.AspectRatioStrategy
import androidx.camera.core.resolutionselector.ResolutionSelector
import androidx.camera.lifecycle.ProcessCameraProvider
import androidx.camera.view.PreviewView
import androidx.core.content.ContextCompat
import java.util.concurrent.Executors

/** Shows the back camera and passes the newest frame to [onFrame] on a background thread. */
class CameraStream(
    private val activity: ComponentActivity,
    private val previewView: PreviewView,
    private val onFrame: (ImageProxy) -> Unit,
    private val onError: (Exception) -> Unit,
) {
    private val executor = Executors.newSingleThreadExecutor()
    private var started = false

    fun start() {
        if (started) return
        started = true
        val future = ProcessCameraProvider.getInstance(activity)
        future.addListener({
            // The view port is only known after the preview has been laid out.
            previewView.post {
                if (activity.isDestroyed) return@post
                try {
                    bind(future.get())
                } catch (e: Exception) {
                    started = false
                    onError(e)
                }
            }
        }, ContextCompat.getMainExecutor(activity))
    }

    private fun bind(provider: ProcessCameraProvider) {
        val resolution = ResolutionSelector.Builder()
            .setAspectRatioStrategy(AspectRatioStrategy.RATIO_4_3_FALLBACK_AUTO_STRATEGY)
            .build()
        val preview = Preview.Builder().setResolutionSelector(resolution).build()
        preview.surfaceProvider = previewView.surfaceProvider

        val analysis = ImageAnalysis.Builder()
            .setResolutionSelector(resolution)
            .setBackpressureStrategy(ImageAnalysis.STRATEGY_KEEP_ONLY_LATEST)
            .setOutputImageFormat(ImageAnalysis.OUTPUT_IMAGE_FORMAT_RGBA_8888)
            .build()
        analysis.setAnalyzer(executor) { image -> image.use(onFrame) }

        // With one view port, the frame's cropRect is exactly the area visible on screen.
        val group = UseCaseGroup.Builder().addUseCase(preview).addUseCase(analysis)
        previewView.viewPort?.let(group::setViewPort)
        provider.unbindAll()
        provider.bindToLifecycle(activity, CameraSelector.DEFAULT_BACK_CAMERA, group.build())
    }

    /** Runs [cleanup] on the camera thread after the last frame. */
    fun close(cleanup: () -> Unit) {
        executor.execute(cleanup)
        executor.shutdown()
    }
}

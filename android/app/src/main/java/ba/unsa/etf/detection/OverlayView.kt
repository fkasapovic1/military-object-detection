package ba.unsa.etf.detection

import android.content.Context
import android.graphics.Canvas
import android.graphics.Color
import android.graphics.Paint
import android.util.AttributeSet
import android.view.View

/** Draws boxes with the object id, class name and score over the camera image. */
class OverlayView(context: Context, attrs: AttributeSet?) : View(context, attrs) {
    private val density = resources.displayMetrics.density
    private val box = Paint(Paint.ANTI_ALIAS_FLAG).apply {
        style = Paint.Style.STROKE
        strokeWidth = 3 * density
    }
    private val background = Paint()
    private val text = Paint(Paint.ANTI_ALIAS_FLAG).apply {
        color = Color.BLACK
        textSize = 14 * density
    }
    private var objects = emptyList<TrackedObject>()
    private var labels = emptyList<String>()

    fun show(objects: List<TrackedObject>, labels: List<String>) {
        this.objects = objects
        this.labels = labels
        invalidate()
    }

    override fun onDraw(canvas: Canvas) {
        super.onDraw(canvas)
        val padding = 4 * density
        val lineHeight = text.descent() - text.ascent()
        for ((id, d) in objects) {
            val color = COLORS[d.classId % COLORS.size]
            box.color = color
            background.color = color
            val left = d.left * width
            val top = d.top * height
            canvas.drawRect(left, top, d.right * width, d.bottom * height, box)

            val label = "#$id ${labels[d.classId]} ${(d.score * 100).toInt()}%"
            val labelWidth = text.measureText(label) + 2 * padding
            val x = left.coerceIn(0f, (width - labelWidth).coerceAtLeast(0f))
            val y = (top - lineHeight).coerceAtLeast(0f)
            canvas.drawRect(x, y, x + labelWidth, y + lineHeight, background)
            canvas.drawText(label, x + padding, y - text.ascent(), text)
        }
    }

    private companion object {
        /** Light colours, so black text stays readable on all of them. */
        val COLORS = intArrayOf(
            0xFF7FD1FF.toInt(), 0xFFFFB74D.toInt(), 0xFF81E08A.toInt(), 0xFFFF8A80.toInt(), 0xFFE1BEE7.toInt(),
            0xFFFFF176.toInt(), 0xFF80DEEA.toInt(), 0xFFF8BBD0.toInt(), 0xFFC5E1A5.toInt(), 0xFFD7CCC8.toInt(),
        )
    }
}

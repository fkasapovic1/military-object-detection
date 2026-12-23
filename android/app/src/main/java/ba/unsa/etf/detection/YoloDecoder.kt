package ba.unsa.etf.detection

/**
 * Turns raw YOLO output into detections.
 *
 * The output holds one column per candidate: centre x, centre y, width and height (0 to 1),
 * followed by one score per class. Rows are stored one after another.
 */
class YoloDecoder(
    private val classCount: Int,
    private val candidateCount: Int,
    private val minScore: Float = 0.1f, // low, because the tracker also uses uncertain detections
    private val maxIou: Float = 0.6f, // chosen on validation, see docs/EXPERIMENTS.md
    private val maxResults: Int = 100,
) {
    fun decode(output: FloatArray, letterbox: Letterbox): List<Detection> {
        require(output.size == (4 + classCount) * candidateCount) { "Unexpected output size ${output.size}" }
        val candidates = ArrayList<Detection>()
        for (i in 0 until candidateCount) {
            var classId = 0
            var score = 0f
            for (c in 0 until classCount) {
                val value = output[(4 + c) * candidateCount + i]
                if (value > score) {
                    score = value
                    classId = c
                }
            }
            if (score < minScore) continue
            val x = output[i]
            val y = output[candidateCount + i]
            val halfWidth = output[2 * candidateCount + i] / 2
            val halfHeight = output[3 * candidateCount + i] / 2
            val box = Detection(
                classId, score,
                letterbox.toImageX(x - halfWidth), letterbox.toImageY(y - halfHeight),
                letterbox.toImageX(x + halfWidth), letterbox.toImageY(y + halfHeight),
            )
            if (box.right > box.left && box.bottom > box.top) candidates += box
        }
        return removeDuplicates(candidates)
    }

    /** Non-maximum suppression: keeps the best of strongly overlapping boxes of one class. */
    private fun removeDuplicates(candidates: List<Detection>): List<Detection> {
        val kept = ArrayList<Detection>()
        for (box in candidates.sortedByDescending { it.score }) {
            if (kept.size == maxResults) break
            if (kept.none { it.classId == box.classId && it.iou(box) > maxIou }) kept += box
        }
        return kept
    }
}

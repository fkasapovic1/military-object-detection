package ba.unsa.etf.detection

/**
 * Pairs rows with columns so that the total [gain] is the highest possible (Hungarian algorithm).
 * Returns the column of each row, or -1. Pairs with no gain are left out.
 */
fun bestPairs(gain: Array<FloatArray>): IntArray {
    val columns = gain.firstOrNull()?.size ?: 0
    val size = maxOf(gain.size, columns) // the smaller side is filled up with zero gain
    fun cost(row: Int, column: Int) = -(gain.getOrNull(row)?.getOrNull(column) ?: 0f).toDouble()

    // Index 0 is a helper, so rows and columns are counted from 1 here.
    val rowPotential = DoubleArray(size + 1)
    val columnPotential = DoubleArray(size + 1)
    val rowOfColumn = IntArray(size + 1)
    val previous = IntArray(size + 1)
    for (row in 1..size) {
        rowOfColumn[0] = row
        var column = 0
        val slack = DoubleArray(size + 1) { Double.POSITIVE_INFINITY }
        val visited = BooleanArray(size + 1)
        do {
            visited[column] = true
            val current = rowOfColumn[column]
            var step = Double.POSITIVE_INFINITY
            var next = 0
            for (c in 1..size) {
                if (visited[c]) continue
                val reduced = cost(current - 1, c - 1) - rowPotential[current] - columnPotential[c]
                if (reduced < slack[c]) {
                    slack[c] = reduced
                    previous[c] = column
                }
                if (slack[c] < step) {
                    step = slack[c]
                    next = c
                }
            }
            for (c in 0..size) {
                if (visited[c]) {
                    rowPotential[rowOfColumn[c]] += step
                    columnPotential[c] -= step
                } else {
                    slack[c] -= step
                }
            }
            column = next
        } while (rowOfColumn[column] != 0)
        while (column != 0) {
            rowOfColumn[column] = rowOfColumn[previous[column]]
            column = previous[column]
        }
    }

    val result = IntArray(gain.size) { -1 }
    for (column in 1..columns) {
        val row = rowOfColumn[column] - 1
        if (row in gain.indices && gain[row][column - 1] > 0) result[row] = column - 1
    }
    return result
}

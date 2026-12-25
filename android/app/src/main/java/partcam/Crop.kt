package partcam

import kotlin.math.ceil
import kotlin.math.floor
import kotlin.math.max
import kotlin.math.min

/** Square crops of a picture for the network. Same arithmetic as partcam/crop.py; tests/evidence_cases.json checks it. */
data class Window(val x: Int, val y: Int, val side: Int)

/** Upright picture, one 0xAARRGGBB per pixel. */
class Pixels(val w: Int, val h: Int, val argb: IntArray)

object Crop {
    val ZOOM = doubleArrayOf(1.0, 0.72, 0.5, 0.34)
    private const val FILL = 128

    /** Which source pixels, with what share, make up every output pixel: area average down, linear up. */
    private class Weights(s: Int, size: Int) {
        val at = IntArray(size + 1)
        val first = IntArray(size)
        val w: DoubleArray

        init {
            val k = s.toDouble() / size
            val all = ArrayList<Double>()
            for (o in 0 until size) {
                val row = ArrayList<Double>()
                if (k >= 1) {
                    val a = o * k
                    val b = (o + 1) * k
                    first[o] = floor(a).toInt()
                    for (i in first[o] until min(s, ceil(b).toInt())) row += min(b, i + 1.0) - max(a, i.toDouble())
                } else {
                    val c = min(max((o + 0.5) * k - 0.5, 0.0), s - 1.0)
                    first[o] = floor(c).toInt()
                    row += 1 - (c - first[o])
                    if (c > first[o]) row += c - first[o]
                }
                val sum = row.sum()
                row.forEach { all += it / sum }
                at[o + 1] = all.size
            }
            w = all.toDoubleArray()
        }
    }

    private val cache = object : LinkedHashMap<Long, Weights>(32, 0.75f, true) {
        override fun removeEldestEntry(e: MutableMap.MutableEntry<Long, Weights>?) = size > 32
    }

    private fun weights(s: Int, size: Int) = synchronized(cache) { cache.getOrPut(s * 4096L + size) { Weights(s, size) } }

    /** size x size x 3 values 0..255. Outside the picture is grey. */
    fun crop(p: Pixels, q: Window, size: Int): IntArray {
        val m = weights(q.side, size)
        val mid = DoubleArray(q.side * size * 3)
        for (r in 0 until q.side) {
            val sy = q.y + r
            val row = if (sy in 0 until p.h) sy * p.w else -1
            for (o in 0 until size) {
                var red = 0.0
                var green = 0.0
                var blue = 0.0
                var sx = q.x + m.first[o]
                for (j in m.at[o] until m.at[o + 1]) {
                    val v = m.w[j]
                    if (row >= 0 && sx in 0 until p.w) {
                        val c = p.argb[row + sx]
                        red += v * (c shr 16 and 255)
                        green += v * (c shr 8 and 255)
                        blue += v * (c and 255)
                    } else {
                        red += v * FILL
                        green += v * FILL
                        blue += v * FILL
                    }
                    sx++
                }
                val i = (r * size + o) * 3
                mid[i] = red
                mid[i + 1] = green
                mid[i + 2] = blue
            }
        }
        val out = IntArray(size * size * 3)
        val line = DoubleArray(size * 3)
        for (o in 0 until size) {
            line.fill(0.0)
            var r = m.first[o]
            for (j in m.at[o] until m.at[o + 1]) {
                val v = m.w[j]
                val base = r * size * 3
                for (i in line.indices) line[i] += v * mid[base + i]
                r++
            }
            for (i in line.indices) out[o * size * 3 + i] = floor(line[i] + 0.5).toInt().coerceIn(0, 255)
        }
        return out
    }

    /** The four square windows around a point; by default the middle and the whole short side. */
    fun zooms(w: Int, h: Int, cx: Double? = null, cy: Double? = null, side: Double = min(w, h).toDouble()) = ZOOM.map { z ->
        val s = max(8, (side * z).toInt())
        Window(if (cx == null) Math.floorDiv(w - s, 2) else floor(cx - s / 2.0).toInt(), if (cy == null) Math.floorDiv(h - s, 2) else floor(cy - s / 2.0).toInt(), s)
    }

    /** Windows to look for a part that is not in the middle: four sizes, each moved by half its side. */
    fun places(w: Int, h: Int): List<Window> = buildList {
        for (f in doubleArrayOf(1.0, 0.7, 0.5, 0.35)) {
            val s = (min(w, h) * f).toInt()
            val nx = ceil((w - s) / (s * 0.5)).toInt() + 1
            val ny = ceil((h - s) / (s * 0.5)).toInt() + 1
            for (j in 0 until ny) for (i in 0 until nx) add(Window(
                if (nx > 1) floor((w - s).toDouble() * i / (nx - 1) + 0.5).toInt() else (w - s) / 2,
                if (ny > 1) floor((h - s).toDouble() * j / (ny - 1) + 0.5).toInt() else (h - s) / 2, s))
        }
    }
}

package partcam

import kotlin.math.abs
import kotlin.math.exp
import kotlin.math.ln
import kotlin.math.max
import kotlin.math.min

/** Network outputs for one crop: one number per part and a last one for "nothing in frame", and the unit-length embedding. */
class Look(val z: FloatArray, val e: FloatArray)

/** What the evidence needs to know about a part. */
interface Shape {
    val size: List<Double>
    val same: List<Int>
    val mirror: List<Int>
    val shape: List<Int>
}

enum class State { SURE, LIKELY, UNSURE }

class Answer(val state: State, val seen: Boolean, val top: Int, val p: Double, val gap: Double, val second: Int?, val views: Int, val ask: List<Int>, val post: DoubleArray)

/** The surest crop of one picture. `view` is set when the picture was counted. */
class Seen(val i: Int, val m: Double, val n: Double, val p: DoubleArray, val e: FloatArray, var none: Boolean = false, var view: Evidence.View? = null)

/** Evidence over several looks at one part. Port of partcam/evidence.py; tests/evidence_cases.json checks both. */
class Evidence(private val parts: List<Shape>, private val sure: Map<String, Double>) {
    class View(val e: FloatArray, var lp: DoubleArray, var no: Double) {
        var n = 1
        var picture: Any? = null
    }

    val shots = ArrayList<Pair<Int, FloatArray>>()
    var views = ArrayList<View>()
        private set
    var length = 0.0
    var rejected: MutableSet<Int> = HashSet()
    var skip: List<FloatArray> = emptyList()
    private var none = 0
    private val odd = ArrayList<View>()

    fun clear() {
        views = ArrayList()
        none = 0
        odd.clear()
        length = 0.0
        rejected = HashSet()
        skip = emptyList()
    }

    fun look(looks: List<Look>, camera: Boolean = false): Seen {
        val b = surest(looks)
        if (b.none) {
            none++
            if (camera && none >= 3) clear()
            return b
        }
        none = 0
        if (camera && skip.isNotEmpty()) { // the part that was just confirmed is still there
            if (skip.any { dot(it, b.e) > MERGE }) return b
            skip = emptyList()
        }
        val fresh = View(b.e, DoubleArray(b.p.size) { max(ln(max(b.p[it], 1e-30)), FLOOR) }, ln(max(b.n, 1e-9)))
        if (camera && views.isNotEmpty()) { // another part was put down without an empty frame between
            if (b.m > SWAP_P && posterior(false)[top(b.p)] < SWAP_POST) {
                odd += fresh
                if (odd.size >= SWAP_LOOKS) {
                    clear()
                    views += fresh
                    b.view = fresh
                }
                return b
            }
            odd.clear()
        }
        var near: View? = null
        var c = MERGE
        for (v in views) dot(v.e, b.e).let { if (it > c) { c = it; near = v } }
        val v = near
        if (v != null) { // the same side again: average, do not count twice
            v.n++
            val k = min(v.n, 6)
            v.lp = DoubleArray(v.lp.size) { v.lp[it] + (fresh.lp[it] - v.lp[it]) / k }
            v.no += (fresh.no - v.no) / k
        } else {
            views += fresh
            if (views.size > MOST_VIEWS) views.removeAt(0)
        }
        b.view = v ?: fresh
        return b
    }

    private fun sum(length: Boolean, confirmed: Boolean): DoubleArray {
        val s = DoubleArray(parts.size)
        for (v in views) {
            for (i in s.indices) s[i] += v.lp[i]
            if (confirmed) {
                val near = HashMap<Int, Double>()
                for ((i, e) in shots) near[i] = max(near[i] ?: -1.0, dot(e, v.e))
                for ((i, d) in near) s[i] += KNN_WEIGHT * max(0.0, (d - KNN_FROM) / (1 - KNN_FROM))
            }
        }
        if (length && this.length > 0) parts.forEachIndexed { i, p ->
            val d = (p.size[0] - this.length) / (0.7 + 0.006 * p.size[0])
            s[i] += max(-12.0, -0.5 * d * d)
        }
        for (i in rejected) s[i] = -1e9
        return s
    }

    fun posterior(length: Boolean = true) = softmax(sum(length, true))

    fun twins(i: Int): Set<Int> = setOf(i) + parts[i].same

    fun answer(camera: Boolean = false): Answer? {
        val n = views.size
        if (n == 0 || rejected.size >= parts.size) return null
        val post = posterior()
        val net = sum(true, false)
        val order = post.indices.sortedByDescending { post[it] }
        val first = order[0]
        val same = twins(first)
        val second = order.firstOrNull { it !in same && it !in rejected }
        val own = same.maxOf { net[it] }
        val rest = net.indices.filter { it !in same && it !in rejected }.maxOfOrNull { net[it] }
        val gap = if (rest != null) (own - rest) / n else 0.0
        // "nothing in frame" of the chosen crops, geometric mean over the views: a room or a stranger is no part of the set
        val seen = exp(views.sumOf { it.no } / n) <= (sure["none"] ?: EMPTY)
        val certain = seen && gap >= sure.getValue(min(n, 3).toString()) && rejected.isEmpty() && (!camera || views.sumOf { it.n } >= LEAST_FRAMES)
        val p = same.sumOf { post[it] }
        var ask = emptyList<Int>()
        if (length == 0.0 && !certain) { // a picture has no scale, a ruler has
            ask = parts[first].shape.filter { it !in rejected && post[it] > 0.02 }
            if (ask.isEmpty() && second != null && post[second] > 0.1) {
                val a = parts[first].size[0]
                val b = parts[second].size[0]
                if (abs(a - b) > max(2.0, 0.08 * max(a, b))) ask = listOf(second)
            }
        }
        return Answer(if (certain) State.SURE else if (seen && p > LIKELY) State.LIKELY else State.UNSURE, seen, first, p, gap, second, n, if (ask.isEmpty()) ask else listOf(first) + ask, post)
    }

    fun reject() {
        answer()?.let { rejected.addAll(twins(it.top)) }
    }

    /** Remember up to four views of part i as examples and start over. Returns their embeddings. */
    fun confirm(i: Int): List<FloatArray> {
        val e = views.takeLast(4).map { it.e }
        e.forEach { shots += i to it }
        clear()
        skip = e
        return e
    }

    companion object {
        private val FLOOR = ln(3e-4)
        private const val NONE = 0.5
        private const val MERGE = 0.9
        private const val LIKELY = 0.55
        private const val KNN_WEIGHT = 4.0
        private const val KNN_FROM = 0.85
        private const val SWAP_P = 0.6
        private const val SWAP_POST = 0.02
        private const val SWAP_LOOKS = 4
        private const val MOST_VIEWS = 10
        private const val LEAST_FRAMES = 3
        private const val EMPTY = 0.02 // most "nothing in frame" that LIKELY and SURE allow, when the pack does not say

        fun dot(a: FloatArray, b: FloatArray): Double {
            var s = 0.0
            for (i in a.indices) s += a[i].toDouble() * b[i]
            return s
        }

        private fun top(a: DoubleArray) = a.indices.maxByOrNull { a[it] }!!

        fun softmax(z: DoubleArray): DoubleArray {
            val m = z.max()
            val p = DoubleArray(z.size) { exp(z[it] - m) }
            val s = p.sum()
            return DoubleArray(p.size) { p[it] / s }
        }

        /** Of several crops of one picture keep the one with the most certain part. */
        fun surest(looks: List<Look>): Seen {
            var best: Seen? = null
            var lone = 1.0
            looks.forEachIndexed { i, l ->
                val p = softmax(DoubleArray(l.z.size) { l.z[it].toDouble() })
                lone = min(lone, p.last())
                val q = p.copyOf(p.size - 1)
                val m = q.max()
                if (best == null || m > best!!.m) {
                    val s = max(q.sum(), 1e-9)
                    best = Seen(i, m, p.last(), DoubleArray(q.size) { q[it] / s }, l.e)
                }
            }
            return best!!.also { it.none = lone > NONE }
        }
    }
}

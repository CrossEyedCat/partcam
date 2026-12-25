package partcam

import org.json.JSONArray
import org.json.JSONObject
import org.junit.Assert.assertArrayEquals
import org.junit.Assert.assertEquals
import org.junit.Assert.assertNull
import org.junit.Test

/** The same recorded cases as the Python and JavaScript versions. */
class EvidenceTest {
    private val c = JSONObject(javaClass.getResource("/evidence_cases.json")!!.readText())
    private fun ints(a: JSONArray) = List(a.length()) { a.getInt(it) }
    private fun floats(a: JSONArray) = FloatArray(a.length()) { a.getDouble(it).toFloat() }

    private class P(override val size: List<Double>, override val same: List<Int>, override val mirror: List<Int>, override val shape: List<Int>) : Shape

    @Test
    fun cases() {
        val parts = c.getJSONArray("parts").let { a ->
            List(a.length()) { i -> a.getJSONObject(i).let { p -> P(List(3) { p.getJSONArray("size").getDouble(it) }, ints(p.getJSONArray("same")), ints(p.getJSONArray("mirror")), ints(p.getJSONArray("shape"))) } }
        }
        val sure = c.getJSONObject("sure").let { s -> s.keys().asSequence().toList().associateWith { s.getDouble(it) } }
        val cases = c.getJSONArray("cases")
        for (k in 0 until cases.length()) {
            val q = cases.getJSONObject(k)
            val camera = q.getBoolean("camera")
            val e = Evidence(parts, sure)
            val steps = q.getJSONArray("steps")
            for (i in 0 until steps.length()) {
                val s = steps.getJSONArray(i)
                when (s.getString(0)) {
                    "look" -> e.look(s.getJSONArray(1).let { l -> List(l.length()) { l.getJSONArray(it).let { x -> Look(floats(x.getJSONArray(0)), floats(x.getJSONArray(1))) } } }, camera)
                    "length" -> e.length = s.getDouble(1)
                    "reject" -> e.reject()
                    "confirm" -> e.confirm(s.getInt(1))
                }
                val a = e.answer(camera)
                val at = "case $k step $i"
                if (q.getJSONArray("expect").isNull(i)) { assertNull(at, a); continue }
                val w = q.getJSONArray("expect").getJSONObject(i)
                assertEquals(at, w.getString("state"), a!!.state.name.lowercase())
                assertEquals(at, w.getInt("top"), a.top)
                assertEquals(at, if (w.isNull("second")) null else w.getInt("second"), a.second)
                assertEquals(at, w.getInt("views"), a.views)
                assertEquals(at, ints(w.getJSONArray("ask")), a.ask)
                assertEquals(at, w.getDouble("p"), a.p, 1e-4)
                assertEquals(at, w.getDouble("gap"), a.gap, 1e-4)
            }
        }
    }

    @Test
    fun crops() {
        val p = c.getJSONObject("picture")
        val rgb = ints(p.getJSONArray("rgb"))
        val px = Pixels(p.getInt("w"), p.getInt("h"), IntArray(rgb.size / 3) { (255 shl 24) or (rgb[it * 3] shl 16) or (rgb[it * 3 + 1] shl 8) or rgb[it * 3 + 2] })
        val k = c.getJSONArray("crops")
        fun window(a: JSONArray) = Window(a.getInt(0), a.getInt(1), a.getInt(2))
        for (i in 0 until k.length()) k.getJSONObject(i).let { assertArrayEquals("crop $i", ints(it.getJSONArray("expect")).toIntArray(), Crop.crop(px, window(it.getJSONArray("window")), it.getInt("size"))) }
        val z = c.getJSONArray("windows")
        for (i in 0 until z.length()) {
            val q = z.getJSONObject(i)
            val at = q.optJSONArray("at")
            fun list(k: String) = q.getJSONArray(k).let { a -> List(a.length()) { window(a.getJSONArray(it)) } }
            val w = q.getInt("w")
            val h = q.getInt("h")
            assertEquals(list("zooms"), if (at == null) Crop.zooms(w, h) else Crop.zooms(w, h, at.getDouble(0), at.getDouble(1), at.getDouble(2)))
            assertEquals(list("places"), Crop.places(w, h))
        }
    }
}

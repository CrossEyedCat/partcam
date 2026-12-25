package partcam

import android.graphics.Bitmap
import android.graphics.BitmapFactory
import org.json.JSONArray
import org.json.JSONObject
import java.io.InputStream
import java.security.MessageDigest
import java.util.zip.ZipInputStream

class About(val title: String, val author: String, val license: String, val licenseUrl: String, val source: String) {
    val short: String
        get() = license.lowercase().let {
            when {
                "public domain" in it || "cc0" in it -> "public domain"
                "share alike" in it || "sharealike" in it || "by-sa" in it -> "CC BY-SA"
                "attribution" in it || "cc by" in it -> "CC BY"
                else -> license
            }
        }
}

class Part(
    val name: String, override val size: List<Double>, val copies: Int,
    override val same: List<Int>, override val mirror: List<Int>, override val shape: List<Int>,
    val check: List<String>, private val picture: ByteArray?, val pictureMm: Double, val about: About?
) : Shape {
    val image: Bitmap? by lazy { picture?.let { BitmapFactory.decodeByteArray(it, 0, it.size) } }
}

/** An open .partcam file, see docs/PACK.md */
class Pack(val id: String, val name: String, val note: String, val input: Int, val mean: FloatArray, val std: FloatArray, val sure: Map<String, Double>, val parts: List<Part>, val model: ByteArray) {
    companion object {
        class Bad(message: String) : Exception(message)

        private const val MOST = 300_000_000L // unpacked bytes, against broken or hostile files

        fun open(input: InputStream): Pack {
            val files = HashMap<String, ByteArray>()
            val digest = MessageDigest.getInstance("SHA-256")
            var left = MOST
            try {
                ZipInputStream(input.buffered()).use { z ->
                    while (true) {
                        val e = z.nextEntry ?: break
                        val out = java.io.ByteArrayOutputStream()
                        val buffer = ByteArray(65536)
                        while (true) {
                            val n = z.read(buffer)
                            if (n < 0) break
                            left -= n
                            if (left < 0) throw Bad("The file is too large")
                            out.write(buffer, 0, n)
                        }
                        files[e.name] = out.toByteArray().also { digest.update(e.name.toByteArray()); digest.update(it) }
                    }
                }
            } catch (e: java.util.zip.ZipException) {
                throw Bad("The file is damaged")
            }
            val j = files["pack.json"]?.let { runCatching { JSONObject(String(it)) }.getOrNull() } ?: throw Bad("This is not a .partcam file")
            if (j.optInt("format") != 1) throw Bad("This set was made for a newer version of partcam")
            try {
                val m = j.getJSONObject("model")
                val list = j.getJSONArray("parts")
                val n = list.length()
                fun links(a: JSONArray) = List(a.length()) { a.getInt(it).also { i -> require(i in 0 until n) } }
                val parts = List(n) { i ->
                    val p = list.getJSONObject(i)
                    val a = p.optJSONObject("about")
                    Part(
                        p.getString("name"), List(3) { p.getJSONArray("size").getDouble(it) }, p.optInt("copies", 1),
                        links(p.getJSONArray("same")), links(p.getJSONArray("mirror")), links(p.getJSONArray("shape")),
                        p.optJSONArray("check")?.let { c -> List(c.length()) { c.getString(it) } } ?: emptyList(),
                        files[p.optString("picture")], p.optDouble("picture_mm", p.getJSONArray("size").getDouble(0)),
                        a?.let { About(it.optString("title"), it.optString("author"), it.optString("license"), it.optString("license_url"), it.optString("source")) })
                }
                require(n > 1 && m.getInt("none") == n)
                fun floats(k: String) = m.getJSONArray(k).let { a -> FloatArray(3) { a.getDouble(it).toFloat() } }
                val s = j.getJSONObject("sure")
                return Pack(digest.digest().take(8).joinToString("") { "%02x".format(it) }, j.getString("name"), j.optString("note"), m.getInt("input"), floats("mean"), floats("std"),
                    listOf("1", "2", "3").associateWith { s.getDouble(it) } + (if (s.has("none")) mapOf("none" to s.getDouble("none")) else emptyMap()), parts, files.getValue(m.getString("file")))
            } catch (e: Exception) {
                throw Bad("The file is damaged")
            }
        }
    }
}

package partcam

import android.content.Context
import android.graphics.Bitmap
import org.json.JSONArray
import org.json.JSONObject
import java.io.File
import java.io.InputStream
import java.io.OutputStream
import java.util.zip.ZipEntry
import java.util.zip.ZipOutputStream

class SetInfo(val id: String, val name: String, val count: Int)

/** A confirmed part with the views that led to it. */
class Found(val file: File, val part: Int, val name: String, val time: Long, val views: List<FloatArray>, val photos: List<File>)

/** Sets and confirmed parts in the app's own folder. */
class Store(private val app: Context) {
    private val packs = File(app.filesDir, "sets").apply { mkdirs() }
    private val prefs = app.getSharedPreferences("app", Context.MODE_PRIVATE)
    var last: String
        get() = prefs.getString("set", "")!!
        set(v) = prefs.edit().putString("set", v).apply()

    fun sample(): InputStream = app.assets.open(SAMPLE)
    fun open(id: String): InputStream = File(packs, "$id.partcam").inputStream()

    fun sets(): List<SetInfo> = packs.listFiles { f -> f.extension == "json" }.orEmpty().sortedBy { it.lastModified() }.mapNotNull { f ->
        runCatching { JSONObject(f.readText()).let { SetInfo(f.nameWithoutExtension, it.getString("name"), it.getInt("count")) } }.getOrNull()
    }

    /** Copy first, then check: a broken file never becomes a set. */
    fun add(input: InputStream): Pack {
        val t = File.createTempFile("new", ".tmp", app.cacheDir)
        try {
            input.use { i -> t.outputStream().use { i.copyTo(it) } }
            val p = t.inputStream().use { Pack.open(it) }
            t.copyTo(File(packs, "${p.id}.partcam"), overwrite = true)
            File(packs, "${p.id}.json").writeText(JSONObject().put("name", p.name).put("count", p.parts.size).toString())
            return p
        } finally {
            t.delete()
        }
    }

    fun remove(id: String) {
        File(packs, "$id.json").delete()
        File(packs, "$id.partcam").delete()
    }

    private fun folder(pack: String) = File(app.filesDir, "found/$pack").apply { mkdirs() }

    fun found(pack: String): List<Found> = folder(pack).listFiles { f -> f.extension == "json" }.orEmpty().sortedBy { it.name }.mapNotNull { f ->
        runCatching {
            val j = JSONObject(f.readText())
            val v = j.getJSONArray("views")
            Found(f, j.getInt("part"), j.getString("name"), j.getLong("time"),
                List(v.length()) { i -> v.getJSONArray(i).let { a -> FloatArray(a.length()) { a.getDouble(it).toFloat() } } }, photos(f))
        }.getOrNull()
    }

    private fun photos(f: File) = (1..4).map { File(f.parentFile, "${f.nameWithoutExtension}-$it.jpg") }.filter { it.exists() }

    fun save(pack: String, part: Int, name: String, views: List<FloatArray>, pictures: List<Bitmap>): Found {
        val time = System.currentTimeMillis()
        val f = File(folder(pack), "$time.json")
        pictures.forEachIndexed { i, b -> File(f.parentFile, "$time-${i + 1}.jpg").outputStream().use { b.compress(Bitmap.CompressFormat.JPEG, 90, it) } }
        f.writeText(JSONObject().put("part", part).put("name", name).put("time", time)
            .put("views", JSONArray(views.map { v -> JSONArray(v.map { it.toDouble() }) })).toString())
        return Found(f, part, name, time, views, photos(f))
    }

    fun forget(f: Found) {
        f.photos.forEach { it.delete() }
        f.file.delete()
    }

    fun export(set: String, found: List<Found>, out: OutputStream) = ZipOutputStream(out).use { z ->
        val rows = JSONArray()
        found.forEachIndexed { k, f ->
            val names = f.photos.mapIndexed { j, p ->
                val n = "${f.name.replace(Regex("""[\\/:*?"<>|]"""), "_")}/${k + 1}-${j + 1}.jpg"
                z.putNextEntry(ZipEntry(n))
                p.inputStream().use { it.copyTo(z) }
                n
            }
            rows.put(JSONObject().put("part", f.name).put("time", java.time.Instant.ofEpochMilli(f.time).toString()).put("photos", JSONArray(names)))
        }
        z.putNextEntry(ZipEntry("confirmed.json"))
        z.write(JSONObject().put("set", set).put("confirmed", rows).toString(1).toByteArray())
    }

    companion object {
        const val SAMPLE = "sample/thingiprint-80.partcam"
    }
}

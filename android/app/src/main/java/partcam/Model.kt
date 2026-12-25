package partcam

import android.app.Application
import android.graphics.Bitmap
import android.net.Uri
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableIntStateOf
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.setValue
import androidx.lifecycle.AndroidViewModel
import androidx.lifecycle.viewModelScope
import kotlinx.coroutines.Job
import kotlinx.coroutines.asCoroutineDispatcher
import kotlinx.coroutines.launch
import org.json.JSONObject
import java.util.concurrent.Executors
import kotlin.math.abs
import kotlin.math.min

enum class Mode { IDLE, CAMERA, PHOTO }

/** One square picture of a view: small for the screen, large for the export. */
class Snap(val small: Bitmap, val large: Bitmap)

class Shot(val bitmap: Bitmap, val small: Bitmap) {
    var found: Net.Found? = null
    var seen: Seen? = null
}

/** Everything the screen needs about the current part. A new object after every look. */
class Now(
    val answer: Answer? = null, val rejected: Set<Int> = emptySet(), val length: Double = 0.0, val none: Boolean = false, val skip: Boolean = false,
    /** where the part is, as x, y, side in shares of the middle square (camera) or in pixels of the photo */
    val box: Triple<Float, Float, Float>? = null, val views: List<Bitmap> = emptyList(), val counted: Int = 0
)

class Try(val files: List<String>, val picture: Bitmap?)

class Model(private val app: Application) : AndroidViewModel(app) {
    private val store = Store(app)
    /** The network and the evidence live on this one thread. */
    val worker = Executors.newSingleThreadExecutor()
    private val work = worker.asCoroutineDispatcher()

    var pack by mutableStateOf<Pack?>(null); private set
    var sets by mutableStateOf<List<SetInfo>>(emptyList()); private set
    var found by mutableStateOf<List<Found>>(emptyList()); private set
    var mode by mutableStateOf(Mode.IDLE); private set
    var shots by mutableStateOf<List<Shot>>(emptyList()); private set
    var index by mutableIntStateOf(0); private set
    var now by mutableStateOf(Now()); private set
    var chosen by mutableStateOf<Int?>(null); private set
    var asking by mutableStateOf<List<Int>?>(null); private set
    var typed by mutableStateOf(""); private set
    var confirmed by mutableStateOf<Found?>(null); private set
    var message by mutableStateOf<String?>(null)
    var onSets by mutableStateOf(false)
    var tries by mutableStateOf<List<Try>>(emptyList()); private set
    val isSample get() = pack?.let { p -> sets.none { it.id == p.id } } ?: true

    private var net: Net? = null
    private var evidence: Evidence? = null
    private var zoom = 0
    private var beat = 0
    @Volatile private var run = 0
    private val start: Job

    init {
        start = viewModelScope.launch(work) {
            sets = store.sets()
            val id = store.last
            val own = if (sets.any { it.id == id }) runCatching { store.open(id).use { Pack.open(it) } }.getOrNull() else null
            try { use(own ?: sample()) } catch (e: Pack.Companion.Bad) { use(sample()) }
            val j = JSONObject(app.assets.open("sample/photos/photos.json").use { it.readBytes().decodeToString() }).getJSONArray("sets")
            tries = List(j.length()) { i ->
                val f = j.getJSONObject(i).getJSONArray("files").let { a -> List(a.length()) { a.getString(it) } }
                Try(f, Photo.open({ app.assets.open("sample/photos/" + f[0]) }, 200)?.let { square(it, 200) })
            }
        }
    }

    private fun act(f: suspend () -> Unit) = viewModelScope.launch(work) {
        start.join()
        try { f() } catch (e: Pack.Companion.Bad) { message = e.message } catch (e: java.io.IOException) { message = "The file did not open" }
    }

    /* ---------- sets ---------- */
    private fun sample() = store.sample().use { Pack.open(it) }

    /** The new network first: if it does not load, the old set stays in use. */
    private fun use(p: Pack) {
        val next = try { Net(p) } catch (e: Exception) { throw Pack.Companion.Bad("The file is damaged") }
        reset()
        net?.close()
        net = next
        val e = Evidence(p.parts, p.sure)
        evidence = e
        found = store.found(p.id)
        examples()
        store.last = p.id
        pack = p
    }

    private fun examples() = evidence!!.shots.let { s -> s.clear(); for (f in found) for (v in f.views) s += f.part to v }

    fun open(uri: Uri) = act {
        val p = store.add(app.contentResolver.openInputStream(uri) ?: throw java.io.IOException())
        try { use(p) } catch (e: Pack.Companion.Bad) { store.remove(p.id); throw e } finally { sets = store.sets() }
        onSets = true
        message = "${p.name} is open"
    }

    /** An empty id is the sample set. */
    fun switchTo(id: String) = act { use(if (id.isEmpty()) sample() else store.open(id).use { Pack.open(it) }) }

    fun remove(id: String) = act {
        store.remove(id)
        sets = store.sets()
        if (pack?.id == id) use(sample())
    }

    /* ---------- pictures ---------- */
    private fun reset() {
        run++
        mode = Mode.IDLE
        shots = emptyList()
        index = 0
        fresh()
    }

    private fun fresh() {
        evidence?.clear()
        chosen = null; asking = null; confirmed = null; typed = ""
        zoom = 0; beat = 0
        now = Now()
    }

    fun close() = act { reset() }
    fun camera() = act { reset(); mode = Mode.CAMERA }
    fun again() = act { if (mode == Mode.PHOTO) reset() else fresh() }

    /** One upright square camera picture. Called on the worker thread. */
    fun frame(b: Bitmap) {
        val e = evidence ?: return
        val n = net ?: return
        if (mode != Mode.CAMERA || confirmed != null || asking != null) return
        val z = Crop.zooms(b.width, b.height)
        val near = zoom + if (beat % 2 == 1) 1 else -1
        val ix = if (e.views.isEmpty() || beat % 5 == 0) listOf(0, 1, 2, 3) else listOf(zoom, if (near in z.indices) near else if (zoom > 0) zoom - 1 else 1)
        beat++
        val had = e.views.size
        val s = e.look(n.look(Photo.pixels(b), ix.map { z[it] }), true)
        val q = z[ix[s.i]]
        zoom = ix[s.i]
        if (e.views.size < had) chosen = null
        s.view?.let { if (it.picture == null) it.picture = snap(b, q) }
        val k = b.width.toFloat()
        show(s.none, if (s.none) null else Triple(q.x / k, q.y / k, q.side / k))
    }

    private fun snap(b: Bitmap, w: Window) = Snap(Photo.cut(b, w, 168), Photo.cut(b, w, 1024))

    private fun show(none: Boolean, box: Triple<Float, Float, Float>?) {
        val e = evidence!!
        now = Now(e.answer(mode == Mode.CAMERA), e.rejected.toSet(), e.length, none, e.skip.isNotEmpty(), box, e.views.mapNotNull { (it.picture as? Snap)?.small }, shots.count { it.seen?.none == false })
    }

    fun photos(uris: List<Uri>) = add(uris.map { u -> { Photo.open(app, u) } })
    fun tryOut(t: Try) = add(t.files.map { f -> { Photo.open({ app.assets.open("sample/photos/$f") }) } })

    private fun add(list: List<() -> Bitmap?>) = act {
        if (list.isEmpty()) return@act
        if (mode != Mode.PHOTO || confirmed != null) { reset(); mode = Mode.PHOTO }
        onSets = false
        for (get in list) {
            if (shots.size >= MOST_PHOTOS) { message = "$MOST_PHOTOS photos are enough"; break }
            val b = get()
            if (b == null) { message = "This file did not open as a photo"; continue }
            val s = Shot(b, square(b, 168))
            shots = shots + s
            index = shots.lastIndex
            now = Now(now.answer, now.rejected, now.length, views = now.views)
            s.found = net!!.analyse(Photo.pixels(b))
        }
        if (shots.isEmpty()) reset() else replay()
    }

    private fun square(b: Bitmap, n: Int): Bitmap {
        val s = min(b.width, b.height)
        return Photo.cut(b, Window((b.width - s) / 2, (b.height - s) / 2, s), n)
    }

    /** A photo can be looked at again at another place, so the evidence is always built from all of them. */
    private fun replay() {
        val e = evidence!!
        val length = e.length
        val rejected = e.rejected
        e.clear()
        e.length = length
        e.rejected = rejected
        for (s in shots) s.found?.let { f ->
            val b = e.look(f.looks)
            s.seen = b
            b.view?.let { if (it.picture == null) it.picture = snap(s.bitmap, f.windows[b.i]) }
        }
        chosen = null
        photo(index)
    }

    private fun photo(i: Int) {
        index = i
        val s = shots.getOrNull(i)
        val b = s?.seen
        val w = if (b != null && !b.none) s.found!!.windows[b.i] else null
        show(b?.none == true, w?.let { Triple(it.x.toFloat(), it.y.toFloat(), it.side.toFloat()) })
    }

    fun pick(i: Int) = act { if (mode == Mode.PHOTO && confirmed == null) photo(i) }

    /** The person says where the part is, in pixels of the photo. */
    fun point(x: Float, y: Float) = act {
        val s = shots.getOrNull(index) ?: return@act
        if (mode != Mode.PHOTO || confirmed != null || asking != null) return@act
        s.found = net!!.analyse(Photo.pixels(s.bitmap), x.toDouble() to y.toDouble())
        replay()
    }

    /* ---------- answers ---------- */
    private fun redraw() = show(now.none, now.box)
    fun choose(i: Int) { chosen = i }
    fun reject() = act { evidence!!.reject(); chosen = null; redraw() }
    fun ask() { now.answer?.ask?.take(2)?.takeIf { it.size == 2 }?.let { chosen = it[0]; typed = ""; asking = it } }
    fun back() { asking = null; chosen = null }
    fun size(i: Int) { chosen = i; typed = "" }

    val measured get() = typed.replace(',', '.').toDoubleOrNull()?.takeIf { it > 0 && it < 2000 }

    fun type(t: String) {
        typed = t.take(8)
        val v = measured
        val p = pack!!.parts
        chosen = if (v == null) null else asking?.minByOrNull { abs(p[it].size[0] - v) }?.takeIf { abs(p[it].size[0] - v) <= 2 * (0.7 + 0.006 * p[it].size[0]) }
    }

    fun answerLength() {
        val c = chosen
        if (c != null) return yes(c)
        val v = measured ?: return
        act { evidence!!.length = v; asking = null; redraw() }
    }

    fun forgetLength() = act { evidence!!.length = 0.0; redraw() }

    fun yes(i: Int) {
        act {
            val e = evidence!!
            val p = pack!!
            if (confirmed != null) return@act
            val pictures = e.views.takeLast(4).mapNotNull { (it.picture as? Snap)?.large }
            val f = store.save(p.id, i, p.parts[i].name, e.confirm(i), pictures)
            chosen = null; asking = null; typed = ""
            confirmed = f
            found = found + f
        }
    }

    fun undo() = act {
        val f = confirmed ?: return@act
        confirmed = null
        forget(listOf(f))
        evidence!!.skip = emptyList()
        if (mode == Mode.PHOTO) replay() else redraw()
    }

    fun next() = act {
        confirmed = null
        if (mode == Mode.PHOTO) reset() else show(false, null)
    }

    private fun forget(l: List<Found>) {
        l.forEach(store::forget)
        found = found - l.toSet()
        examples()
    }

    fun forgetPart(i: Int) = act { forget(found.filter { it.part == i }) }

    fun export(uri: Uri) = act {
        store.export(pack!!.name, found, app.contentResolver.openOutputStream(uri) ?: throw java.io.IOException())
        message = "Photos saved"
    }

    override fun onCleared() {
        worker.execute { net?.close() }
        worker.shutdown()
    }

    companion object {
        const val MOST_PHOTOS = 12
    }
}

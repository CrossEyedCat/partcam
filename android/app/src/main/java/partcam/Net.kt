package partcam

import ai.onnxruntime.OnnxTensor
import ai.onnxruntime.OrtEnvironment
import ai.onnxruntime.OrtSession
import android.content.Context
import android.graphics.Bitmap
import android.graphics.BitmapFactory
import android.graphics.Matrix
import android.net.Uri
import androidx.exifinterface.media.ExifInterface
import java.io.InputStream
import java.nio.ByteBuffer
import java.nio.ByteOrder
import kotlin.math.max
import kotlin.math.roundToInt

/** The network of one set. Not thread safe: the model uses it from one thread. */
class Net(private val pack: Pack) : AutoCloseable {
    private val env = OrtEnvironment.getEnvironment().apply { setTelemetry(false) }
    private val session: OrtSession = OrtSession.SessionOptions().use {
        it.setIntraOpNumThreads((Runtime.getRuntime().availableProcessors() / 2).coerceIn(1, 4))
        env.createSession(pack.model, it)
    }

    init { // a broken file must show here, before it replaces the set in use
        try {
            val n = pack.input
            require(run(Pixels(n, n, IntArray(n * n)), listOf(Window(0, 0, n)))[0].z.size == pack.parts.size + 1)
        } catch (e: Exception) {
            session.close()
            throw e
        }
    }

    fun look(p: Pixels, windows: List<Window>): List<Look> = windows.chunked(4).flatMap { run(p, it) }

    private fun run(p: Pixels, windows: List<Window>): List<Look> {
        val n = pack.input
        val x = ByteBuffer.allocateDirect(windows.size * 3 * n * n * 4).order(ByteOrder.nativeOrder()).asFloatBuffer()
        for (w in windows) {
            val c = Crop.crop(p, w, n)
            for (k in 0 until 3) for (i in 0 until n * n) x.put((c[i * 3 + k] / 255f - pack.mean[k]) / pack.std[k])
        }
        x.rewind()
        OnnxTensor.createTensor(env, x, longArrayOf(windows.size.toLong(), 3, n.toLong(), n.toLong())).use { t ->
            session.run(mapOf("image" to t)).use { r ->
                @Suppress("UNCHECKED_CAST") val z = r["logits"].get().value as Array<FloatArray>
                @Suppress("UNCHECKED_CAST") val e = r["embedding"].get().value as Array<FloatArray>
                return z.indices.map { Look(z[it], e[it]) }
            }
        }
    }

    class Found(val windows: List<Window>, val looks: List<Look>)

    /** One photo. The middle first; if nothing is there, the whole photo is searched. `spot`: only around that point. */
    fun analyse(p: Pixels, spot: Pair<Double, Double>? = null): Found {
        val windows = if (spot != null) Crop.zooms(p.w, p.h, spot.first, spot.second, minOf(p.w, p.h) * 0.6) else Crop.zooms(p.w, p.h)
        val looks = look(p, windows)
        if (spot != null || !Evidence.surest(looks).none) return Found(windows, looks)
        val all = Crop.places(p.w, p.h)
        val b = Evidence.surest(look(p, all))
        if (b.none) return Found(windows, looks)
        val q = all[b.i]
        val near = Crop.zooms(p.w, p.h, q.x + q.side / 2.0, q.y + q.side / 2.0, q.side.toDouble())
        return Found(near, look(p, near))
    }

    override fun close() = session.close()
}

object Photo {
    /** Decode the right way up, at most `most` pixels wide or high. */
    fun open(open: () -> InputStream?, most: Int = 1600): Bitmap? {
        val o = BitmapFactory.Options().apply { inJustDecodeBounds = true }
        (open() ?: return null).use { BitmapFactory.decodeStream(it, null, o) } // only the size, so the result is null
        val big = max(o.outWidth, o.outHeight)
        if (big <= 0) return null
        o.inJustDecodeBounds = false
        o.inSampleSize = 1
        while (big / (o.inSampleSize * 2) >= most) o.inSampleSize *= 2
        val b = open()?.use { BitmapFactory.decodeStream(it, null, o) } ?: return null
        val turn = runCatching { open()?.use { ExifInterface(it) } }.getOrNull()
        val k = minOf(1f, most.toFloat() / max(b.width, b.height))
        val m = Matrix()
        if (k < 1f) m.postScale(((b.width * k).roundToInt()) / b.width.toFloat(), ((b.height * k).roundToInt()) / b.height.toFloat())
        if (turn != null) {
            if (turn.isFlipped) m.postScale(-1f, 1f)
            m.postRotate(turn.rotationDegrees.toFloat())
        }
        return if (m.isIdentity) b else Bitmap.createBitmap(b, 0, 0, b.width, b.height, m, true)
    }

    fun open(c: Context, u: Uri) = runCatching { open({ c.contentResolver.openInputStream(u) }) }.getOrNull()

    fun pixels(b: Bitmap): Pixels {
        val s = if (b.config == Bitmap.Config.ARGB_8888) b else b.copy(Bitmap.Config.ARGB_8888, false)
        return Pixels(s.width, s.height, IntArray(s.width * s.height).also { s.getPixels(it, 0, s.width, 0, 0, s.width, s.height) })
    }

    /** What the network looked at, as a square picture. */
    fun cut(b: Bitmap, w: Window, most: Int): Bitmap {
        val n = minOf(most, w.side)
        val out = Bitmap.createBitmap(n, n, Bitmap.Config.ARGB_8888)
        val k = n / w.side.toFloat()
        android.graphics.Canvas(out).apply {
            drawColor(0xFF808080.toInt())
            drawBitmap(b, Matrix().apply { postTranslate(-w.x.toFloat(), -w.y.toFloat()); postScale(k, k) }, android.graphics.Paint(android.graphics.Paint.FILTER_BITMAP_FLAG))
        }
        return out
    }
}

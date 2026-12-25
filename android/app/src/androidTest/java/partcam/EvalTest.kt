package partcam

import android.os.Build
import android.os.SystemClock
import androidx.test.platform.app.InstrumentationRegistry
import org.json.JSONArray
import org.junit.Assume.assumeTrue
import org.junit.Test
import java.io.File

/**
 * Runs photos through the app's own code and writes the network outputs of every photo, for scripts/eval_app.py.
 * am instrument -e list <list.json: [[path, truth]]> -e photos <folder> -e out <name>
 */
class EvalTest {
    @Test
    fun photos() {
        val args = InstrumentationRegistry.getArguments()
        val list = args.getString("list")
        assumeTrue(list != null)
        val app = InstrumentationRegistry.getInstrumentation().targetContext
        val pack = app.assets.open(Store.SAMPLE).use { Pack.open(it) }
        val l = JSONArray(File(list!!).readText())
        val from = args.getString("from", "0").toInt()
        val to = minOf(l.length(), args.getString("to", "100000").toInt())
        fun json(a: FloatArray) = a.joinToString(",", "[", "]")
        File(app.getExternalFilesDir(null), args.getString("out", "out.json")).bufferedWriter().use { w ->
            Net(pack).use { net ->
                w.write("[")
                for (i in from until to) {
                    val f = File(args.getString("photos"), l.getJSONArray(i).getString(0))
                    val t = SystemClock.elapsedRealtimeNanos()
                    val r = net.analyse(Photo.pixels(Photo.open({ f.inputStream() })!!))
                    val ms = (SystemClock.elapsedRealtimeNanos() - t) / 1e6
                    if (i > from) w.write(",\n")
                    w.write("""{"ms":$ms,"windows":[${r.windows.joinToString(",") { "[${it.x},${it.y},${it.side}]" }}],"z":[${r.looks.joinToString(",") { json(it.z) }}],"e":[${r.looks.joinToString(",") { json(it.e) }}]}""")
                }
                w.write("]")
            }
        }
        println("${Build.MODEL} Android ${Build.VERSION.RELEASE}, ${Runtime.getRuntime().availableProcessors()} cores")
    }
}

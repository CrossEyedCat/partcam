package partcam

import android.content.Intent
import android.content.pm.PackageManager
import androidx.test.platform.app.InstrumentationRegistry
import androidx.test.uiautomator.By
import androidx.test.uiautomator.StaleObjectException
import androidx.test.uiautomator.UiDevice
import androidx.test.uiautomator.UiObject2
import androidx.test.uiautomator.Until
import org.junit.Assert.assertEquals
import org.junit.Assert.assertNotNull
import org.junit.Assert.assertTrue
import org.junit.Assume.assumeTrue
import org.junit.Before
import org.junit.Test
import java.io.File

/** The app as a person uses it, on the sample set. Screenshots go to the app's external files folder. */
class FlowTest {
    private val app = InstrumentationRegistry.getInstrumentation().targetContext
    private val d = UiDevice.getInstance(InstrumentationRegistry.getInstrumentation())

    private fun text(t: String, wait: Long = 8000): UiObject2 = d.wait(Until.findObject(By.text(t)), wait).also { if (it == null) shot("failed"); assertNotNull("no text: $t", it) }
    private fun button(t: String): UiObject2 = d.wait(Until.findObject(By.desc(t)), 8000).also { if (it == null) shot("failed"); assertNotNull("no button: $t", it) }
    /** The screen may be redrawn between finding and tapping. */
    private fun tap(find: () -> UiObject2) { for (i in 0..4) try { return find().click() } catch (e: StaleObjectException) { Thread.sleep(300) } }
    private fun shot(n: String) { Thread.sleep(700); d.takeScreenshot(File(app.getExternalFilesDir(null), "$n.png")) }

    @Before
    fun start() {
        d.wakeUp()
        app.startActivity(app.packageManager.getLaunchIntentForPackage(app.packageName)!!.addFlags(Intent.FLAG_ACTIVITY_CLEAR_TASK or Intent.FLAG_ACTIVITY_NEW_TASK))
        if (!d.wait(Until.hasObject(By.desc("Try part 1")), 8000)) { // another set is left over from a stopped run
            tap { text("Sets") }
            tap { button("Remove Two sizes") }
            tap { text("Remove") }
            tap { text("Scan") }
            button("Try part 1")
        }
    }

    @Test
    fun staysOffline() {
        val asked = app.packageManager.getPackageInfo(app.packageName, PackageManager.GET_PERMISSIONS).requestedPermissions!!.toList()
        assertTrue("$asked", asked.none { it.endsWith(".INTERNET") || it.endsWith(".ACCESS_NETWORK_STATE") })
        val info = app.packageManager.getPackageInfo(app.packageName, PackageManager.GET_PROVIDERS)
        assertTrue(info.providers.orEmpty().none { "elemetry" in it.name })
    }

    @Test
    fun photosConfirmUndo() {
        shot("app-start")
        tap { button("Try part 4") }
        text("Sure", 30000)
        text("37304")
        shot("app-sure")
        tap { text("This is it") }
        text("Confirmed")
        text("1 of 80")
        shot("app-confirmed")
        tap { text("Undo") }
        text("Sure")
        tap { text("Not this") }
        assertTrue(d.wait(Until.gone(By.text("Sure")), 8000))
        tap { text("Start over") }
        button("Try part 1")
    }

    @Test
    fun likelyAndChoice() {
        tap { button("Try part 3") }
        text("Mirrored twin", 30000)
        text("Likely")
        shot("app-likely")
        d.findObjects(By.text("37969")).first().click()
        text("Your choice")
    }

    @Test
    fun setAndSearch() {
        tap { text("Sets") }
        text("80 parts, ready offline")
        shot("app-set")
        button("Find a part").text = "squirrel"
        text("1 of 80 parts")
        text("37384")
        d.pressBack()
    }

    /** Needs a .partcam file with a broken model.onnx in the Download folder of the device. */
    @Test
    fun brokenFile() {
        val file = InstrumentationRegistry.getArguments().getString("broken")
        assumeTrue(file != null)
        tap { text("Sets") }
        tap { button("Open another .partcam file") }
        tap { button("Show roots") }
        tap { text("Downloads") }
        tap { text(file!!, 15000) }
        text("The file is damaged", 20000)
        assertTrue(!d.hasObject(By.desc("Remove Two sizes")))
        tap { text("Scan") }
        tap { button("Try part 1") }
        text("This is it", 20000)
    }

    /** Needs a .partcam file in the Download folder of the device. */
    @Test
    fun openFile() {
        assumeTrue(InstrumentationRegistry.getArguments().getString("file") != null)
        val file = InstrumentationRegistry.getArguments().getString("file")!!
        tap { text("Sets") }
        tap { button("Open another .partcam file") }
        tap { button("Show roots") }
        tap { text("Downloads") }
        tap { text(file, 15000) }
        text("Two sizes is open", 20000)
        shot("app-two-sets")
        tap { text("Scan") }
        text("Use a photo")
        if (InstrumentationRegistry.getArguments().getString("photo") == "37966") length()
        tap { text("Sets") }
        tap { button("Remove Two sizes") }
        tap { text("Remove") }
        text("80 parts, ready offline")
        assertTrue(d.wait(Until.gone(By.desc("Remove Two sizes")), 8000))
    }

    private fun gallery() {
        tap { text("Use a photo") }
        d.wait(Until.findObject(By.descStartsWith("Photo taken")), 15000).click()
        d.wait(Until.findObject(By.textStartsWith("Add (")), 8000).click()
    }

    /** In the test set 37966 and 37969 count as one shape in two sizes, 40.4 and 55 mm. */
    private fun length() {
        gallery()
        tap { text("Measure it", 30000) }
        text("How long is it?")
        shot("app-length")
        tap { d.wait(Until.findObject(By.clazz("android.widget.EditText")), 5000) }
        Thread.sleep(1500)
        d.executeShellCommand("input text 54.6")
        shot("app-length-typed")
        tap { text("It is 37969") }
        text("Confirmed")
    }

    /** Needs a picture in the gallery of the device. */
    @Test
    fun galleryPhoto() {
        assumeTrue(InstrumentationRegistry.getArguments().getString("photo") != null)
        gallery()
        text(InstrumentationRegistry.getArguments().getString("photo")!!, 30000)
        button("Show photo 1")
        // the person points at the part
        d.wait(Until.findObject(By.descStartsWith("Photo 1.")), 8000).click()
        Thread.sleep(2500)
        button("Show photo 1")
        shot("app-gallery-photo")
    }

    @Test
    fun camera() {
        tap { text("Start the camera") }
        d.wait(Until.findObject(By.res("com.android.permissioncontroller:id/permission_allow_foreground_only_button")), 4000)?.click()
        button("Close the picture")
        // the emulator shows a room without parts: the app has to say so and keep running
        assertTrue(d.wait(Until.hasObject(By.desc("Camera")), 8000))
        Thread.sleep(4000)
        shot("app-camera")
        assertEquals(app.packageName, d.currentPackageName)
        tap { button("Close the picture") }
        button("Try part 1")
    }
}

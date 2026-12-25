package partcam

import android.content.Intent
import android.content.pm.PackageManager
import androidx.test.platform.app.InstrumentationRegistry
import androidx.test.uiautomator.By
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

    private fun text(t: String, wait: Long = 8000): UiObject2 = d.wait(Until.findObject(By.text(t)), wait).also { assertNotNull("no text: $t", it) }
    private fun button(t: String): UiObject2 = d.wait(Until.findObject(By.desc(t)), 8000).also { assertNotNull("no button: $t", it) }
    private fun shot(n: String) { Thread.sleep(700); d.takeScreenshot(File(app.getExternalFilesDir(null), "$n.png")) }

    @Before
    fun start() {
        d.wakeUp()
        app.startActivity(app.packageManager.getLaunchIntentForPackage(app.packageName)!!.addFlags(Intent.FLAG_ACTIVITY_CLEAR_TASK or Intent.FLAG_ACTIVITY_NEW_TASK))
        button("Try part 1")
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
        button("Try part 4").click()
        text("Sure", 30000)
        text("37304")
        shot("app-sure")
        text("This is it").click()
        text("Confirmed")
        text("1 of 80")
        shot("app-confirmed")
        text("Undo").click()
        text("Sure")
        text("Not this").click()
        assertTrue(d.wait(Until.gone(By.text("Sure")), 8000))
        text("Start over").click()
        button("Try part 1")
    }

    @Test
    fun likelyAndChoice() {
        button("Try part 3").click()
        text("Mirrored twin", 30000)
        text("Likely")
        shot("app-likely")
        d.findObjects(By.text("37969")).first().click()
        text("Your choice")
    }

    @Test
    fun setAndSearch() {
        text("Sets").click()
        text("80 parts, ready offline")
        shot("app-set")
        button("Find a part").text = "squirrel"
        text("1 of 80 parts")
        text("37384")
        d.pressBack()
    }

    /** Needs a .partcam file in the Download folder of the device. */
    @Test
    fun openFile() {
        assumeTrue(InstrumentationRegistry.getArguments().getString("file") != null)
        val file = InstrumentationRegistry.getArguments().getString("file")!!
        text("Sets").click()
        button("Open another .partcam file").click()
        text(file, 15000).click()
        text("Two sizes is open", 20000)
        shot("app-two-sets")
        text("Scan").click()
        text("Use a photo")
        d.findObject(By.text("Sets")).click()
        button("Remove Two sizes").click()
        text("Remove").click()
        text("80 parts, ready offline")
        assertTrue(d.wait(Until.gone(By.desc("Remove Two sizes")), 8000))
    }

    @Test
    fun camera() {
        text("Start the camera").click()
        d.wait(Until.findObject(By.res("com.android.permissioncontroller:id/permission_allow_foreground_only_button")), 4000)?.click()
        button("Close the picture")
        // the emulator shows a room without parts: the app has to say so and keep running
        assertTrue(d.wait(Until.hasObject(By.desc("Camera")), 8000))
        Thread.sleep(4000)
        shot("app-camera")
        assertEquals(app.packageName, d.currentPackageName)
        button("Close the picture").click()
        button("Try part 1")
    }
}

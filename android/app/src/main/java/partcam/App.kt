package partcam

import androidx.activity.compose.BackHandler
import androidx.activity.compose.rememberLauncherForActivityResult
import androidx.activity.result.PickVisualMediaRequest
import androidx.activity.result.contract.ActivityResultContracts
import androidx.compose.foundation.background
import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material3.Icon
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.vector.ImageVector
import androidx.compose.ui.semantics.LiveRegionMode
import androidx.compose.ui.semantics.Role
import androidx.compose.ui.semantics.liveRegion
import androidx.compose.ui.semantics.semantics
import androidx.compose.ui.unit.dp
import kotlinx.coroutines.delay

@OptIn(ExperimentalLayoutApi::class)
@Composable
fun App(m: Model) {
    val photos = rememberLauncherForActivityResult(ActivityResultContracts.PickMultipleVisualMedia(Model.MOST_PHOTOS)) { m.photos(it) }
    val file = rememberLauncherForActivityResult(ActivityResultContracts.OpenDocument()) { it?.let(m::open) }
    val pickPhotos = { photos.launch(PickVisualMediaRequest(ActivityResultContracts.PickVisualMedia.ImageOnly)) }
    BackHandler(m.onSets) { m.onSets = false }
    BackHandler(!m.onSets && m.mode != Mode.IDLE) { if (m.asking != null) m.back() else m.close() }
    Box(Modifier.fillMaxSize().background(Color.White)) {
        Column(Modifier.fillMaxSize().imePadding()) {
            Box(Modifier.weight(1f).fillMaxWidth()) {
                if (m.onSets) SetsPage(m) { file.launch(arrayOf("*/*")) } else ScanPage(m, pickPhotos)
            }
            if (!WindowInsets.isImeVisible) {
                Box(Modifier.fillMaxWidth().height(1.dp).background(Line))
                Row(Modifier.fillMaxWidth().background(Color.White).navigationBarsPadding().padding(horizontal = 48.dp, vertical = 8.dp), Arrangement.spacedBy(8.dp)) {
                    Tab("Scan", Icons.scan, !m.onSets, Modifier.weight(1f)) { m.onSets = false }
                    Tab("Sets", Icons.box, m.onSets, Modifier.weight(1f)) { if (m.mode == Mode.CAMERA) m.close(); m.onSets = true }
                }
            }
        }
        m.message?.let { t ->
            LaunchedEffect(t) { delay(5000); m.message = null }
            Text(t, Modifier.align(Alignment.BottomCenter).navigationBarsPadding().padding(start = 16.dp, end = 16.dp, bottom = 92.dp).clip(RoundedCornerShape(26.dp)).background(Ink).semantics { liveRegion = LiveRegionMode.Polite }.padding(22.dp, 14.dp), Color.White, style = type(16, 500))
        }
    }
}

@Composable
private fun Tab(name: String, icon: ImageVector, on: Boolean, modifier: Modifier, go: () -> Unit) =
    Column(modifier.clip(RoundedCornerShape(16.dp)).clickable(role = Role.Tab, onClick = go).semantics(mergeDescendants = true) { }, Arrangement.spacedBy(4.dp), Alignment.CenterHorizontally) {
        Box(Modifier.size(60.dp, 32.dp).clip(RoundedCornerShape(16.dp)).background(if (on) Lime else Color.Transparent), Alignment.Center) { Icon(icon, null, Modifier.size(22.dp), if (on) Ink else Grey) }
        Text(name, color = if (on) Ink else Grey, style = type(13, if (on) 700 else 500))
    }

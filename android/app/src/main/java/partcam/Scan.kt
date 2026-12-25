package partcam

import android.Manifest
import android.content.pm.PackageManager
import android.graphics.Bitmap
import android.graphics.Matrix
import androidx.activity.compose.rememberLauncherForActivityResult
import androidx.activity.result.contract.ActivityResultContracts
import androidx.camera.core.AspectRatio
import androidx.camera.core.Camera
import androidx.camera.core.CameraSelector
import androidx.camera.core.ImageAnalysis
import androidx.camera.core.ImageProxy
import androidx.camera.core.Preview
import androidx.camera.core.resolutionselector.AspectRatioStrategy
import androidx.camera.core.resolutionselector.ResolutionSelector
import androidx.camera.core.resolutionselector.ResolutionStrategy
import androidx.camera.lifecycle.ProcessCameraProvider
import androidx.camera.lifecycle.awaitInstance
import androidx.camera.view.PreviewView
import androidx.compose.foundation.Canvas
import androidx.compose.foundation.Image
import androidx.compose.foundation.background
import androidx.compose.foundation.border
import androidx.compose.foundation.clickable
import androidx.compose.foundation.gestures.detectTapGestures
import androidx.compose.foundation.horizontalScroll
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.foundation.text.KeyboardOptions
import androidx.compose.foundation.verticalScroll
import androidx.compose.material3.OutlinedTextField
import androidx.compose.material3.Text
import androidx.compose.runtime.*
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.draw.clipToBounds
import androidx.compose.ui.draw.drawBehind
import androidx.compose.ui.geometry.CornerRadius
import androidx.compose.ui.geometry.Offset
import androidx.compose.ui.geometry.Size
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.PathEffect
import androidx.compose.ui.graphics.asImageBitmap
import androidx.compose.ui.graphics.drawscope.Stroke
import androidx.compose.ui.input.pointer.pointerInput
import androidx.compose.ui.layout.ContentScale
import androidx.compose.ui.layout.onSizeChanged
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.platform.LocalUriHandler
import androidx.compose.ui.semantics.*
import androidx.compose.ui.text.input.ImeAction
import androidx.compose.ui.text.input.KeyboardType
import androidx.compose.ui.text.style.TextAlign
import androidx.compose.ui.text.style.TextDecoration
import androidx.compose.ui.text.style.TextOverflow
import androidx.compose.ui.unit.Dp
import androidx.compose.ui.unit.IntSize
import androidx.compose.ui.unit.dp
import androidx.compose.ui.viewinterop.AndroidView
import androidx.core.content.ContextCompat
import androidx.lifecycle.compose.LocalLifecycleOwner
import java.util.concurrent.Executor
import kotlin.math.max
import kotlin.math.min

private const val SLOTS = 3
private val WORDS = listOf("No", "One", "Two", "Three", "Four", "Five", "Six", "Seven", "Eight", "Nine", "Ten")
private fun word(n: Int) = WORDS.getOrNull(n) ?: n.toString()
fun mm(v: Double) = Math.round(v * 10).let { if (it % 10 == 0L) "${it / 10}" else "${it / 10}.${it % 10}" }
fun size(p: Part) = p.size.joinToString(" × ") { if (it < 9.95) mm(it) else Math.round(it).toString() }

@OptIn(ExperimentalLayoutApi::class)
@Composable
fun ScanPage(m: Model, pickPhotos: () -> Unit) = BoxWithConstraints(Modifier.fillMaxSize()) {
    if (m.mode == Mode.IDLE) return@BoxWithConstraints Start(m, pickPhotos)
    if (maxWidth > maxHeight) Row(Modifier.fillMaxSize()) {
        Stage(m, pickPhotos, Modifier.weight(1.2f).fillMaxHeight(), 16.dp)
        Column(Modifier.weight(1f).fillMaxHeight().background(Color.White).statusBarsPadding().verticalScroll(rememberScrollState()).padding(20.dp, 18.dp)) { Answer(m) }
    } else {
        val h = (maxHeight - 372.dp).coerceIn(maxHeight * (if (WindowInsets.isImeVisible) .25f else .42f), maxHeight * .62f) // the answer with its buttons fits below
        Stage(m, pickPhotos, Modifier.fillMaxWidth().height(h), 42.dp)
        Column(Modifier.fillMaxWidth().padding(top = h - 28.dp).fillMaxHeight().clip(RoundedCornerShape(28.dp, 28.dp)).background(Color.White).verticalScroll(rememberScrollState()).padding(20.dp, 18.dp)) { Answer(m) }
    }
}

/* ---------- start ---------- */
@Composable
private fun Start(m: Model, pickPhotos: () -> Unit) {
    val context = LocalContext.current
    val links = LocalUriHandler.current
    var note by remember { mutableStateOf<String?>(null) }
    val ask = rememberLauncherForActivityResult(ActivityResultContracts.RequestPermission()) { if (it) m.camera() else note = "The camera is blocked. Allow it in the app settings, or use a photo." }
    Column(Modifier.fillMaxSize().mat().statusBarsPadding().padding(top = 16.dp)) {
        SetChip(m, Modifier.padding(horizontal = 16.dp))
        BoxWithConstraints(Modifier.fillMaxSize()) {
            Column(Modifier.verticalScroll(rememberScrollState()).heightIn(min = maxHeight).fillMaxWidth().padding(16.dp, 20.dp), Arrangement.spacedBy(14.dp, Alignment.CenterVertically), Alignment.CenterHorizontally) {
                Text("Which part is it?", color = Color.White, style = type(34, 700, 1.1), textAlign = TextAlign.Center, modifier = Modifier.semantics { heading() })
                Text(note ?: "Point the camera at one part, or use a photo of it. Everything stays on your phone.", Modifier.widthIn(max = 360.dp), Color.White, style = type(16), textAlign = TextAlign.Center)
                Spacer(Modifier.height(4.dp))
                Pill("Start the camera", {
                    when {
                        !context.packageManager.hasSystemFeature(PackageManager.FEATURE_CAMERA_ANY) -> note = "There is no camera here. Use a photo instead."
                        ContextCompat.checkSelfPermission(context, Manifest.permission.CAMERA) == PackageManager.PERMISSION_GRANTED -> m.camera()
                        else -> ask.launch(Manifest.permission.CAMERA)
                    }
                }, back = Lime, front = Ink, icon = Icons.scan, height = 56.dp)
                Pill("Use a photo", pickPhotos, back = Color.White, front = Ink, icon = Icons.photo)
                if (m.isSample && m.tries.isNotEmpty()) {
                    Spacer(Modifier.height(6.dp))
                    Text("No part at hand? Try photos of a real one:", color = Color.White, style = type(15), textAlign = TextAlign.Center)
                    Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                        m.tries.forEachIndexed { i, t ->
                            t.picture?.let { Image(it.asImageBitmap(), "Try part ${i + 1}", Modifier.weight(1f, fill = false).widthIn(max = 60.dp).aspectRatio(1f).clip(RoundedCornerShape(14.dp)).background(Color.White).border(2.dp, Color.White, RoundedCornerShape(14.dp)).clickable(role = Role.Button) { m.tryOut(t) }) }
                        }
                    }
                    Text("Photos: ThingiPrint, Mathioulakis et al., CC BY 4.0", Modifier.clickable { links.openUri("https://huggingface.co/datasets/fanismathioulakis/thingiprint") }.padding(4.dp), Color.White, style = type(13), textDecoration = TextDecoration.Underline, textAlign = TextAlign.Center)
                }
                if (m.found.isNotEmpty()) Column(Modifier.widthIn(max = 480.dp).clip(RoundedCornerShape(20.dp)).background(Color.White).padding(16.dp)) { FoundList(m) }
            }
        }
    }
}

@Composable
private fun SetChip(m: Model, modifier: Modifier = Modifier) = Row(
    modifier.height(48.dp).clip(RoundedCornerShape(30.dp)).background(Dark).clickable(role = Role.Button, onClickLabel = "Change the set") { if (m.mode == Mode.CAMERA) m.close(); m.onSets = true }.padding(horizontal = 18.dp),
    Arrangement.spacedBy(8.dp), Alignment.CenterVertically
) {
    Text(m.pack?.name ?: "Opening", Modifier.weight(1f, fill = false), Color.White, style = type(16, 600), maxLines = 1, overflow = TextOverflow.Ellipsis)
    androidx.compose.material3.Icon(Icons.down, null, Modifier.size(20.dp), Color.White)
}

/* ---------- picture ---------- */
@Composable
private fun Stage(m: Model, pickPhotos: () -> Unit, modifier: Modifier, bottom: Dp) {
    var camera by remember { mutableStateOf<Camera?>(null) }
    var lit by remember { mutableStateOf(false) }
    var room by remember { mutableStateOf(IntSize.Zero) }
    var ratio by remember { mutableFloatStateOf(4f / 3) } // of the upright camera picture, height by width
    val shot = m.shots.getOrNull(m.index)
    Box(modifier.mat().clipToBounds().onSizeChanged { room = it }) {
        var place: Triple<Offset, Float, Boolean>? = null // corner and side of the box on the stage
        if (m.mode == Mode.CAMERA) {
            CameraView(m, { camera = it }, { ratio = it })
            m.now.box?.let { (x, y, s) ->
                val w = max(room.width.toFloat(), room.height / ratio)
                val h = w * ratio
                val q = min(w, h)
                place = Triple(Offset((room.width - q) / 2 + x * q, (room.height - q) / 2 + y * q), s * q, true)
            }
        } else if (shot != null) {
            val k = min(room.width / shot.bitmap.width.toFloat(), room.height / shot.bitmap.height.toFloat())
            val x0 = (room.width - shot.bitmap.width * k) / 2
            val y0 = (room.height - shot.bitmap.height * k) / 2
            Image(shot.bitmap.asImageBitmap(), "Photo ${m.index + 1}. Tap the part if the frame is in the wrong place", Modifier.fillMaxSize().pointerInput(shot, room) {
                detectTapGestures { p ->
                    val x = (p.x - x0) / k
                    val y = (p.y - y0) / k
                    if (x >= 0 && y >= 0 && x < shot.bitmap.width && y < shot.bitmap.height) m.point(x, y)
                }
            }, contentScale = ContentScale.Fit)
            m.now.box?.let { (x, y, s) -> place = Triple(Offset(x0 + x * k, y0 + y * k), s * k, false) }
        }
        val state = if (m.confirmed != null) State.SURE else m.now.answer?.state
        place?.let { (at, side) ->
            Canvas(Modifier.fillMaxSize()) {
                val width = (if (state == State.SURE) 7.dp else 4.dp).toPx()
                val i = 5.dp.toPx() + width / 2
                val a = Offset(max(i, at.x), max(i, at.y))
                val b = Offset(min(size.width - i, at.x + side), min(size.height - i, at.y + side))
                val r = CornerRadius(26.dp.toPx())
                val box = Size(b.x - a.x, b.y - a.y)
                if (state == State.SURE) drawRoundRect(Lime.copy(alpha = .16f), a, box, r)
                drawRoundRect(Lime, a, box, r, Stroke(width, pathEffect = if (state == State.SURE || state == State.LIKELY) null else PathEffect.dashPathEffect(floatArrayOf(14.dp.toPx(), 9.dp.toPx()))))
            }
        }
        Row(Modifier.fillMaxWidth().statusBarsPadding().padding(16.dp), Arrangement.spacedBy(8.dp)) {
            Box(Modifier.weight(1f)) { SetChip(m) }
            if (camera?.cameraInfo?.hasFlashUnit() == true) RoundButton(Icons.light, if (lit) "Turn the light off" else "Turn the light on", { lit = !lit; camera?.cameraControl?.enableTorch(lit) }, back = if (lit) Lime else Dark, front = if (lit) Ink else Color.White)
            RoundButton(Icons.close, "Close the picture", { m.close() })
        }
        Row(Modifier.align(Alignment.BottomStart).fillMaxWidth().padding(16.dp, 0.dp, 16.dp, bottom), Arrangement.spacedBy(12.dp), Alignment.Bottom) {
            Row(Modifier.weight(1f).horizontalScroll(rememberScrollState()), Arrangement.spacedBy(8.dp)) {
                val shape = RoundedCornerShape(14.dp)
                val small = if (m.mode == Mode.PHOTO) m.shots.map { it.small } else m.now.views
                small.forEachIndexed { i, b ->
                    val on = m.mode == Mode.PHOTO && i == m.index
                    Image(b.asImageBitmap(), if (m.mode == Mode.PHOTO) "Show photo ${i + 1}" else "View ${i + 1}", Modifier.size(58.dp).clip(shape).background(Color.White).border(2.dp, if (on) Lime else Color.White, shape).then(if (m.mode == Mode.PHOTO) Modifier.clickable(role = Role.Button) { m.pick(i) } else Modifier))
                }
                if (m.confirmed == null && state != State.SURE) for (i in small.size until SLOTS) Box(Modifier.size(58.dp).clip(shape).background(Color(0x5910131A)).drawBehind {
                    drawRoundRect(Color.White, Offset(1.dp.toPx(), 1.dp.toPx()), Size(size.width - 2.dp.toPx(), size.height - 2.dp.toPx()), CornerRadius(13.dp.toPx()), Stroke(2.dp.toPx(), pathEffect = PathEffect.dashPathEffect(floatArrayOf(6.dp.toPx(), 5.dp.toPx()))))
                }.clearAndSetSemantics { }, Alignment.Center) { Text("${i + 1}", color = Color.White, style = type(18, 600)) }
            }
            RoundButton(Icons.photo, if (m.mode == Mode.PHOTO) "Add a photo" else "Use a photo", pickPhotos)
        }
    }
}

@Composable
private fun CameraView(m: Model, ready: (Camera?) -> Unit, shape: (Float) -> Unit) {
    val context = LocalContext.current
    val owner = LocalLifecycleOwner.current
    val view = remember { PreviewView(context).apply { scaleType = PreviewView.ScaleType.FILL_CENTER; implementationMode = PreviewView.ImplementationMode.COMPATIBLE; contentDescription = "Camera" } }
    LaunchedEffect(owner) {
        var provider: ProcessCameraProvider? = null
        try {
            provider = ProcessCameraProvider.awaitInstance(context)
            val wide = AspectRatioStrategy(AspectRatio.RATIO_4_3, AspectRatioStrategy.FALLBACK_RULE_AUTO)
            val preview = Preview.Builder().setResolutionSelector(ResolutionSelector.Builder().setAspectRatioStrategy(wide).build()).build().apply { surfaceProvider = view.surfaceProvider }
            val look = ImageAnalysis.Builder().setBackpressureStrategy(ImageAnalysis.STRATEGY_KEEP_ONLY_LATEST).setOutputImageFormat(ImageAnalysis.OUTPUT_IMAGE_FORMAT_RGBA_8888)
                .setResolutionSelector(ResolutionSelector.Builder().setAspectRatioStrategy(wide).setResolutionStrategy(ResolutionStrategy(android.util.Size(1280, 960), ResolutionStrategy.FALLBACK_RULE_CLOSEST_HIGHER_THEN_LOWER)).build()).build()
            look.setAnalyzer(Executor { runCatching { m.worker.execute(it) } }) { p -> p.use { q -> square(q).let { (b, r) -> view.post { shape(r) }; m.frame(b) } } }
            provider.unbindAll()
            val back = if (provider.hasCamera(CameraSelector.DEFAULT_BACK_CAMERA)) CameraSelector.DEFAULT_BACK_CAMERA else CameraSelector.DEFAULT_FRONT_CAMERA
            ready(provider.bindToLifecycle(owner, back, preview, look))
            kotlinx.coroutines.awaitCancellation()
        } catch (e: kotlinx.coroutines.CancellationException) {
            throw e
        } catch (e: Exception) {
            m.message = "The camera did not start. Use a photo instead."
            m.close()
        } finally {
            provider?.unbindAll()
            ready(null)
        }
    }
    AndroidView({ view }, Modifier.fillMaxSize().background(Color.Black))
}

/** The upright middle square of a camera picture, and height by width of the whole. */
private fun square(p: ImageProxy): Pair<Bitmap, Float> {
    val b = p.toBitmap()
    val s = min(b.width, b.height)
    val turn = p.imageInfo.rotationDegrees
    val r = if (turn % 180 == 0) b.height / b.width.toFloat() else b.width / b.height.toFloat()
    return Bitmap.createBitmap(b, (b.width - s) / 2, (b.height - s) / 2, s, s, Matrix().apply { postRotate(turn.toFloat()) }, false) to r
}

/* ---------- answer ---------- */
@Composable
private fun Head(state: State?, chip: String, title: String, why: String, about: String? = null) {
    Chip(chip, state)
    Spacer(Modifier.height(12.dp))
    Column(Modifier.semantics(mergeDescendants = true) { liveRegion = LiveRegionMode.Polite }) {
        Text(title, style = type(27, 700, 1.15))
        if (!about.isNullOrEmpty()) Text(about, Modifier.padding(top = 3.dp), style = type(15, 500))
        Text(why, Modifier.padding(top = 3.dp), Grey, style = type(15))
    }
}

@Composable
private fun Link(text: String, go: () -> Unit) = Text(text, Modifier.clickable(role = Role.Button, onClick = go).heightIn(min = 44.dp).wrapContentHeight(), style = type(16, 600), textDecoration = TextDecoration.Underline)

@Composable
private fun Answer(m: Model) {
    val pack = m.pack ?: return
    val parts = pack.parts
    val now = m.now
    val a = now.answer
    val photo = m.mode == Mode.PHOTO
    m.confirmed?.let { c ->
        Head(State.SURE, "Confirmed", c.name, "Saved on this phone. ${if (c.views.size == 1) "This view" else "These views"} will help next time.", parts[c.part].about?.title)
        Row(Modifier.padding(top = 14.dp), Arrangement.spacedBy(10.dp)) {
            Pill(if (photo) "Another part" else "Next part", { m.next() }, Modifier.weight(2f))
            Pill("Undo", { m.undo() }, Modifier.weight(1f), Color.White, Ink, true)
        }
        Spacer(Modifier.height(18.dp))
        return FoundList(m)
    }
    if (a == null) {
        when {
            now.rejected.isNotEmpty() -> { Head(null, "Not sure yet", "No part left", "You ruled out every part of this set."); Link("Start over") { m.again() } }
            now.skip && !photo -> Head(null, "Ready", "Next part", "Put another part in front of the camera.")
            now.none -> Head(null, "No part seen", if (photo) "Tap the part" else "Move closer", if (photo) "Tap the place in the photo where the part is." else "One part should fill about half of the picture.")
            else -> Head(null, "Looking", if (photo) "One moment" else "Hold it in the middle", "Everything runs on this phone.")
        }
        return
    }
    m.asking?.let { return Length(m, parts, it) }
    val pick = m.chosen ?: a.top
    val same = setOf(a.top) + parts[a.top].same
    val own = m.chosen != null && pick !in same
    val unsure = a.state == State.UNSURE && !own
    val many = a.post.indices.count { a.post[it] > .1 && it !in now.rejected }
    val fits = if (many > 1) "${word(many)} parts still fit" else "No part fits well"
    val sides = if (a.views > 1) "${word(a.views)} views agree" else if (photo && now.counted > 1) "${word(now.counted)} photos of one side agree" else "One clear view"
    val p = parts[pick]
    Head(
        if (own || unsure) null else a.state,
        if (own) "Your choice" else when (a.state) { State.SURE -> "Sure"; State.LIKELY -> "Likely"; State.UNSURE -> "Not sure yet" },
        if (!unsure) p.name else if (!a.seen) "Show it closer" else if (photo) "Show another side" else "Turn it a little",
        when {
            own -> "${size(p)} mm"
            a.state == State.SURE -> "${size(p)} mm. $sides"
            a.state == State.LIKELY -> "${size(p)} mm. ${if (now.rejected.isNotEmpty()) "Check the picture" else "One more side will settle it"}"
            !a.seen -> "It may not be a part of this set"
            photo -> "$fits. Add a photo from another side"
            else -> "$fits this view"
        }, if (unsure) null else p.about?.title)
    Spacer(Modifier.height(10.dp))
    for (i in listOfNotNull(a.top, a.second)) {
        val alike = same - i
        val tag = if (i == a.top) (if (alike.isNotEmpty()) "Same as " + alike.joinToString { parts[it].name } else "") else if (i in parts[a.top].mirror) "Mirrored twin" else if (i in parts[a.top].shape) "Other size" else ""
        Candidate(parts[i], tag, (if (i == a.top) a.p else a.post[i]).toFloat(), i == a.top, i == pick) { m.choose(i) }
    }
    Row(Modifier.padding(top = 12.dp), Arrangement.spacedBy(10.dp)) {
        Pill(if (unsure) "It is ${p.name}" else "This is it", { m.yes(m.chosen ?: a.top) }, Modifier.weight(2f))
        Pill("Not this", { m.reject() }, Modifier.weight(1f), Color.White, Ink, true)
    }
    Row(Modifier.padding(top = 4.dp), Arrangement.spacedBy(22.dp)) {
        if (a.ask.size > 1) Link("Measure it") { m.ask() }
        if (now.length > 0) Link("Forget ${mm(now.length)} mm") { m.forgetLength() }
        Link("Start over") { m.again() }
    }
}

@Composable
private fun Candidate(p: Part, tag: String, share: Float, first: Boolean, on: Boolean, go: () -> Unit) = Row(
    Modifier.fillMaxWidth().clip(RoundedCornerShape(16.dp)).background(if (on) Tile else Color.White).clickable(role = Role.RadioButton, onClick = go).semantics { selected = on }.padding(4.dp, 4.dp, 10.dp, 6.dp),
    Arrangement.spacedBy(12.dp), Alignment.CenterVertically
) {
    Picture(p, Modifier.size(40.dp))
    Column(Modifier.weight(1f)) {
        Row(Modifier.fillMaxWidth(), Arrangement.spacedBy(8.dp)) {
            Text(p.name, Modifier.weight(1f), style = type(14, 500))
            if (tag.isNotEmpty()) Text(tag, color = Grey, style = type(14))
        }
        if (!p.about?.title.isNullOrEmpty()) Text(p.about!!.title, color = Grey, style = type(13, 400, 1.25), maxLines = 1, overflow = TextOverflow.Ellipsis)
        Box(Modifier.padding(top = 5.dp).fillMaxWidth().height(6.dp).clip(RoundedCornerShape(3.dp)).background(Line)) { Box(Modifier.fillMaxWidth(share.coerceIn(0f, 1f)).fillMaxHeight().clip(RoundedCornerShape(3.dp)).background(if (first) Blue else Color(0xFF9AA0AB))) }
    }
}

@Composable
fun Picture(p: Part, modifier: Modifier) = Box(modifier) { p.image?.let { Image(it.asImageBitmap(), null, Modifier.fillMaxSize(), contentScale = ContentScale.Fit) } }

@Composable
private fun Length(m: Model, parts: List<Part>, two: List<Int>) {
    val alike = two[1] in parts[two[0]].shape
    Text("How long is it?", Modifier.semantics { heading() }, style = type(27, 700, 1.15))
    Text("${if (alike) "Two parts have the same shape." else "Two parts still fit."} Measure the longest side.", Modifier.padding(top = 3.dp), Grey, style = type(15))
    val span = two.maxOf { parts[it].pictureMm }
    Row(Modifier.padding(top = 12.dp), Arrangement.spacedBy(12.dp)) {
        for (i in two) {
            val p = parts[i]
            val on = m.chosen == i
            val shape = RoundedCornerShape(20.dp)
            Column(Modifier.weight(1f).clip(shape).background(Tile).then(if (on) Modifier.border(3.dp, Blue, shape) else Modifier).clickable(role = Role.RadioButton) { m.size(i) }.semantics { selected = on }.padding(10.dp, 10.dp), Arrangement.spacedBy(4.dp), Alignment.CenterHorizontally) {
                Box(Modifier.height(72.dp), Alignment.BottomCenter) { Picture(p, Modifier.size((72 * p.pictureMm / span).dp)) }
                Text("${mm(p.size[0])} mm", style = type(24, 700, 1.0))
                Text(p.name, color = Grey, style = type(14), textAlign = TextAlign.Center)
            }
        }
    }
    Row(Modifier.padding(vertical = 10.dp), Arrangement.spacedBy(12.dp), Alignment.CenterVertically) {
        Text("Or type what you measured", Modifier.weight(1f), style = type(15, 500))
        OutlinedTextField(m.typed, m::type, Modifier.width(112.dp).semantics { contentDescription = "Length in millimetres" }, textStyle = type(17), placeholder = { Text("mm", style = type(17)) }, singleLine = true, keyboardOptions = KeyboardOptions(keyboardType = KeyboardType.Decimal, imeAction = ImeAction.Done), shape = RoundedCornerShape(14.dp))
    }
    val c = m.chosen
    val v = m.measured
    Row(horizontalArrangement = Arrangement.spacedBy(10.dp)) {
        Pill(if (c != null) "It is ${parts[c].name}" else if (v != null) "Use ${mm(v)} mm" else "Pick a size", { m.answerLength() }, Modifier.weight(2f), enabled = c != null || v != null)
        Pill("Back", { m.back() }, Modifier.weight(1f), Color.White, Ink, true)
    }
}

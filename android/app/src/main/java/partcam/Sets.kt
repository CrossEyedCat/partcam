package partcam

import androidx.activity.compose.rememberLauncherForActivityResult
import androidx.activity.result.contract.ActivityResultContracts
import androidx.compose.foundation.background
import androidx.compose.foundation.border
import androidx.compose.foundation.clickable
import androidx.compose.foundation.horizontalScroll
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.lazy.grid.GridCells
import androidx.compose.foundation.lazy.grid.GridItemSpan
import androidx.compose.foundation.lazy.grid.LazyVerticalGrid
import androidx.compose.foundation.lazy.grid.items
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.foundation.text.BasicTextField
import androidx.compose.foundation.verticalScroll
import androidx.compose.material3.AlertDialog
import androidx.compose.material3.Icon
import androidx.compose.material3.Text
import androidx.compose.material3.TextButton
import androidx.compose.runtime.*
import androidx.compose.runtime.saveable.rememberSaveable
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.platform.LocalUriHandler
import androidx.compose.ui.semantics.*
import androidx.compose.ui.text.LinkAnnotation
import androidx.compose.ui.text.SpanStyle
import androidx.compose.ui.text.TextLinkStyles
import androidx.compose.ui.text.buildAnnotatedString
import androidx.compose.ui.text.style.TextDecoration
import androidx.compose.ui.text.style.TextOverflow
import androidx.compose.ui.text.withLink
import androidx.compose.ui.unit.dp

const val HOME = "https://github.com/CrossEyedCat/partcam"

@Composable
fun SetsPage(m: Model, openFile: () -> Unit) {
    val pack = m.pack ?: return Box(Modifier.fillMaxSize().mat())
    var q by rememberSaveable { mutableStateOf("") }
    var kill by remember { mutableStateOf<SetInfo?>(null) }
    val hits = remember(pack, q) { q.trim().let { t -> if (t.isEmpty()) pack.parts else pack.parts.filter { (it.name + " " + it.about?.title).contains(t, true) } } }
    Column(Modifier.fillMaxSize()) {
        Column(Modifier.fillMaxWidth().mat().statusBarsPadding().padding(20.dp, 20.dp, 20.dp, 18.dp)) {
            Row(verticalAlignment = Alignment.CenterVertically) {
                Column(Modifier.weight(1f)) {
                    Text(pack.name, Modifier.semantics { heading() }, Color.White, style = type(32, 700, 1.1), maxLines = 2, overflow = TextOverflow.Ellipsis)
                    Text(if (q.isBlank()) "${pack.parts.size} parts, ready offline" else "${hits.size} of ${pack.parts.size} parts", Modifier.padding(top = 4.dp), Color.White, style = type(15))
                }
                RoundButton(Icons.plus, "Open another .partcam file", openFile, back = Lime, front = Ink, size = 52.dp)
            }
            Row(Modifier.padding(top = 14.dp).fillMaxWidth().height(50.dp).clip(RoundedCornerShape(25.dp)).background(Color.White).padding(horizontal = 18.dp), Arrangement.spacedBy(10.dp), Alignment.CenterVertically) {
                Icon(Icons.find, null, Modifier.size(22.dp), Grey)
                Box(Modifier.weight(1f)) {
                    if (q.isEmpty()) Text("Find a part", Modifier.clearAndSetSemantics { }, Grey, style = type(16))
                    BasicTextField(q, { q = it }, Modifier.fillMaxWidth().semantics { contentDescription = "Find a part" }, textStyle = type(16).copy(color = Ink), singleLine = true)
                }
            }
            if (m.sets.isNotEmpty()) Row(Modifier.padding(top = 12.dp).horizontalScroll(rememberScrollState()), Arrangement.spacedBy(8.dp)) {
                for (s in m.sets + SetInfo("", "ThingiPrint 80", 80)) {
                    val on = if (s.id.isEmpty()) m.isSample else s.id == pack.id
                    val shape = RoundedCornerShape(22.dp)
                    Row(Modifier.height(44.dp).clip(shape).background(if (on) Lime else Color.White).clickable(role = Role.RadioButton) { if (!on) { q = ""; m.switchTo(s.id) } }.semantics { selected = on }.padding(start = 16.dp, end = if (s.id.isEmpty()) 16.dp else 0.dp), verticalAlignment = Alignment.CenterVertically) {
                        Text(s.name, style = type(15, 600), maxLines = 1)
                        if (s.id.isNotEmpty()) Box(Modifier.size(44.dp).clickable(role = Role.Button) { kill = s }, Alignment.Center) { Icon(Icons.close, "Remove ${s.name}", Modifier.size(16.dp), Ink) }
                    }
                }
            }
        }
        LazyVerticalGrid(GridCells.Adaptive(150.dp), Modifier.fillMaxSize(), contentPadding = PaddingValues(16.dp, 14.dp), horizontalArrangement = Arrangement.spacedBy(12.dp), verticalArrangement = Arrangement.spacedBy(12.dp)) {
            items(hits) { PartTile(pack, it) }
            item(span = { GridItemSpan(maxLineSpan) }) { About(pack) }
        }
    }
    kill?.let { s ->
        Ask("Remove ${s.name}?", "The set is removed from this app. The file itself is not touched.", "Remove", { kill = null }) { m.remove(s.id) }
    }
}

@Composable
private fun PartTile(pack: Pack, p: Part) = Column(Modifier.clip(RoundedCornerShape(20.dp)).background(Tile).padding(12.dp, 8.dp, 12.dp, 12.dp), Arrangement.spacedBy(2.dp)) {
    Picture(p, Modifier.fillMaxWidth().height(104.dp))
    Text(p.name, style = type(15, 600))
    p.about?.let { a ->
        val line = TextLinkStyles(SpanStyle(textDecoration = TextDecoration.Underline))
        Text(buildAnnotatedString {
            if (a.source.startsWith("http")) withLink(LinkAnnotation.Url(a.source, line)) { append(a.title) } else append(a.title)
            if (a.author.isNotEmpty()) append(" by ${a.author}")
            if (a.license.isNotEmpty()) { append(", "); if (a.licenseUrl.startsWith("http")) withLink(LinkAnnotation.Url(a.licenseUrl, line)) { append(a.short) } else append(a.short) }
        }, color = Grey, style = type(13, 400, 1.3))
    }
    Text(size(p) + if (p.copies > 1) ", ${p.copies} copies" else "", color = Grey, style = type(13))
    val note = when {
        p.mirror.isNotEmpty() -> "Has a mirrored twin"
        p.shape.isNotEmpty() -> "Same shape, other size"
        p.same.isNotEmpty() -> "Same as " + p.same.joinToString { pack.parts[it].name }
        else -> null
    }
    if (note != null) Text(note, color = Blue, style = type(13, 600))
}

@Composable
private fun About(pack: Pack) {
    val links = LocalUriHandler.current
    val context = LocalContext.current
    var text by remember { mutableStateOf<String?>(null) }
    Column(Modifier.padding(4.dp, 14.dp), Arrangement.spacedBy(6.dp)) {
        if (pack.note.isNotEmpty()) Text(pack.note, color = Grey, style = type(13))
        Text("Make a set of your own", Modifier.padding(top = 10.dp).semantics { heading() }, style = type(19, 700))
        Text("A computer with an NVIDIA card learns a folder of STL, OBJ or 3MF files and writes one .partcam file. Open it here with the plus button.", color = Grey, style = type(15))
        Text("How to do it", Modifier.clickable { links.openUri(HOME) }.padding(vertical = 10.dp), style = type(15, 600), textDecoration = TextDecoration.Underline)
        Text("The app has no access to the internet. Sets, photos and answers stay on this phone.", color = Grey, style = type(15))
        Text("Licences", Modifier.clickable { text = context.assets.open("licenses.txt").use { it.readBytes().decodeToString() } }.padding(vertical = 10.dp), style = type(15, 600), textDecoration = TextDecoration.Underline)
    }
    text?.let { t ->
        AlertDialog({ text = null }, { TextButton({ text = null }) { Text("Close", style = type(16, 600)) } }, title = { Text("Licences", style = type(24, 700)) }, text = {
            // long text: one block per paragraph, or the first drawing takes seconds
            val blocks = remember(t) { t.split(Regex("\n\\s*\n")) }
            androidx.compose.foundation.lazy.LazyColumn(verticalArrangement = Arrangement.spacedBy(8.dp)) { items(blocks.size) { Text(blocks[it], style = type(13)) } }
        }, containerColor = Color.White)
    }
}

@Composable
private fun Ask(title: String, why: String, yes: String, close: () -> Unit, go: () -> Unit) =
    AlertDialog(close, { TextButton({ close(); go() }) { Text(yes, style = type(16, 600)) } }, dismissButton = { TextButton(close) { Text("Keep", style = type(16, 600)) } }, title = { Text(title, style = type(24, 700)) }, text = { Text(why, style = type(15)) }, containerColor = Color.White)

/** Confirmed parts of this set, and the way out for their photos. */
@OptIn(ExperimentalLayoutApi::class)
@Composable
fun FoundList(m: Model) {
    val pack = m.pack ?: return
    if (m.found.isEmpty()) return
    var kill by remember { mutableStateOf<Int?>(null) }
    val save = rememberLauncherForActivityResult(ActivityResultContracts.CreateDocument("application/zip")) { it?.let(m::export) }
    val kinds = m.found.map { it.part }.distinct()
    Row(Modifier.fillMaxWidth(), Arrangement.SpaceBetween) {
        Text("Found in ${pack.name}", Modifier.weight(1f), style = type(16, 600))
        Text("${kinds.size} of ${pack.parts.size}", style = type(16, 600))
    }
    FlowRow(Modifier.padding(top = 10.dp), Arrangement.spacedBy(8.dp), Arrangement.spacedBy(8.dp)) {
        for (i in kinds) {
            val n = m.found.count { it.part == i }
            Box(Modifier.size(52.dp).clip(RoundedCornerShape(12.dp)).background(Tile).clickable(role = Role.Button) { kill = i }.semantics { contentDescription = "${pack.parts[i].name}, $n found. Remove" }) {
                Picture(pack.parts[i], Modifier.fillMaxSize())
                if (n > 1) Text("×$n", Modifier.align(Alignment.BottomEnd).padding(end = 4.dp), style = type(12, 700))
            }
        }
    }
    Text("Save the confirmed photos", Modifier.clickable(role = Role.Button) { save.launch("${pack.name} photos.zip") }.padding(vertical = 12.dp), style = type(16, 600), textDecoration = TextDecoration.Underline)
    kill?.let { i -> Ask("Remove ${pack.parts[i].name}?", "It is removed from the found parts, with its photos.", "Remove", { kill = null }) { m.forgetPart(i) } }
}

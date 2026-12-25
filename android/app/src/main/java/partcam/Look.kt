package partcam

import androidx.compose.foundation.BorderStroke
import androidx.compose.foundation.background
import androidx.compose.foundation.border
import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.shape.CircleShape
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material3.Icon
import androidx.compose.material3.LocalContentColor
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Text
import androidx.compose.material3.lightColorScheme
import androidx.compose.runtime.Composable
import androidx.compose.runtime.CompositionLocalProvider
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.draw.drawBehind
import androidx.compose.ui.geometry.Offset
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.SolidColor
import androidx.compose.ui.graphics.StrokeCap
import androidx.compose.ui.graphics.StrokeJoin
import androidx.compose.ui.graphics.vector.ImageVector
import androidx.compose.ui.graphics.vector.addPathNodes
import androidx.compose.ui.semantics.Role
import androidx.compose.ui.text.ExperimentalTextApi
import androidx.compose.ui.text.TextStyle
import androidx.compose.ui.text.font.Font
import androidx.compose.ui.text.font.FontFamily
import androidx.compose.ui.text.font.FontVariation
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.style.TextAlign
import androidx.compose.ui.unit.Dp
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp

val Ink = Color(0xFF10131A)
val Grey = Color(0xFF5A5F69)
val Line = Color(0xFFE3E3DF)
val Tile = Color(0xFFF3F3F0)
val Blue = Color(0xFF2B56D6)
val Lime = Color(0xFFD9FF3D)
val Dark = Color(0xB810131A)

@OptIn(ExperimentalTextApi::class)
private val Onest = FontFamily(listOf(400, 500, 600, 700).map { Font(R.font.onest, FontWeight(it), variationSettings = FontVariation.Settings(FontVariation.weight(it))) })

fun type(size: Int, weight: Int = 400, line: Double = 1.35) = TextStyle(fontFamily = Onest, fontSize = size.sp, fontWeight = FontWeight(weight), lineHeight = (size * line).sp, letterSpacing = if (size >= 26) (-0.015 * size).sp else 0.sp)

@Composable
fun Theme(content: @Composable () -> Unit) = MaterialTheme(lightColorScheme(primary = Blue, background = Color.White, surface = Color.White, onSurface = Ink, onBackground = Ink)) {
    CompositionLocalProvider(LocalContentColor provides Ink, content = content)
}

/** The cutting mat. */
fun Modifier.mat() = background(Blue).drawBehind {
    val s = 28.dp.toPx()
    val c = Color.White.copy(alpha = .13f)
    var x = 0f
    while (x < size.width) { drawLine(c, Offset(x, 0f), Offset(x, size.height), 1.dp.toPx()); x += s }
    var y = 0f
    while (y < size.height) { drawLine(c, Offset(0f, y), Offset(size.width, y), 1.dp.toPx()); y += s }
}

object Icons {
    private fun icon(name: String, width: Float, vararg d: String) = ImageVector.Builder(name, 24.dp, 24.dp, 24f, 24f).apply {
        for (p in d) addPath(addPathNodes(p), stroke = SolidColor(Color.Black), strokeLineWidth = width, strokeLineCap = StrokeCap.Round, strokeLineJoin = StrokeJoin.Round)
    }.build()

    val scan = icon("scan", 1.8f, "M4 8V5a1 1 0 0 1 1-1h3M16 4h3a1 1 0 0 1 1 1v3M20 16v3a1 1 0 0 1-1 1h-3M8 20H5a1 1 0 0 1-1-1v-3", "M8.8 12a3.2 3.2 0 1 0 6.4 0a3.2 3.2 0 1 0-6.4 0")
    val box = icon("box", 1.8f, "M12 3l8 4.5v9L12 21l-8-4.5v-9z", "M4 7.5l8 4.5 8-4.5M12 12v9")
    val photo = icon("photo", 1.8f, "M6 5h12a2 2 0 0 1 2 2v10a2 2 0 0 1-2 2H6a2 2 0 0 1-2-2V7a2 2 0 0 1 2-2z", "M4 16l5-5 4 4 2-2 5 5")
    val light = icon("light", 1.8f, "M13 3L6 13h5l-1 8 7-10h-5z")
    val down = icon("down", 1.8f, "M6 9l6 6 6-6")
    val close = icon("close", 1.8f, "M6 6l12 12M18 6L6 18")
    val plus = icon("plus", 2.4f, "M12 5v14M5 12h14")
    val find = icon("find", 1.8f, "M5 11a6 6 0 1 0 12 0a6 6 0 1 0-12 0", "M20 20l-4.5-4.5")
    val check = icon("check", 2.4f, "M5 12.5l4.5 4.5L19 7.5")
}

@Composable
fun Pill(text: String, onClick: () -> Unit, modifier: Modifier = Modifier, back: Color = Ink, front: Color = Color.White, border: Boolean = false, icon: ImageVector? = null, enabled: Boolean = true, height: Dp = 52.dp) {
    val alpha = if (enabled) 1f else .45f
    Row(
        modifier.heightIn(min = height).clip(RoundedCornerShape(30.dp)).background(back.copy(alpha = back.alpha * alpha))
            .then(if (border) Modifier.border(BorderStroke(2.dp, Line), RoundedCornerShape(30.dp)) else Modifier)
            .clickable(enabled = enabled, role = Role.Button, onClick = onClick).padding(horizontal = 20.dp, vertical = 8.dp),
        Arrangement.spacedBy(8.dp, Alignment.CenterHorizontally), Alignment.CenterVertically
    ) {
        icon?.let { Icon(it, null, Modifier.size(22.dp), front) }
        Text(text, color = front, style = type(16, 600, 1.15), textAlign = TextAlign.Center)
    }
}

@Composable
fun RoundButton(icon: ImageVector, label: String, onClick: () -> Unit, modifier: Modifier = Modifier, back: Color = Dark, front: Color = Color.White, size: Dp = 48.dp) =
    Box(modifier.size(size).clip(CircleShape).background(back).clickable(role = Role.Button, onClick = onClick), Alignment.Center) { Icon(icon, label, Modifier.size(22.dp), front) }

@Composable
fun Chip(text: String, state: State?) {
    val sure = state == State.SURE
    Row(
        Modifier.height(30.dp).clip(RoundedCornerShape(15.dp)).background(if (sure) Lime else if (state == State.LIKELY) Color.White else Tile)
            .then(if (state == State.LIKELY) Modifier.border(2.dp, Ink, RoundedCornerShape(15.dp)) else Modifier).padding(horizontal = 12.dp),
        Arrangement.spacedBy(6.dp), Alignment.CenterVertically
    ) {
        if (sure) Icon(Icons.check, null, Modifier.size(18.dp), Ink)
        Text(text, color = if (sure || state == State.LIKELY) Ink else Grey, style = type(14, 700))
    }
}

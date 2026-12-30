package com.nagiurrrr.warawa.ui

import android.Manifest
import android.os.Bundle
import androidx.activity.ComponentActivity
import androidx.activity.compose.rememberLauncherForActivityResult
import androidx.activity.compose.setContent
import androidx.activity.enableEdgeToEdge
import androidx.activity.result.contract.ActivityResultContracts
import androidx.compose.foundation.Image
import androidx.compose.foundation.background
import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.PaddingValues
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.aspectRatio
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.safeDrawingPadding
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.items
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.foundation.text.KeyboardOptions
import androidx.compose.material3.Button
import androidx.compose.material3.ButtonColors
import androidx.compose.material3.ButtonDefaults
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.OutlinedButton
import androidx.compose.material3.OutlinedTextField
import androidx.compose.material3.Surface
import androidx.compose.material3.Text
import androidx.compose.material3.darkColorScheme
import androidx.compose.runtime.Composable
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableIntStateOf
import androidx.compose.runtime.mutableLongStateOf
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.rememberCoroutineScope
import androidx.compose.runtime.setValue
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.draw.drawBehind
import androidx.compose.ui.graphics.Brush
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.Path
import androidx.compose.ui.layout.ContentScale
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.res.colorResource
import androidx.compose.ui.res.dimensionResource
import androidx.compose.ui.res.painterResource
import androidx.compose.ui.res.stringResource
import androidx.compose.ui.text.font.Font
import androidx.compose.ui.text.font.FontFamily
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.input.KeyboardType
import androidx.compose.ui.text.input.PasswordVisualTransformation
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import androidx.lifecycle.compose.collectAsStateWithLifecycle
import com.nagiurrrr.warawa.R
import com.nagiurrrr.warawa.TOPIC_EVERY_MS
import com.nagiurrrr.warawa.Warawa
import com.nagiurrrr.warawa.data.AppAssets
import com.nagiurrrr.warawa.data.Mood
import com.nagiurrrr.warawa.data.Sky
import com.nagiurrrr.warawa.data.StateStore
import com.nagiurrrr.warawa.data.WarawaState
import com.nagiurrrr.warawa.data.resolveScene
import com.nagiurrrr.warawa.data.skyAt
import com.nagiurrrr.warawa.topic.TopicRequest
import com.nagiurrrr.warawa.topic.Weather
import com.nagiurrrr.warawa.topic.claudeChatIntent
import com.nagiurrrr.warawa.work.Schedules
import kotlinx.coroutines.delay
import kotlinx.coroutines.launch
import java.time.Instant
import java.time.ZoneId
import java.time.format.DateTimeFormatter

private val Ground = Color(0xFF2E2656)
private val Red = Color(0xFFC9353F)

private val MOOD_LABELS = mapOf(
    Mood.FUTSUU to "ふだん", Mood.HANASU to "話す", Mood.TERERU_AWAWA to "照れる（あわわ）",
    Mood.TERERU_PUSHU to "照れる（ぷしゅー）", Mood.FUFUN to "ふふん", Mood.DOYA to "ドヤる",
    Mood.ABURAAGE to "油揚げ", Mood.UTOUTO to "うとうと", Mood.UTOUTO_YODARE to "うとうと（よだれ）", Mood.SUNE to "拗ね",
)

class MainActivity : ComponentActivity() {
    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        enableEdgeToEdge()
        Schedules.ensurePeriodic(this)
        setContent {
            MaterialTheme(colorScheme = darkColorScheme(primary = Red, background = Ground, surface = Ground)) {
                Surface(Modifier.fillMaxSize(), color = Ground) { Screen() }
            }
        }
    }
}

@Composable
private fun Screen() {
    val context = LocalContext.current
    val assets = remember { AppAssets.get(context) }
    val stateFlow = remember { StateStore.flow(context) }
    val state by stateFlow.collectAsStateWithLifecycle(WarawaState())
    val scope = rememberCoroutineScope()
    var now by remember { mutableLongStateOf(System.currentTimeMillis()) }
    LaunchedEffect(Unit) {
        while (true) { now = System.currentTimeMillis(); delay(1000) }
    }
    val scene = resolveScene(state, assets.lines, now)
    val outlined = ButtonDefaults.outlinedButtonColors(contentColor = colorResource(R.color.bubble_ink))
    val time = DateTimeFormatter.ofPattern("M/d H:mm").withZone(ZoneId.systemDefault())

    LazyColumn(
        modifier = Modifier.fillMaxSize().safeDrawingPadding(),
        contentPadding = PaddingValues(16.dp),
        verticalArrangement = Arrangement.spacedBy(12.dp),
    ) {
        item { Stage(scene.mood, skyAt(now), Modifier.fillMaxWidth()) }
        item { Bubble(scene.text, skyAt(now)) }
        item {
            Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                Button(
                    onClick = { scope.launch { Warawa.talk(context) } },
                    colors = ButtonDefaults.buttonColors(containerColor = Red, contentColor = Color.White),
                    modifier = Modifier.weight(1f),
                ) { Text("話して", fontWeight = FontWeight.Bold) }
                OutlinedButton(onClick = { scope.launch { Warawa.react(context) } }, colors = outlined, modifier = Modifier.weight(1f)) {
                    Text("撫でる")
                }
            }
        }
        item {
            val next = (state.topicAt + TOPIC_EVERY_MS - now).coerceAtLeast(0) / 60_000
            Text(
                "Claudeが考えた話題：残り${state.queue.size}件" +
                    (if (state.fetchedAt > 0) "（${time.format(Instant.ofEpochMilli(state.fetchedAt))} に取得）" else "（まだ取得しておらぬ）") +
                    "\n次の話題まで：約${next}分",
                color = Color(0xFFD2C6E6),
                fontSize = 13.sp,
            )
        }
        item { Heading("気分を試す（1分間）") }
        items(Mood.ALL.chunked(2)) { pair ->
            Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                pair.forEach { mood ->
                    OutlinedButton(onClick = { scope.launch { Warawa.test(context, mood) } }, colors = outlined, modifier = Modifier.weight(1f)) {
                        Text(MOOD_LABELS[mood] ?: mood, fontSize = 13.sp, maxLines = 1)
                    }
                }
                if (pair.size == 1) Spacer(Modifier.weight(1f))
            }
        }
        item { Heading("Claudeに話題を頼む") }
        item { AskSettings(state, time, outlined) }
        item { Heading("天気の話") }
        item { WeatherSettings(state, Weather.access(context), time, outlined) }
        item { Heading("話題の履歴") }
        item {
            Text(
                if (state.history.isEmpty()) "まだ何も話しておらぬ。" else "気になる話に触れると、Claudeと詳しく話せるぞ。",
                color = Color(0xFFD2C6E6),
                fontSize = 13.sp,
            )
        }
        items(state.history, key = { it.at.toString() + it.text.hashCode() }) { entry ->
            Column(
                Modifier.fillMaxWidth().clip(RoundedCornerShape(12.dp)).background(Color(0xFF3A3266))
                    .clickable(onClickLabel = stringResource(R.string.open_claude)) { context.startActivity(claudeChatIntent(entry.text)) }
                    .padding(12.dp),
            ) {
                Text(entry.text, color = Color(0xFFFFF3E6), fontSize = 15.sp, lineHeight = 22.sp)
                Spacer(Modifier.height(4.dp))
                Text(
                    time.format(Instant.ofEpochMilli(entry.at)) + if (entry.tags.isEmpty()) "" else "  #" + entry.tags.joinToString(" #"),
                    color = Color(0xFFD2C6E6),
                    fontSize = 12.sp,
                )
            }
        }
    }
}

/** Where the owner pastes the cloud task's URL and token. A saved token is never shown again. */
@Composable
private fun AskSettings(state: WarawaState, time: DateTimeFormatter, outlined: ButtonColors) {
    val context = LocalContext.current
    val scope = rememberCoroutineScope()
    var pasted by remember { mutableStateOf("") } // not rememberSaveable: the token must not reach the saved state
    val found = TopicRequest.parse(pasted)
    Column(verticalArrangement = Arrangement.spacedBy(8.dp)) {
        Text(
            when {
                state.askToken == null -> "話題を書くClaudeのURLとトークンを両方貼ると、6時間ごとと、残り5件を切った時に、わらわが話題を頼む。"
                state.askedAt == 0L -> "もうすぐClaudeに話題を頼むぞ。"
                state.askStatus == 200 -> "${time.format(Instant.ofEpochMilli(state.askedAt))} に話題を頼んだぞ。"
                state.askStatus == 401 -> "トークンが合わぬようじゃ。消して、貼り直しておくれ。"
                else -> "${time.format(Instant.ofEpochMilli(state.askedAt))} に頼んだが、届かなんだ（${state.askStatus}）。"
            },
            color = Color(0xFFD2C6E6),
            fontSize = 13.sp,
        )
        if (state.askToken == null) {
            OutlinedTextField(
                value = pasted,
                onValueChange = { pasted = it },
                label = { Text("URLとトークン") },
                singleLine = true,
                visualTransformation = PasswordVisualTransformation(),
                keyboardOptions = KeyboardOptions(keyboardType = KeyboardType.Password),
                modifier = Modifier.fillMaxWidth(),
            )
            if (pasted.isNotBlank() && found == null) Text("まだ片方しか見つからぬ。続けて貼っておくれ。", color = Color(0xFFD2C6E6), fontSize = 13.sp)
            OutlinedButton(
                onClick = {
                    val (task, token) = found ?: return@OutlinedButton
                    pasted = ""
                    scope.launch { StateStore.update(context) { it.copy(askTask = task, askToken = token, askedAt = 0, askStatus = 0) } }
                },
                enabled = found != null,
                colors = outlined,
            ) { Text("しまう") }
        } else {
            OutlinedButton(
                onClick = { scope.launch { StateStore.update(context) { it.copy(askTask = null, askToken = null) } } },
                colors = outlined,
            ) { Text("トークンを消す") }
        }
    }
}

/** Asks for the location in the two steps Android wants: while in use, then always (on its settings page). */
@Composable
private fun WeatherSettings(state: WarawaState, access: Weather.Access, time: DateTimeFormatter, outlined: ButtonColors) {
    val ask = rememberLauncherForActivityResult(ActivityResultContracts.RequestPermission()) {} // Screen looks at the access every second
    Column(verticalArrangement = Arrangement.spacedBy(8.dp)) {
        Text(
            when {
                access == Weather.Access.NONE -> "おおよその位置を教えてくれれば、Claudeに話題を頼む時、そなたのいる所の天気も添えるぞ。"
                access == Weather.Access.IN_USE -> "あと一歩じゃ。わらわは裏で天気を見るゆえ、「常に許可」を選んでおくれ。"
                state.weather == null -> "次に話題を頼む時から、天気も添えるぞ。"
                else -> "${time.format(Instant.ofEpochMilli(state.weatherAt))} に見た天気\n${state.weather}"
            },
            color = Color(0xFFD2C6E6),
            fontSize = 13.sp,
        )
        when (access) {
            Weather.Access.NONE ->
                OutlinedButton(onClick = { ask.launch(Manifest.permission.ACCESS_COARSE_LOCATION) }, colors = outlined) { Text("位置を教える") }
            Weather.Access.IN_USE ->
                OutlinedButton(onClick = { ask.launch(Manifest.permission.ACCESS_BACKGROUND_LOCATION) }, colors = outlined) { Text("「常に許可」にする") }
            Weather.Access.ALWAYS -> Unit
        }
    }
}

@Composable
private fun Heading(text: String) {
    Text(text, color = Color(0xFFFFF3E6), fontSize = 16.sp, fontWeight = FontWeight.Bold, modifier = Modifier.padding(top = 8.dp))
}

/** Same look as the widget's bubble, with its tail pointing up at わらわ. */
@Composable
private fun Bubble(text: String, sky: Sky) {
    val color = colorResource(sky.bubble).copy(alpha = 1f)
    Text(
        text,
        color = colorResource(R.color.bubble_ink),
        fontFamily = FontFamily(Font(R.font.zen_maru_gothic_medium)),
        fontSize = 18.sp,
        lineHeight = 26.sp,
        modifier = Modifier
            .fillMaxWidth()
            .drawBehind {
                val tail = 8.dp.toPx()
                drawPath(
                    Path().apply {
                        moveTo(center.x - tail, 0f)
                        lineTo(center.x, -tail)
                        lineTo(center.x + tail, 0f)
                        close()
                    },
                    color,
                )
            }
            .background(color, RoundedCornerShape(dimensionResource(R.dimen.corner)))
            .padding(14.dp),
    )
}

/** The same four layers as the widget, flipped with the same sequences. */
@Composable
private fun Stage(mood: String, sky: Sky, modifier: Modifier = Modifier) {
    val context = LocalContext.current
    val assets = remember { AppAssets.get(context) }
    val frames = assets.frames(mood)
    var face by remember(mood) { mutableIntStateOf(0) }
    var tail by remember(mood) { mutableIntStateOf(0) }
    LaunchedEffect(mood) {
        while (true) { delay(frames.faceIntervalMs.toLong()); face = (face + 1) % frames.face.size }
    }
    LaunchedEffect(mood) {
        while (true) { delay(frames.tailIntervalMs.toLong()); tail = (tail + 1) % frames.tail.size }
    }
    val layers = listOf(sky.scenery) +
        listOf(frames.tail[tail % frames.tail.size], "warawa_body", frames.face[face % frames.face.size]).map(assets::drawable)
    val colors = listOf(sky.top, sky.bottom).map { colorResource(it).copy(alpha = 1f) }
    Box(modifier.aspectRatio(140f / 128f).background(Brush.verticalGradient(colors), RoundedCornerShape(dimensionResource(R.dimen.corner)))) {
        layers.forEach { id ->
            Image(
                painterResource(id),
                contentDescription = null,
                contentScale = ContentScale.Fit,
                modifier = Modifier.fillMaxSize(),
            )
        }
    }
}

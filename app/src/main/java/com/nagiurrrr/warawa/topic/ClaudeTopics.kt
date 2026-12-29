package com.nagiurrrr.warawa.topic

import com.nagiurrrr.warawa.BuildConfig
import com.nagiurrrr.warawa.data.AppAssets
import com.nagiurrrr.warawa.data.Topic
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.withContext
import kotlinx.serialization.json.add
import kotlinx.serialization.json.buildJsonObject
import kotlinx.serialization.json.jsonArray
import kotlinx.serialization.json.jsonObject
import kotlinx.serialization.json.jsonPrimitive
import kotlinx.serialization.json.put
import kotlinx.serialization.json.putJsonArray
import okhttp3.MediaType.Companion.toMediaType
import okhttp3.OkHttpClient
import okhttp3.Request
import okhttp3.RequestBody.Companion.toRequestBody
import java.time.LocalDate
import java.time.format.DateTimeFormatter
import java.util.Locale
import java.util.concurrent.TimeUnit

/** Model used for topics; change here to switch models. */
const val TOPIC_MODEL = "claude-haiku-5-5"

/** Asks Claude for fresh topics. Returns an empty list when no key is set or anything fails. */
object ClaudeTopics {
    val enabled: Boolean get() = BuildConfig.ANTHROPIC_API_KEY.isNotBlank()

    private val client = OkHttpClient.Builder().callTimeout(15, TimeUnit.SECONDS).build()

    private const val SYSTEM = """あなたは人里離れた寂れた神社に宿る妖狐「わらわ」。一人称は「わらわ」、相手は「そなた」。尊大で少しからかう古風な口調（〜じゃ、〜のう、〜ぞ）で話す。敬語は使わない。
久しぶりに社を訪れた人の子に、雑談の話題を振る。
話題の元：ゲーム（ポケモン、ドラクエモンスターズ、ファイアーエムブレム、モンハン、テラリア、リムワールド、スレイ・ザ・スパイア、ハクスラの装備集め）、鉱石・原石、ベイブレードやプラコロなどのホビー、配信者の推し活、宝石の国のような考えさせられる漫画、博物館、季節の話。
1つの話題は2文、1文は24字以内。確かな事実だけを書く。
出力は1行に1件のJSONだけ：{"text": "話題", "tags": ["タグ"]}
タグは ore, game, hobby, oshi, manga, outing, food, doya から選ぶ。知識を披露する話題には doya、食べ物の話題には food を付ける。
前置き・説明・番号は書かない。"""

    suspend fun generate(count: Int, timeoutSeconds: Long = 15): List<Topic> {
        if (!enabled) return emptyList()
        return withContext(Dispatchers.IO) {
            runCatching {
                val today = LocalDate.now().format(DateTimeFormatter.ofPattern("M月d日（E）", Locale.JAPANESE))
                val body = buildJsonObject {
                    put("model", TOPIC_MODEL)
                    put("max_tokens", 200 * count + 100)
                    put("system", SYSTEM)
                    putJsonArray("messages") {
                        add(buildJsonObject {
                            put("role", "user")
                            put("content", "今日は$today。話題を${count}件。")
                        })
                    }
                }
                val request = Request.Builder()
                    .url("https://api.anthropic.com/v1/messages")
                    .header("x-api-key", BuildConfig.ANTHROPIC_API_KEY)
                    .header("anthropic-version", "2023-06-01")
                    .post(body.toString().toRequestBody("application/json".toMediaType()))
                    .build()
                client.newBuilder().callTimeout(timeoutSeconds, TimeUnit.SECONDS).build().newCall(request).execute().use { response ->
                    if (!response.isSuccessful) return@runCatching emptyList()
                    val root = AppAssets.json.parseToJsonElement(response.body!!.string()).jsonObject
                    val text = root["content"]!!.jsonArray
                        .mapNotNull { it.jsonObject["text"]?.jsonPrimitive?.content }
                        .joinToString("\n")
                    parse(text).take(count)
                }
            }.getOrDefault(emptyList())
        }
    }

    private fun parse(text: String): List<Topic> = text.lines().mapNotNull { line ->
        val start = line.indexOf('{')
        val end = line.lastIndexOf('}')
        if (start < 0 || end <= start) return@mapNotNull null
        runCatching { AppAssets.json.decodeFromString(Topic.serializer(), line.substring(start, end + 1)) }
            .getOrNull()
            ?.takeIf { it.text.length in 6..90 }
    }

}

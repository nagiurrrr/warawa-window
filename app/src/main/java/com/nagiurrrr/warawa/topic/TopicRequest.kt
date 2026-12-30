package com.nagiurrrr.warawa.topic

import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.withContext
import kotlinx.serialization.json.buildJsonObject
import kotlinx.serialization.json.put
import java.net.HttpURLConnection
import java.net.URL

/** Asks the Claude Code task in the cloud to run now and write more topics. */
object TopicRequest {
    private val TASK = Regex("trig_\\w+")
    private val TOKEN = Regex("sk-ant-[\\w-]+")

    fun body(weather: String?): String = buildJsonObject {
        if (weather != null) put("text", "持ち主のいる所の天気予報\n$weather")
    }.toString()

    /** Finds the task id and its token in pasted text, or null when either is missing. */
    fun parse(pasted: String): Pair<String, String>? {
        val text = pasted.replace("https:", " https:") // a URL pasted right after the token
        val task = TASK.find(text)?.value ?: return null
        val token = TOKEN.find(text)?.value ?: return null
        return task to token
    }

    /** Hands [weather] to the run as its text. Returns the HTTP status, or 0 when the server could not be reached. Never retried: each success starts a new run. */
    suspend fun send(task: String, token: String, weather: String?): Int = withContext(Dispatchers.IO) {
        runCatching {
            val connection = URL("https://api.anthropic.com/v1/claude_code/routines/$task/fire").openConnection() as HttpURLConnection
            connection.connectTimeout = 10_000
            connection.readTimeout = 30_000
            connection.instanceFollowRedirects = false // never hand the token to another host
            try {
                connection.requestMethod = "POST"
                connection.doOutput = true
                connection.setRequestProperty("Authorization", "Bearer $token")
                connection.setRequestProperty("anthropic-version", "2026-10-21")
                connection.setRequestProperty("Content-Type", "application/json")
                connection.outputStream.use { it.write(body(weather).toByteArray()) }
                connection.responseCode
            } finally {
                connection.disconnect()
            }
        }.getOrDefault(0)
    }
}

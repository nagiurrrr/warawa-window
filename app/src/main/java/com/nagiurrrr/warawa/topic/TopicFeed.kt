package com.nagiurrrr.warawa.topic

import com.nagiurrrr.warawa.data.AppAssets
import com.nagiurrrr.warawa.data.Topic
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.withContext
import kotlinx.serialization.builtins.ListSerializer
import java.net.HttpURLConnection
import java.net.URL

private const val FEED_URL =
    "https://raw.githubusercontent.com/nagiurrrr/warawa-window/refs/heads/claude/topics/topics.json"

/** Topics written by a scheduled Claude Code task and kept on the repository's claude/topics branch. */
object TopicFeed {
    /** Newest first, or null when offline or the file cannot be read. */
    suspend fun fetch(): List<Topic>? = withContext(Dispatchers.IO) {
        runCatching {
            val connection = URL(FEED_URL).openConnection() as HttpURLConnection
            // Short enough for a widget update broadcast, which has about 10 seconds.
            connection.connectTimeout = 3000
            connection.readTimeout = 3000
            try {
                val raw = connection.inputStream.bufferedReader().use { it.readText() }
                AppAssets.json.decodeFromString(ListSerializer(Topic.serializer()), raw).filter { it.text.length in 6..90 }
            } finally {
                connection.disconnect()
            }
        }.getOrNull()
    }
}

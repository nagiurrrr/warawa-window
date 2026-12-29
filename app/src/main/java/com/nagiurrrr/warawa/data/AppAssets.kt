package com.nagiurrrr.warawa.data

import android.content.Context
import kotlinx.serialization.decodeFromString
import kotlinx.serialization.json.Json

/** Read-only data shipped in assets: frame sequences, built-in topics and mood lines. */
class AppAssets private constructor(context: Context) {
    val sequences: Sequences = read(context, "sequences.json")
    val topics: List<Topic> = read(context, "topics.json")
    val lines: Lines = read(context, "lines.json")

    private val res = context.resources
    private val pkg = context.packageName
    private val ids = HashMap<String, Int>()

    /** Resource id of a drawable named in sequences.json. */
    fun drawable(name: String): Int = ids.getOrPut(name) {
        @Suppress("DiscouragedApi")
        res.getIdentifier(name, "drawable", pkg).also { require(it != 0) { "missing drawable $name" } }
    }

    fun frames(mood: String): MoodFrames = sequences.moods[mood] ?: sequences.moods.getValue(Mood.FUTSUU)

    companion object {
        val json = Json { ignoreUnknownKeys = true }

        @Volatile private var instance: AppAssets? = null

        fun get(context: Context): AppAssets =
            instance ?: synchronized(this) { instance ?: AppAssets(context.applicationContext).also { instance = it } }

        private inline fun <reified T> read(context: Context, name: String): T =
            context.assets.open(name).bufferedReader().use { json.decodeFromString(it.readText()) }
    }
}

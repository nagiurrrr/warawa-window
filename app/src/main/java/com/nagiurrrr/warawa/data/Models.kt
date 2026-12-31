package com.nagiurrrr.warawa.data

import kotlinx.serialization.Serializable

/**
 * A topic わらわ brings up: one or two short sentences, with tags such as "doya" or "food".
 * A built-in one with [on] ("MM-dd") is for that day of the year only.
 */
@Serializable
data class Topic(val text: String, val tags: List<String> = emptyList(), val on: String? = null)

@Serializable
data class HistoryEntry(val text: String, val tags: List<String> = emptyList(), val at: Long)

/** Frame order for one mood: drawable names, repeated names hold a frame longer. */
@Serializable
data class MoodFrames(
    val face: List<String>,
    val faceIntervalMs: Int = 500,
    val tail: List<String>,
    val tailIntervalMs: Int = 1500,
)

@Serializable
data class Sequences(val moods: Map<String, MoodFrames>)

/** Short lines for moods that do not show the current topic (art: app/src/main/assets/lines.json). */
@Serializable
data class Lines(
    val tereru: List<String>,
    val fufun: List<String>,
    val utouto: List<String>,
    val sune: List<String>,
    val sune_end: String,
)

/** Everything the widget and app remember, stored as one JSON value. */
@Serializable
data class WarawaState(
    val current: Topic? = null,
    val topicAt: Long = 0,
    /** Topics from the feed not shown yet, newest first. */
    val queue: List<Topic> = emptyList(),
    val history: List<HistoryEntry> = emptyList(),
    /** Built-in topic to try next, as an index into topics.json. */
    val builtinNext: Int = 0,
    /** A short-lived mood (talking, reacting, after a topic) and when it ends. */
    val tempMood: String? = null,
    val tempUntil: Long = 0,
    val tempText: String? = null,
    /** Mood to show for 10 s once the current temporary mood ends (doya / aburaage after talking). */
    val after: String? = null,
    val lastInteraction: Long = 0,
    /** When the topic feed was last read successfully. */
    val fetchedAt: Long = 0,
    /** The cloud task to ask for more topics and its token, pasted in the app. Never show or log the token. */
    val askTask: String? = null,
    val askToken: String? = null,
    /** When more topics were last asked for, and the HTTP status that came back (0: unreachable). */
    val askedAt: Long = 0,
    val askStatus: Int = 0,
    /** Where the phone last was (rounded to about 10 km; used when it cannot tell), and the forecast last sent to Claude. */
    val place: String? = null,
    val weather: String? = null,
    val weatherAt: Long = 0,
)

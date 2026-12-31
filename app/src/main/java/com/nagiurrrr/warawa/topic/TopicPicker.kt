package com.nagiurrrr.warawa.topic

import com.nagiurrrr.warawa.data.HistoryEntry
import com.nagiurrrr.warawa.data.Topic
import com.nagiurrrr.warawa.data.WarawaState
import java.time.Instant
import java.time.ZoneId
import java.time.format.DateTimeFormatter

private const val DAY_MS = 24 * 60 * 60 * 1000L
private const val HISTORY_MAX = 100
private val MONTH_DAY = DateTimeFormatter.ofPattern("MM-dd")

/** Chooses the next topic: ones for today first, then ones from the feed, then built-in ones in order, skipping any shown in the last 24 h. */
object TopicPicker {
    fun next(state: WarawaState, topics: List<Topic>, now: Long, zone: ZoneId = ZoneId.systemDefault()): Pair<Topic, WarawaState> {
        val recent = state.history.filter { now - it.at < DAY_MS }.map { it.text }.toSet()
        val today = Instant.ofEpochMilli(now).atZone(zone).format(MONTH_DAY)
        topics.firstOrNull { it.on == today && it.text !in recent }?.let { return it to state }
        if (state.queue.isNotEmpty()) {
            val topic = state.queue.first()
            return topic to state.copy(queue = state.queue.drop(1))
        }
        val builtin = topics.filter { it.on == null }
        val n = builtin.size
        val start = state.builtinNext.mod(n)
        val index = (0 until n).map { (start + it) % n }
            .firstOrNull { builtin[it].text !in recent && builtin[it].text != state.current?.text }
            ?: (0 until n).map { (start + it) % n }.first { builtin[it].text != state.current?.text }
        return builtin[index] to state.copy(builtinNext = index + 1)
    }

    /** Replaces the queue with the topics of [feed] that the history does not hold. */
    fun refill(state: WarawaState, feed: List<Topic>): WarawaState {
        val shown = state.history.map { it.text }.toSet()
        return state.copy(queue = feed.filter { it.text !in shown })
    }

    /** Makes [topic] current and records it in the history. */
    fun show(state: WarawaState, topic: Topic, now: Long): WarawaState = state.copy(
        current = topic,
        topicAt = now,
        history = (listOf(HistoryEntry(topic.text, topic.tags, now)) + state.history).take(HISTORY_MAX),
    )
}

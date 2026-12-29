package com.nagiurrrr.warawa

import android.content.Context
import com.nagiurrrr.warawa.data.AppAssets
import com.nagiurrrr.warawa.data.Mood
import com.nagiurrrr.warawa.data.StateStore
import com.nagiurrrr.warawa.data.WarawaState
import com.nagiurrrr.warawa.data.resolveScene
import com.nagiurrrr.warawa.topic.ClaudeTopics
import com.nagiurrrr.warawa.topic.TopicPicker
import com.nagiurrrr.warawa.widget.WidgetRenderer
import com.nagiurrrr.warawa.work.Schedules
import kotlin.random.Random

private const val TOPIC_EVERY_MS = 90 * 60 * 1000L
private const val ASK_EVERY_MS = 6 * 60 * 60 * 1000L
private const val TEST_MS = 60_000L

/** Everything that changes what わらわ shows goes through here, then the widgets are redrawn. */
object Warawa {

    /** Tapping the bubble ([話して] in the app): the next topic, and she talks. A sulking わらわ gets over it first. */
    suspend fun talk(context: Context) {
        val now = System.currentTimeMillis()
        if (isSulking(context, now)) return endSulk(context, now)
        val needsOne = StateStore.read(context).queue.isEmpty()
        val fresh = if (needsOne) ClaudeTopics.generate(1, timeoutSeconds = 7) else emptyList()
        StateStore.update(context) { s -> showNext(context, s.copy(queue = s.queue + fresh), now).copy(lastInteraction = now) }
        refresh(context)
    }

    /** Tapping わらわ herself: she gets flustered (70%) or smug (30%). */
    suspend fun react(context: Context) {
        val now = System.currentTimeMillis()
        if (isSulking(context, now)) return endSulk(context, now)
        val lines = AppAssets.get(context).lines
        StateStore.update(context) { s ->
            val flustered = Random.nextFloat() < 0.7f
            val mood = if (!flustered) Mood.FUFUN else if (Random.nextBoolean()) Mood.TERERU_AWAWA else Mood.TERERU_PUSHU
            val text = (if (flustered) lines.tereru else lines.fufun).random()
            s.copy(tempMood = mood, tempUntil = now + Mood.REACT_MS, tempText = text, after = null, lastInteraction = now)
        }
        refresh(context)
    }

    /** Called by the periodic worker: a new topic every 90 minutes, fresh generated topics every 6 hours. */
    suspend fun tick(context: Context) {
        val now = System.currentTimeMillis()
        val state = StateStore.read(context)
        if (state.lastInteraction == 0L) StateStore.update(context) { it.copy(lastInteraction = now) }
        if (ClaudeTopics.enabled && now - state.lastAskAt >= ASK_EVERY_MS) {
            val fresh = ClaudeTopics.generate(3)
            StateStore.update(context) { it.copy(queue = it.queue + fresh, lastAskAt = now) }
        }
        val busy = state.tempMood != null && now < state.tempUntil
        if (!busy && (state.current == null || now - state.topicAt >= TOPIC_EVERY_MS)) {
            StateStore.update(context) { showNext(context, it, now) }
        }
        refresh(context)
    }

    /** Called when a temporary mood ends: chain into doya / aburaage if a topic asked for it. */
    suspend fun onMoodEnd(context: Context) {
        val now = System.currentTimeMillis()
        StateStore.update(context) { s ->
            if (s.after != null && now >= s.tempUntil - 1000) {
                s.copy(tempMood = s.after, tempUntil = now + Mood.AFTER_MS, tempText = null, after = null)
            } else s
        }
        refresh(context)
    }

    /** App screen: show [mood] for one minute on the widget and in the preview. */
    suspend fun test(context: Context, mood: String) {
        val now = System.currentTimeMillis()
        val lines = AppAssets.get(context).lines
        val text = when (mood) {
            Mood.TERERU_AWAWA, Mood.TERERU_PUSHU -> lines.tereru.random()
            Mood.FUFUN -> lines.fufun.random()
            Mood.UTOUTO, Mood.UTOUTO_YODARE -> lines.utouto.random()
            Mood.SUNE -> lines.sune.random()
            else -> null
        }
        StateStore.update(context) { it.copy(tempMood = mood, tempUntil = now + TEST_MS, tempText = text, after = null) }
        refresh(context)
    }

    /** Redraws every widget and sets the alarm for the end of a temporary mood. */
    suspend fun refresh(context: Context) {
        val state = StateStore.read(context)
        if (state.tempMood != null && state.tempUntil > System.currentTimeMillis()) {
            Schedules.alarmAt(context, state.tempUntil)
        }
        WidgetRenderer.updateAll(context, state)
    }

    private fun showNext(context: Context, s: WarawaState, now: Long): WarawaState {
        val (topic, picked) = TopicPicker.next(s, AppAssets.get(context).topics, now)
        val after = when {
            "doya" in topic.tags -> Mood.DOYA
            "food" in topic.tags -> Mood.ABURAAGE
            else -> null
        }
        return TopicPicker.show(picked, topic, now)
            .copy(tempMood = Mood.HANASU, tempUntil = now + Mood.HANASU_MS, tempText = null, after = after)
    }

    private suspend fun isSulking(context: Context, now: Long): Boolean {
        val s = StateStore.read(context)
        return resolveScene(s, AppAssets.get(context).lines, now).mood == Mood.SUNE
    }

    private suspend fun endSulk(context: Context, now: Long) {
        val lines = AppAssets.get(context).lines
        StateStore.update(context) {
            it.copy(tempMood = Mood.TERERU_AWAWA, tempUntil = now + Mood.REACT_MS, tempText = lines.sune_end, after = null, lastInteraction = now)
        }
        refresh(context)
    }
}

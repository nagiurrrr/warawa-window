package com.nagiurrrr.warawa

import android.content.Context
import android.os.PowerManager
import com.nagiurrrr.warawa.data.AppAssets
import com.nagiurrrr.warawa.data.Mood
import com.nagiurrrr.warawa.data.StateStore
import com.nagiurrrr.warawa.data.WarawaState
import com.nagiurrrr.warawa.data.resolveScene
import com.nagiurrrr.warawa.topic.TopicFeed
import com.nagiurrrr.warawa.topic.TopicPicker
import com.nagiurrrr.warawa.topic.TopicRequest
import com.nagiurrrr.warawa.topic.Weather
import com.nagiurrrr.warawa.widget.WidgetRenderer
import com.nagiurrrr.warawa.work.Schedules
import kotlin.random.Random

/** 8 minutes plus the alarm's slack (it may come up to 75% late): about every 10 minutes. */
const val TOPIC_EVERY_MS = 8 * 60 * 1000L
private const val FETCH_EVERY_MS = 60 * 60 * 1000L
private const val ASK_EVERY_MS = 6 * 60 * 60 * 1000L
private const val ASK_AGAIN_MS = 60 * 60 * 1000L
private const val ASK_BELOW = 5
private const val TEST_MS = 60_000L

/** Everything that changes what わらわ shows goes through here, then the widgets are redrawn. */
object Warawa {

    /** Tapping the bubble ([話して] in the app): the next topic, and she talks. A sulking わらわ gets over it first. */
    suspend fun talk(context: Context) {
        val now = System.currentTimeMillis()
        if (isSulking(context, now)) return endSulk(context, now)
        val state = StateStore.update(context) { s -> showNext(context, s, now).copy(lastInteraction = now) }
        if (shouldAsk(state, now)) Schedules.askForTopics(context)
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

    /** Called every 15 minutes, and by an alarm while the phone is awake: a new topic when due, a look at the topic feed every hour. */
    suspend fun tick(context: Context) {
        val now = System.currentTimeMillis()
        val state = StateStore.read(context)
        if (state.lastInteraction == 0L) StateStore.update(context) { it.copy(lastInteraction = now) }
        if (now - state.fetchedAt >= FETCH_EVERY_MS) {
            fetchTopics(context)
        }
        val screenOn = context.getSystemService(PowerManager::class.java).isInteractive
        val lines = AppAssets.get(context).lines
        val shown = StateStore.update(context) { s ->
            val due = s.current == null || (screenOn && now - s.topicAt >= TOPIC_EVERY_MS)
            // Not while another mood holds the bubble: the topic would pass unread.
            val free = resolveScene(s, lines, now).mood in setOf(Mood.FUTSUU, Mood.ABURAAGE) && now >= s.tempUntil
            if (due && free) showNext(context, s, now) else s
        }
        val next = shown.topicAt + TOPIC_EVERY_MS
        Schedules.tickAt(context, if (next > now) next else now + TOPIC_EVERY_MS)
        if (shouldAsk(shown, now)) Schedules.askForTopics(context)
        refresh(context)
    }

    /** Rebuilds the queue from the topic feed; keeps it as it is when the feed cannot be read. */
    suspend fun fetchTopics(context: Context) {
        val feed = TopicFeed.fetch() ?: return
        StateStore.update(context) { TopicPicker.refill(it, feed).copy(fetchedAt = System.currentTimeMillis()) }
    }

    /** Looks at the feed first, then asks Claude for more, with the weather, if they are still due. */
    suspend fun askForTopics(context: Context) {
        fetchTopics(context)
        val now = System.currentTimeMillis()
        val state = StateStore.read(context)
        if (!shouldAsk(state, now)) return
        StateStore.update(context) { it.copy(askedAt = now, askStatus = 0) }
        val status = TopicRequest.send(state.askTask!!, state.askToken!!, weather(context))
        StateStore.update(context) { it.copy(askStatus = status) }
        if (status == 200) Schedules.fetchLater(context)
    }

    /** The forecast where the phone is, or was last known to be. Null without either: Claude then writes without it. */
    private suspend fun weather(context: Context): String? {
        if (Weather.access(context) == Weather.Access.NONE) return null
        val place = Weather.locate(context) ?: StateStore.read(context).place ?: return null
        val weather = Weather.fetch(place)
        StateStore.update(context) {
            if (weather == null) it.copy(place = place)
            else it.copy(place = place, weather = weather, weatherAt = System.currentTimeMillis())
        }
        return weather
    }

    /** Every 6 hours, or sooner (but at most hourly) when topics run low. */
    fun shouldAsk(s: WarawaState, now: Long): Boolean =
        s.askTask != null && s.askToken != null &&
            now - s.askedAt >= if (s.queue.size < ASK_BELOW) ASK_AGAIN_MS else ASK_EVERY_MS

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

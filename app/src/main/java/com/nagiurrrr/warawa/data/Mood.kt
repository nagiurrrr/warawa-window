package com.nagiurrrr.warawa.data

import com.nagiurrrr.warawa.R
import java.time.Instant
import java.time.ZoneId

/** Mood names match the keys of art/sequences.json. */
object Mood {
    const val FUTSUU = "futsuu"
    const val HANASU = "hanasu"
    const val TERERU_AWAWA = "tereru_awawa"
    const val TERERU_PUSHU = "tereru_pushu"
    const val FUFUN = "fufun"
    const val DOYA = "doya"
    const val ABURAAGE = "aburaage"
    const val UTOUTO = "utouto"
    const val UTOUTO_YODARE = "utouto_yodare"
    const val SUNE = "sune"

    val ALL = listOf(FUTSUU, HANASU, TERERU_AWAWA, TERERU_PUSHU, FUFUN, DOYA, ABURAAGE, UTOUTO, UTOUTO_YODARE, SUNE)

    const val HANASU_MS = 20_000L
    const val AFTER_MS = 10_000L
    const val REACT_MS = 8_000L
    const val SUNE_AFTER_MS = 24 * 60 * 60 * 1000L
}

/** The sky behind わらわ: her scenery layer, the widget background and its two gradient colors, and the bubble color. */
enum class Sky(val scenery: Int, val background: Int, val top: Int, val bottom: Int, val bubble: Int) {
    DAY(R.drawable.warawa_bg_day, R.drawable.widget_bg_day, R.color.sky_day_top, R.color.sky_day_bottom, R.color.bubble_day),
    EVENING(R.drawable.warawa_bg_evening, R.drawable.widget_bg_evening, R.color.sky_evening_top, R.color.sky_evening_bottom, R.color.bubble_evening),
    NIGHT(R.drawable.warawa_bg_night, R.drawable.widget_bg_night, R.color.sky_night_top, R.color.sky_night_bottom, R.color.bubble_night),
}

/** Day 6:00-16:00, evening 16:00-19:00, night otherwise. */
fun skyAt(now: Long, zone: ZoneId = ZoneId.systemDefault()): Sky = when (Instant.ofEpochMilli(now).atZone(zone).hour) {
    in 6 until 16 -> Sky.DAY
    in 16 until 19 -> Sky.EVENING
    else -> Sky.NIGHT
}

/** What the widget shows right now. */
data class Scene(val mood: String, val text: String)

/**
 * Picks the mood and bubble text for [now].
 * Order: temporary mood > sulking > dozing (3:00-6:00) > snack time (15:00-15:30) > usual.
 */
fun resolveScene(state: WarawaState, lines: Lines, now: Long, zone: ZoneId = ZoneId.systemDefault()): Scene {
    val topicText = state.current?.text ?: "…ほう、久しいのう。何か話してほしくば、わらわを呼ぶがよい。"
    val hourSlot = now / (60 * 60 * 1000L)

    if (state.tempMood != null && now < state.tempUntil) return Scene(state.tempMood, state.tempText ?: topicText)
    if (state.lastInteraction > 0 && now - state.lastInteraction >= Mood.SUNE_AFTER_MS) {
        return Scene(Mood.SUNE, lines.sune.pick(hourSlot))
    }
    val local = Instant.ofEpochMilli(now).atZone(zone)
    val minutes = local.hour * 60 + local.minute
    if (minutes in 3 * 60 until 6 * 60) {
        // Roughly one refresh in four shows the drooling variant.
        val drool = (now / (15 * 60 * 1000L)) % 4 == 0L
        return Scene(if (drool) Mood.UTOUTO_YODARE else Mood.UTOUTO, lines.utouto.pick(hourSlot))
    }
    if (minutes in 15 * 60 until 15 * 60 + 30) return Scene(Mood.ABURAAGE, topicText)
    return Scene(Mood.FUTSUU, topicText)
}

private fun List<String>.pick(slot: Long): String = this[(slot % size).toInt()]

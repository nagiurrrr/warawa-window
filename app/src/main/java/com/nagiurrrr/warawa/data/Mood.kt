package com.nagiurrrr.warawa.data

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

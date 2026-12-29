package com.nagiurrrr.warawa

import com.nagiurrrr.warawa.data.HistoryEntry
import com.nagiurrrr.warawa.data.Lines
import com.nagiurrrr.warawa.data.Mood
import com.nagiurrrr.warawa.data.Sky
import com.nagiurrrr.warawa.data.Topic
import com.nagiurrrr.warawa.data.WarawaState
import com.nagiurrrr.warawa.data.resolveScene
import com.nagiurrrr.warawa.data.skyAt
import com.nagiurrrr.warawa.topic.TopicPicker
import org.junit.Assert.assertEquals
import org.junit.Assert.assertTrue
import org.junit.Test
import java.time.LocalDateTime
import java.time.ZoneId

/** The rules of time and order, which take hours to notice on a real phone. */
class RulesTest {
    private val zone = ZoneId.of("Asia/Tokyo")
    private val lines = Lines(listOf("t"), listOf("f"), listOf("u"), listOf("s"), "e")
    private val dozing = setOf(Mood.UTOUTO, Mood.UTOUTO_YODARE)
    private val day = 24 * 60 * 60 * 1000L

    private fun at(hour: Int, minute: Int = 0) =
        LocalDateTime.of(2026, 12, 30, hour, minute).atZone(zone).toInstant().toEpochMilli()

    private fun mood(now: Long, state: WarawaState = WarawaState(lastInteraction = now)) =
        resolveScene(state, lines, now, zone).mood

    @Test
    fun moodFollowsTheClock() {
        assertEquals(Mood.FUTSUU, mood(at(2, 59)))
        assertTrue(mood(at(3)) in dozing)
        assertTrue(mood(at(5, 59)) in dozing)
        assertEquals(Mood.FUTSUU, mood(at(6)))
        assertEquals(Mood.FUTSUU, mood(at(14, 59)))
        assertEquals(Mood.ABURAAGE, mood(at(15)))
        assertEquals(Mood.FUTSUU, mood(at(15, 30)))
    }

    @Test
    fun droolsForOneQuarterOfAnHour() {
        val moods = listOf(0, 15, 30, 45).map { mood(at(4, it)) }
        assertEquals(1, moods.count { it == Mood.UTOUTO_YODARE })
    }

    @Test
    fun sulksAfterADayAndBeforeDozing() {
        val now = at(4)
        assertTrue(mood(now, WarawaState(lastInteraction = now - day + 1)) in dozing)
        assertEquals(Mood.SUNE, mood(now, WarawaState(lastInteraction = now - day)))
    }

    @Test
    fun temporaryMoodWinsUntilItEnds() {
        val now = at(12)
        val state = WarawaState(tempMood = Mood.DOYA, tempUntil = now, lastInteraction = now - 2 * day)
        assertEquals(Mood.DOYA, mood(now - 1, state))
        assertEquals(Mood.SUNE, mood(now, state))
    }

    @Test
    fun skyFollowsTheClock() {
        val skies = listOf(at(5, 59), at(6), at(15, 59), at(16), at(18, 59), at(19)).map { skyAt(it, zone) }
        assertEquals(listOf(Sky.NIGHT, Sky.DAY, Sky.DAY, Sky.EVENING, Sky.EVENING, Sky.NIGHT), skies)
    }

    @Test
    fun queueComesFirstThenBuiltinNotShownInADay() {
        val now = at(12)
        val builtin = listOf(Topic("a"), Topic("b"), Topic("c"))
        val queued = WarawaState(queue = listOf(Topic("q1"), Topic("q2")))
        val (first, rest) = TopicPicker.next(queued, builtin, now)
        assertEquals("q1", first.text)
        assertEquals(listOf(Topic("q2")), rest.queue)

        val history = listOf(HistoryEntry("a", at = now - 1), HistoryEntry("b", at = now - day))
        assertEquals("b", TopicPicker.next(WarawaState(history = history), builtin, now).first.text)
    }

    @Test
    fun repeatsABuiltinButNeverTheCurrentOneWhenAllAreRecent() {
        val now = at(12)
        val builtin = listOf(Topic("a"), Topic("b"))
        val state = WarawaState(current = Topic("a"), history = builtin.map { HistoryEntry(it.text, at = now) })
        assertEquals("b", TopicPicker.next(state, builtin, now).first.text)
    }

    @Test
    fun refillLeavesOutTopicsAlreadyShown() {
        val state = WarawaState(history = listOf(HistoryEntry("old", at = 0)))
        assertEquals(listOf(Topic("new")), TopicPicker.refill(state, listOf(Topic("new"), Topic("old"))).queue)
    }
}

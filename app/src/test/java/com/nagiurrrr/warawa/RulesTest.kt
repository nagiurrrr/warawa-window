package com.nagiurrrr.warawa

import com.nagiurrrr.warawa.data.AppAssets
import com.nagiurrrr.warawa.data.HistoryEntry
import com.nagiurrrr.warawa.data.Lines
import com.nagiurrrr.warawa.data.Mood
import com.nagiurrrr.warawa.data.Sequences
import com.nagiurrrr.warawa.data.Sky
import com.nagiurrrr.warawa.data.Topic
import com.nagiurrrr.warawa.data.WarawaState
import com.nagiurrrr.warawa.data.resolveScene
import com.nagiurrrr.warawa.data.skyAt
import com.nagiurrrr.warawa.topic.TopicPicker
import com.nagiurrrr.warawa.topic.TopicRequest
import com.nagiurrrr.warawa.topic.Weather
import kotlinx.serialization.builtins.ListSerializer
import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertTrue
import org.junit.Test
import java.io.File
import java.time.LocalDateTime
import java.time.MonthDay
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
    fun topicOfTheDayComesFirstOnceAndOnNoOtherDay() {
        val now = at(12) // December 30
        val topics = listOf(Topic("other", on = "01-01"), Topic("a"), Topic("today", on = "12-30"))
        val state = WarawaState(queue = listOf(Topic("q")))
        val (first, rest) = TopicPicker.next(state, topics, now, zone)
        assertEquals("today", first.text)
        assertEquals("q", TopicPicker.next(TopicPicker.show(rest, first, now), topics, now, zone).first.text)
        assertEquals("a", TopicPicker.next(WarawaState(), topics, now - day, zone).first.text)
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

    /** The app reads these at start, so a typo in one would crash it. */
    @Test
    fun shippedJsonIsCompleteAndEveryFrameIsDrawn() {
        val topics = AppAssets.json.decodeFromString(ListSerializer(Topic.serializer()), File("src/main/assets/topics.json").readText())
        assertTrue(topics.count { it.on == null } > 1)
        topics.mapNotNull { it.on }.forEach { MonthDay.parse("--$it") }

        val shipped = AppAssets.json.decodeFromString(Lines.serializer(), File("src/main/assets/lines.json").readText())
        assertTrue(listOf(shipped.tereru, shipped.fufun, shipped.utouto, shipped.sune).all { it.isNotEmpty() })

        val moods = AppAssets.json.decodeFromString(Sequences.serializer(), File("../art/sequences.json").readText()).moods
        assertEquals(Mood.ALL.toSet(), moods.keys)
        assertTrue(moods.values.all { it.face.isNotEmpty() && it.tail.isNotEmpty() })
        val frames = moods.values.flatMap { it.face + it.tail }.toSet() + "warawa_body"
        assertEquals(emptyList<String>(), frames.filterNot { File("src/main/res/drawable/$it.xml").exists() })
    }

    @Test
    fun asksEverySixHoursOrHourlyWhenLow() {
        val now = at(12)
        val hour = 60 * 60 * 1000L
        fun ask(topics: Int, hoursAgo: Int) =
            Warawa.shouldAsk(WarawaState(askTask = "t", askToken = "k", askedAt = now - hoursAgo * hour, queue = List(topics) { Topic("$it") }), now)
        assertFalse(ask(5, 5))
        assertTrue(ask(5, 6))
        assertFalse(ask(4, 0))
        assertTrue(ask(4, 1))
        assertFalse(Warawa.shouldAsk(WarawaState(), now))
    }

    @Test
    fun weatherIsOneLineADayWithoutThePlace() {
        val raw = """{"latitude":35.7,"longitude":139.7,"daily":{"time":["2026-12-31","2027-01-01"],"weather_code":[63,0],
            "temperature_2m_max":[7.4,9.0],"temperature_2m_min":[0.6,-1.2],"precipitation_probability_max":[80,null],
            "precipitation_sum":[45.2,0.0],"wind_gusts_10m_max":[27.8,6.0]}}"""
        val lines = "2026-12-31：雨、最高7℃、最低1℃、降水確率80%、降水量45mm、最大瞬間風速28m/s\n" +
            "2027-01-01：晴れ、最高9℃、最低-1℃、降水量0mm、最大瞬間風速6m/s"
        assertEquals(lines, Weather.describe(raw))
        assertEquals("latitude=35.7&longitude=139.7", Weather.place(35.6812, 139.6503))
    }

    @Test
    fun requestCarriesTheWeatherOnlyWhenThereIsSome() {
        assertEquals("{}", TopicRequest.body(null))
        assertEquals("""{"text":"持ち主のいる所の天気予報\n晴れ"}""", TopicRequest.body("晴れ"))
    }
}

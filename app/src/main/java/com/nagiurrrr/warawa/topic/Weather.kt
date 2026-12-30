package com.nagiurrrr.warawa.topic

import android.Manifest
import android.annotation.SuppressLint
import android.content.Context
import android.content.pm.PackageManager
import android.location.Location
import android.location.LocationManager
import android.location.LocationRequest
import android.os.CancellationSignal
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.suspendCancellableCoroutine
import kotlinx.coroutines.withContext
import kotlinx.coroutines.withTimeoutOrNull
import kotlinx.serialization.Serializable
import kotlinx.serialization.json.Json
import java.net.HttpURLConnection
import java.net.URL
import java.util.Locale
import kotlin.coroutines.resume
import kotlin.math.roundToInt

private const val LOCATE_MS = 20_000L

/** The forecast for where the phone is, as a few lines for Claude. The place itself is only ever sent to Open-Meteo. */
object Weather {
    enum class Access { NONE, IN_USE, ALWAYS }

    fun access(context: Context): Access {
        fun has(permission: String) = context.checkSelfPermission(permission) == PackageManager.PERMISSION_GRANTED
        return when {
            !has(Manifest.permission.ACCESS_COARSE_LOCATION) -> Access.NONE
            !has(Manifest.permission.ACCESS_BACKGROUND_LOCATION) -> Access.IN_USE
            else -> Access.ALWAYS
        }
    }

    /** "latitude=35.7&longitude=139.7", rounded to about 10 km, or null when the phone cannot tell. */
    @SuppressLint("MissingPermission") // access() has checked it
    suspend fun locate(context: Context): String? {
        if (access(context) == Access.NONE) return null
        val manager = context.getSystemService(LocationManager::class.java)
        return runCatching {
            val provider = listOf(LocationManager.FUSED_PROVIDER, LocationManager.NETWORK_PROVIDER)
                .firstOrNull { manager.hasProvider(it) && manager.isProviderEnabled(it) } ?: return null
            val request = LocationRequest.Builder(0).setQuality(LocationRequest.QUALITY_LOW_POWER).setDurationMillis(LOCATE_MS).build()
            val found = withTimeoutOrNull(LOCATE_MS) {
                suspendCancellableCoroutine<Location?> { waiting ->
                    val cancel = CancellationSignal()
                    waiting.invokeOnCancellation { cancel.cancel() }
                    manager.getCurrentLocation(provider, request, cancel, context.mainExecutor) { if (waiting.isActive) waiting.resume(it) }
                }
            } ?: manager.getLastKnownLocation(provider)
            found?.let { place(it.latitude, it.longitude) }
        }.getOrNull()
    }

    fun place(latitude: Double, longitude: Double): String =
        String.format(Locale.ROOT, "latitude=%.1f&longitude=%.1f", latitude, longitude)

    /** Today and tomorrow at [place], or null when the forecast cannot be read. */
    suspend fun fetch(place: String): String? = withContext(Dispatchers.IO) {
        runCatching {
            val url = "https://api.open-meteo.com/v1/forecast?$place&daily=weather_code,temperature_2m_max,temperature_2m_min," +
                "precipitation_probability_max,precipitation_sum,wind_gusts_10m_max&wind_speed_unit=ms&timezone=auto&forecast_days=2"
            val connection = URL(url).openConnection() as HttpURLConnection
            connection.connectTimeout = 10_000
            connection.readTimeout = 10_000
            try {
                describe(connection.inputStream.bufferedReader().use { it.readText() })
            } finally {
                connection.disconnect()
            }
        }.getOrNull()
    }

    /** One line a day: "2026-12-31：雨、最高7℃、最低1℃、降水確率80%、降水量45mm、最大瞬間風速28m/s". */
    fun describe(raw: String): String {
        val daily = JSON.decodeFromString(Forecast.serializer(), raw).daily
        return daily.time.indices.joinToString("\n") { i ->
            listOfNotNull(
                daily.weather_code.getOrNull(i)?.let(::sky),
                daily.temperature_2m_max.getOrNull(i)?.let { "最高${it.roundToInt()}℃" },
                daily.temperature_2m_min.getOrNull(i)?.let { "最低${it.roundToInt()}℃" },
                daily.precipitation_probability_max.getOrNull(i)?.let { "降水確率${it.roundToInt()}%" },
                daily.precipitation_sum.getOrNull(i)?.let { "降水量${it.roundToInt()}mm" },
                daily.wind_gusts_10m_max.getOrNull(i)?.let { "最大瞬間風速${it.roundToInt()}m/s" },
            ).joinToString("、", prefix = "${daily.time[i]}：")
        }
    }

    /** WMO weather codes, as Open-Meteo uses them. */
    private fun sky(code: Int): String = when (code) {
        0, 1 -> "晴れ"
        2 -> "晴れ時々くもり"
        3 -> "くもり"
        45, 48 -> "霧"
        in 51..57 -> "霧雨"
        in 61..67 -> "雨"
        in 71..77 -> "雪"
        in 80..82 -> "にわか雨"
        85, 86 -> "にわか雪"
        in 95..99 -> "雷雨"
        else -> "天気不明"
    }

    private val JSON = Json { ignoreUnknownKeys = true }

    @Serializable
    private data class Forecast(val daily: Daily)

    /** Open-Meteo's own names; a value it cannot forecast is null. */
    @Suppress("PropertyName", "ConstructorParameterNaming")
    @Serializable
    private data class Daily(
        val time: List<String>,
        val weather_code: List<Int?> = emptyList(),
        val temperature_2m_max: List<Double?> = emptyList(),
        val temperature_2m_min: List<Double?> = emptyList(),
        val precipitation_probability_max: List<Double?> = emptyList(),
        val precipitation_sum: List<Double?> = emptyList(),
        val wind_gusts_10m_max: List<Double?> = emptyList(),
    )
}

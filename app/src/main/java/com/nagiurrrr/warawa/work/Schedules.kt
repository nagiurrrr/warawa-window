package com.nagiurrrr.warawa.work

import android.app.AlarmManager
import android.content.Context
import androidx.work.Constraints
import androidx.work.CoroutineWorker
import androidx.work.ExistingPeriodicWorkPolicy
import androidx.work.ExistingWorkPolicy
import androidx.work.NetworkType
import androidx.work.OneTimeWorkRequestBuilder
import androidx.work.PeriodicWorkRequestBuilder
import androidx.work.WorkManager
import androidx.work.WorkerParameters
import com.nagiurrrr.warawa.Warawa
import com.nagiurrrr.warawa.widget.WidgetActionReceiver
import com.nagiurrrr.warawa.widget.WidgetRenderer
import java.util.concurrent.TimeUnit

private const val TICK_WORK = "warawa-tick"
private const val ASK_WORK = "warawa-ask"
private const val FETCH_WORK = "warawa-fetch"
private val ONLINE = Constraints.Builder().setRequiredNetworkType(NetworkType.CONNECTED).build()

object Schedules {
    /** Wakes every 15 minutes: time-of-day moods, fresh topics from the feed. */
    fun ensurePeriodic(context: Context) {
        val request = PeriodicWorkRequestBuilder<TickWorker>(15, TimeUnit.MINUTES).build()
        WorkManager.getInstance(context).enqueueUniquePeriodicWork(TICK_WORK, ExistingPeriodicWorkPolicy.KEEP, request)
    }

    fun cancelPeriodic(context: Context) {
        WorkManager.getInstance(context).cancelUniqueWork(TICK_WORK)
        context.getSystemService(AlarmManager::class.java).cancel(tickIntent(context))
    }

    fun askForTopics(context: Context) {
        val request = OneTimeWorkRequestBuilder<AskWorker>().setConstraints(ONLINE).build()
        WorkManager.getInstance(context).enqueueUniqueWork(ASK_WORK, ExistingWorkPolicy.KEEP, request)
    }

    /** The run takes about a minute, and GitHub may serve a copy up to 5 minutes old. */
    fun fetchLater(context: Context) {
        val request = OneTimeWorkRequestBuilder<FetchWorker>()
            .setInitialDelay(7, TimeUnit.MINUTES).setConstraints(ONLINE).build()
        WorkManager.getInstance(context).enqueueUniqueWork(FETCH_WORK, ExistingWorkPolicy.REPLACE, request)
    }

    /** Not a wakeup alarm: while the phone sleeps it waits, and arrives when the phone is next used. */
    fun tickAt(context: Context, at: Long) {
        context.getSystemService(AlarmManager::class.java).set(AlarmManager.RTC, at, tickIntent(context))
    }

    private fun tickIntent(context: Context) = WidgetRenderer.broadcast(context, WidgetActionReceiver.ACTION_TICK, 11)

    /** Ends a temporary mood at [at]. Inexact: a few seconds late is fine. */
    fun alarmAt(context: Context, at: Long) {
        val alarms = context.getSystemService(AlarmManager::class.java)
        val intent = WidgetRenderer.broadcast(context, WidgetActionReceiver.ACTION_MOOD_END, 10)
        alarms.setAndAllowWhileIdle(AlarmManager.RTC_WAKEUP, at + 500, intent)
    }
}

class TickWorker(context: Context, params: WorkerParameters) : CoroutineWorker(context, params) {
    override suspend fun doWork(): Result {
        Warawa.tick(applicationContext)
        return Result.success()
    }
}

class AskWorker(context: Context, params: WorkerParameters) : CoroutineWorker(context, params) {
    override suspend fun doWork(): Result {
        Warawa.askForTopics(applicationContext)
        return Result.success()
    }
}

class FetchWorker(context: Context, params: WorkerParameters) : CoroutineWorker(context, params) {
    override suspend fun doWork(): Result {
        Warawa.fetchTopics(applicationContext)
        return Result.success()
    }
}

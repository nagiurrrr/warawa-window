package com.nagiurrrr.warawa.work

import android.app.AlarmManager
import android.content.Context
import androidx.work.CoroutineWorker
import androidx.work.ExistingPeriodicWorkPolicy
import androidx.work.PeriodicWorkRequestBuilder
import androidx.work.WorkManager
import androidx.work.WorkerParameters
import com.nagiurrrr.warawa.Warawa
import com.nagiurrrr.warawa.widget.WidgetActionReceiver
import com.nagiurrrr.warawa.widget.WidgetRenderer
import java.util.concurrent.TimeUnit

private const val TICK_WORK = "warawa-tick"

object Schedules {
    /** Wakes every 15 minutes: new topic when due, time-of-day moods, fresh topics from the feed. */
    fun ensurePeriodic(context: Context) {
        val request = PeriodicWorkRequestBuilder<TickWorker>(15, TimeUnit.MINUTES).build()
        WorkManager.getInstance(context).enqueueUniquePeriodicWork(TICK_WORK, ExistingPeriodicWorkPolicy.KEEP, request)
    }

    fun cancelPeriodic(context: Context) {
        WorkManager.getInstance(context).cancelUniqueWork(TICK_WORK)
    }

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

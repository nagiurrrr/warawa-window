package com.nagiurrrr.warawa.widget

import android.appwidget.AppWidgetManager
import android.appwidget.AppWidgetProvider
import android.content.Context
import android.os.Bundle
import com.nagiurrrr.warawa.Warawa
import com.nagiurrrr.warawa.work.Schedules
import kotlinx.coroutines.CoroutineScope
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.SupervisorJob
import kotlinx.coroutines.launch

class WarawaWidgetProvider : AppWidgetProvider() {

    override fun onEnabled(context: Context) {
        Schedules.ensurePeriodic(context)
    }

    override fun onUpdate(context: Context, manager: AppWidgetManager, appWidgetIds: IntArray) {
        Schedules.ensurePeriodic(context)
        launch(context) { Warawa.tick(it) }
    }

    /** Resized: the bubble is an image drawn for the exact size. */
    override fun onAppWidgetOptionsChanged(context: Context, manager: AppWidgetManager, appWidgetId: Int, newOptions: Bundle) {
        launch(context) { Warawa.refresh(it) }
    }

    private fun launch(context: Context, block: suspend (Context) -> Unit) {
        val pending = goAsync()
        val app = context.applicationContext
        scope.launch {
            try {
                block(app)
            } finally {
                pending.finish()
            }
        }
    }

    override fun onDisabled(context: Context) {
        Schedules.cancelPeriodic(context)
    }

    private companion object {
        val scope = CoroutineScope(SupervisorJob() + Dispatchers.Default)
    }
}

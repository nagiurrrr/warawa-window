package com.nagiurrrr.warawa.widget

import android.content.BroadcastReceiver
import android.content.Context
import android.content.Intent
import com.nagiurrrr.warawa.Warawa
import kotlinx.coroutines.CoroutineScope
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.SupervisorJob
import kotlinx.coroutines.launch

/** Taps on the widget and the alarms arrive here. */
class WidgetActionReceiver : BroadcastReceiver() {

    override fun onReceive(context: Context, intent: Intent) {
        val pending = goAsync()
        val app = context.applicationContext
        scope.launch {
            try {
                when (intent.action) {
                    ACTION_TALK -> Warawa.talk(app)
                    ACTION_REACT -> Warawa.react(app)
                    ACTION_TICK -> Warawa.tick(app)
                    ACTION_MOOD_END -> Warawa.onMoodEnd(app)
                }
            } finally {
                pending.finish()
            }
        }
    }

    companion object {
        const val ACTION_TALK = "com.nagiurrrr.warawa.TALK"
        const val ACTION_REACT = "com.nagiurrrr.warawa.REACT"
        const val ACTION_TICK = "com.nagiurrrr.warawa.TICK"
        const val ACTION_MOOD_END = "com.nagiurrrr.warawa.MOOD_END"

        private val scope = CoroutineScope(SupervisorJob() + Dispatchers.Default)
    }
}

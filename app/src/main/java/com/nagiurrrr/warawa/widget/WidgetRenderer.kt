package com.nagiurrrr.warawa.widget

import android.app.PendingIntent
import android.appwidget.AppWidgetManager
import android.content.ComponentName
import android.content.Context
import android.content.Intent
import android.util.SizeF
import android.widget.RemoteViews
import com.nagiurrrr.warawa.R
import com.nagiurrrr.warawa.data.AppAssets
import com.nagiurrrr.warawa.data.Scene
import com.nagiurrrr.warawa.data.Sky
import com.nagiurrrr.warawa.data.WarawaState
import com.nagiurrrr.warawa.data.resolveScene
import com.nagiurrrr.warawa.data.skyAt

/** Builds the widget's RemoteViews: one layout per size, flippers filled with the current mood's frames. */
object WidgetRenderer {

    fun updateAll(context: Context, state: WarawaState) {
        val manager = AppWidgetManager.getInstance(context)
        val ids = manager.getAppWidgetIds(ComponentName(context, WarawaWidgetProvider::class.java))
        if (ids.isEmpty()) return
        manager.updateAppWidget(ids, build(context, state))
    }

    fun build(context: Context, state: WarawaState): RemoteViews {
        val assets = AppAssets.get(context)
        val now = System.currentTimeMillis()
        val scene = resolveScene(state, assets.lines, now)
        val sky = skyAt(now)
        return RemoteViews(
            mapOf(
                SizeF(110f, 110f) to layout(context, R.layout.widget_small, scene, sky),
                SizeF(250f, 110f) to layout(context, R.layout.widget_wide, scene, sky),
                SizeF(110f, 250f) to layout(context, R.layout.widget_tall, scene, sky),
                SizeF(250f, 250f) to layout(context, R.layout.widget_tall, scene, sky),
            ),
        )
    }

    private fun layout(context: Context, layoutId: Int, scene: Scene, sky: Sky): RemoteViews {
        val assets = AppAssets.get(context)
        val frames = assets.frames(scene.mood)
        return RemoteViews(context.packageName, layoutId).apply {
            fill(context, this, R.id.face_flipper, frames.face, frames.faceIntervalMs)
            fill(context, this, R.id.tail_flipper, frames.tail, frames.tailIntervalMs)
            setInt(android.R.id.background, "setBackgroundResource", sky.background)
            setImageViewResource(R.id.scenery, sky.scenery)
            setTextViewText(R.id.bubble, scene.text)
            setOnClickPendingIntent(R.id.stage, broadcast(context, WidgetActionReceiver.ACTION_REACT, 1))
            setOnClickPendingIntent(R.id.bubble, broadcast(context, WidgetActionReceiver.ACTION_TALK, 2))
        }
    }

    private fun fill(context: Context, views: RemoteViews, flipperId: Int, names: List<String>, intervalMs: Int) {
        val assets = AppAssets.get(context)
        views.removeAllViews(flipperId)
        for (name in names) {
            val frame = RemoteViews(context.packageName, R.layout.widget_frame)
            frame.setImageViewResource(R.id.frame_image, assets.drawable(name))
            views.addView(flipperId, frame)
        }
        views.setInt(flipperId, "setFlipInterval", intervalMs)
    }

    fun broadcast(context: Context, action: String, requestCode: Int): PendingIntent = PendingIntent.getBroadcast(
        context,
        requestCode,
        Intent(context, WidgetActionReceiver::class.java).setAction(action),
        PendingIntent.FLAG_IMMUTABLE or PendingIntent.FLAG_UPDATE_CURRENT,
    )
}

package com.nagiurrrr.warawa.widget

import android.app.PendingIntent
import android.appwidget.AppWidgetManager
import android.content.ComponentName
import android.content.Context
import android.content.Intent
import android.util.SizeF
import android.view.View
import android.widget.RemoteViews
import com.nagiurrrr.warawa.R
import com.nagiurrrr.warawa.data.AppAssets
import com.nagiurrrr.warawa.data.Scene
import com.nagiurrrr.warawa.data.Sky
import com.nagiurrrr.warawa.data.WarawaState
import com.nagiurrrr.warawa.data.resolveScene
import com.nagiurrrr.warawa.data.skyAt
import com.nagiurrrr.warawa.topic.claudeChatIntent

/** Builds the widget's RemoteViews: one layout per size, the bubble as an image, flippers filled with the current mood's frames. */
object WidgetRenderer {

    fun updateAll(context: Context, state: WarawaState) {
        val manager = AppWidgetManager.getInstance(context)
        val ids = manager.getAppWidgetIds(ComponentName(context, WarawaWidgetProvider::class.java))
        for (id in ids) manager.updateAppWidget(id, build(context, state, sizes(manager, id)))
    }

    /** The exact sizes the launcher shows this widget at, e.g. one for portrait and one for landscape. */
    private fun sizes(manager: AppWidgetManager, id: Int): List<SizeF> {
        @Suppress("DEPRECATION")
        val sizes = manager.getAppWidgetOptions(id).getParcelableArrayList<SizeF>(AppWidgetManager.OPTION_APPWIDGET_SIZES)
        return if (sizes.isNullOrEmpty()) listOf(SizeF(250f, 110f)) else sizes
    }

    private fun build(context: Context, state: WarawaState, sizes: List<SizeF>): RemoteViews {
        val now = System.currentTimeMillis()
        val scene = resolveScene(state, AppAssets.get(context).lines, now)
        val sky = skyAt(now)
        // Only while the bubble shows the topic itself, not a line such as a flustered or sleepy one.
        val topic = scene.text.takeIf { it == state.current?.text }
        return RemoteViews(sizes.associateWith { layout(context, it, scene, sky, topic) })
    }

    private fun layout(context: Context, size: SizeF, scene: Scene, sky: Sky, topic: String?): RemoteViews {
        val label = topic?.let { context.getString(R.string.open_claude) }
        // The bubble sizes follow the margins and weights in the layout files.
        val (layoutId, bubble) = when {
            size.height >= 250 -> R.layout.widget_tall to
                BubbleImage.draw(context, scene.text, sky, size.width - 20, 112f, padY = 12f, tailLeft = false, label = label)
            size.width >= 250 -> R.layout.widget_wide to
                BubbleImage.draw(context, scene.text, sky, size.width / 2 - 5, size.height * 0.8f - 20, padY = 12f, tailLeft = true, label = label)
            else -> R.layout.widget_small to
                BubbleImage.draw(context, scene.text, sky, size.width - 16, 60f, padY = 6f, tailLeft = false)
        }
        val assets = AppAssets.get(context)
        val frames = assets.frames(scene.mood)
        return RemoteViews(context.packageName, layoutId).apply {
            fill(context, this, R.id.face_flipper, frames.face, frames.faceIntervalMs)
            fill(context, this, R.id.tail_flipper, frames.tail, frames.tailIntervalMs)
            setInt(android.R.id.background, "setBackgroundResource", sky.background)
            setImageViewResource(R.id.scenery, sky.scenery)
            setImageViewBitmap(R.id.bubble, bubble)
            setContentDescription(R.id.bubble, scene.text)
            setOnClickPendingIntent(R.id.stage, broadcast(context, WidgetActionReceiver.ACTION_REACT, 1))
            setOnClickPendingIntent(R.id.bubble, broadcast(context, WidgetActionReceiver.ACTION_TALK, 2))
            // widget_small has no room for this one.
            if (layoutId != R.layout.widget_small) {
                setViewVisibility(R.id.chat, if (topic != null) View.VISIBLE else View.GONE)
                if (topic != null) setOnClickPendingIntent(R.id.chat, openChat(context, topic))
            }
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

    private fun openChat(context: Context, topic: String): PendingIntent = PendingIntent.getActivity(
        context, 3, claudeChatIntent(topic), PendingIntent.FLAG_IMMUTABLE or PendingIntent.FLAG_UPDATE_CURRENT,
    )

    fun broadcast(context: Context, action: String, requestCode: Int): PendingIntent = PendingIntent.getBroadcast(
        context,
        requestCode,
        Intent(context, WidgetActionReceiver::class.java).setAction(action),
        PendingIntent.FLAG_IMMUTABLE or PendingIntent.FLAG_UPDATE_CURRENT,
    )
}

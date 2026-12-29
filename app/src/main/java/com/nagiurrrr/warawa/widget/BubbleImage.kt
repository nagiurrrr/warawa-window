package com.nagiurrrr.warawa.widget

import android.content.Context
import android.graphics.Bitmap
import android.graphics.Canvas
import android.graphics.Paint
import android.graphics.Path
import android.text.Layout
import android.text.StaticLayout
import android.text.TextPaint
import android.text.TextUtils
import android.util.TypedValue
import com.nagiurrrr.warawa.R
import com.nagiurrrr.warawa.data.Sky

/** Draws the speech bubble as one image: a widget's TextView cannot load a font bundled with the app. */
object BubbleImage {
    private const val TAIL = 8f
    private const val PAD_X = 10f

    /** Sizes are in dp and include the tail, which points left or up at わらわ. */
    fun draw(context: Context, text: String, sky: Sky, width: Float, height: Float, padY: Float, tailLeft: Boolean): Bitmap {
        val dp = context.resources.displayMetrics.density
        val w = (width * dp).toInt().coerceAtLeast(1)
        val h = (height * dp).toInt().coerceAtLeast(1)
        val bitmap = Bitmap.createBitmap(w, h, Bitmap.Config.ARGB_8888)
        val canvas = Canvas(bitmap)
        val paint = Paint(Paint.ANTI_ALIAS_FLAG)
        val tail = TAIL * dp
        val left = if (tailLeft) tail else 0f
        val top = if (tailLeft) 0f else tail

        val box = Path().apply { addRoundRect(left, top, w.toFloat(), h.toFloat(), 16 * dp, 16 * dp, Path.Direction.CW) }
        val point = if (tailLeft) triangle(tail, h / 2f - tail, 0f, h / 2f, tail, h / 2f + tail)
        else triangle(w / 2f - tail, tail, w / 2f, 0f, w / 2f + tail, tail)
        // One path, so the translucent color is not doubled where the two parts meet.
        box.op(point, Path.Op.UNION)
        paint.color = context.getColor(sky.bubble)
        canvas.drawPath(box, paint)

        // ▼: tap for the next topic.
        paint.color = context.getColor(R.color.next_mark)
        val right = w - 10 * dp
        val bottom = h - 6 * dp
        canvas.drawPath(triangle(right - 13 * dp, bottom - 10 * dp, right, bottom - 10 * dp, right - 6.5f * dp, bottom), paint)

        val textHeight = h - top - 2 * padY * dp
        val layout = fit(context, text, (w - left - 2 * PAD_X * dp).toInt().coerceAtLeast(1), textHeight)
        canvas.translate(left + PAD_X * dp, top + padY * dp + (textHeight - layout.height) / 2)
        layout.draw(canvas)
        return bitmap
    }

    /** A pill-shaped button in the same font and colors as the bubble. */
    fun button(context: Context, text: String, sky: Sky): Bitmap {
        val dp = context.resources.displayMetrics.density
        val bitmap = Bitmap.createBitmap((124 * dp).toInt(), (34 * dp).toInt(), Bitmap.Config.ARGB_8888)
        val canvas = Canvas(bitmap)
        val w = bitmap.width.toFloat()
        val h = bitmap.height.toFloat()
        val paint = Paint(Paint.ANTI_ALIAS_FLAG)
        paint.color = context.getColor(sky.bubble)
        canvas.drawRoundRect(0f, 0f, w, h, h / 2, h / 2, paint)
        paint.color = context.getColor(R.color.bubble_ink)
        paint.typeface = context.resources.getFont(R.font.zen_maru_gothic_medium)
        paint.textSize = 16 * dp
        paint.textAlign = Paint.Align.CENTER
        canvas.drawText(text, w / 2, h / 2 - (paint.ascent() + paint.descent()) / 2, paint)
        return bitmap
    }

    /** The largest text from 18sp down to 12sp that fits; if even 12sp is too long, it ends with "…". */
    private fun fit(context: Context, text: String, width: Int, height: Float): StaticLayout {
        val paint = TextPaint(Paint.ANTI_ALIAS_FLAG).apply {
            typeface = context.resources.getFont(R.font.zen_maru_gothic_medium)
            color = context.getColor(R.color.bubble_ink)
        }
        fun layout(maxLines: Int) = StaticLayout.Builder.obtain(text, 0, text.length, paint, width)
            .setAlignment(Layout.Alignment.ALIGN_NORMAL)
            .setIncludePad(false)
            .setMaxLines(maxLines)
            .setEllipsize(TextUtils.TruncateAt.END)
            .build()
        for (sp in 18 downTo 12) {
            paint.textSize = TypedValue.applyDimension(TypedValue.COMPLEX_UNIT_SP, sp.toFloat(), context.resources.displayMetrics)
            val whole = layout(Int.MAX_VALUE)
            if (whole.height <= height) return whole
        }
        return layout((height / paint.fontSpacing).toInt().coerceAtLeast(1))
    }

    private fun triangle(x1: Float, y1: Float, x2: Float, y2: Float, x3: Float, y3: Float) = Path().apply {
        moveTo(x1, y1)
        lineTo(x2, y2)
        lineTo(x3, y3)
        close()
    }
}

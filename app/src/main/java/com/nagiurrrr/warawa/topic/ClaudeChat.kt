package com.nagiurrrr.warawa.topic

import android.content.Intent
import android.net.Uri

/** Opens a new chat in the Claude app (or the browser without it) with [topic] typed in. */
fun claudeChatIntent(topic: String): Intent = Intent(
    Intent.ACTION_VIEW,
    Uri.parse("https://claude.ai/new").buildUpon()
        .appendQueryParameter("q", "「$topic」\n\nこの話について、もっと話したい。")
        .build(),
).addFlags(Intent.FLAG_ACTIVITY_NEW_TASK)

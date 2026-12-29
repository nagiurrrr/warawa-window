package com.nagiurrrr.warawa.data

import android.content.Context
import androidx.datastore.preferences.core.edit
import androidx.datastore.preferences.core.stringPreferencesKey
import androidx.datastore.preferences.preferencesDataStore
import kotlinx.coroutines.flow.Flow
import kotlinx.coroutines.flow.first
import kotlinx.coroutines.flow.map

private val Context.dataStore by preferencesDataStore(name = "warawa")
private val STATE = stringPreferencesKey("state")

/** Persists [WarawaState] as one JSON string in DataStore. */
object StateStore {
    fun flow(context: Context): Flow<WarawaState> =
        context.dataStore.data.map { prefs -> decode(prefs[STATE]) }

    suspend fun read(context: Context): WarawaState = flow(context).first()

    /** Applies [change] atomically and returns the new state. */
    suspend fun update(context: Context, change: (WarawaState) -> WarawaState): WarawaState {
        var result = WarawaState()
        context.dataStore.edit { prefs ->
            result = change(decode(prefs[STATE]))
            prefs[STATE] = AppAssets.json.encodeToString(WarawaState.serializer(), result)
        }
        return result
    }

    private fun decode(raw: String?): WarawaState =
        raw?.let { runCatching { AppAssets.json.decodeFromString(WarawaState.serializer(), it) }.getOrNull() }
            ?: WarawaState()
}

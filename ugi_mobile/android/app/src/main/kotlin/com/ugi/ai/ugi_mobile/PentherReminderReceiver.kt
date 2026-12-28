package com.ugi.ai.ugi_mobile

import android.app.AlarmManager
import android.app.Notification
import android.app.NotificationChannel
import android.app.NotificationManager
import android.app.PendingIntent
import android.content.BroadcastReceiver
import android.content.Context
import android.content.Intent
import android.os.Build
import org.json.JSONArray
import org.json.JSONObject

class PentherReminderReceiver : BroadcastReceiver() {

    companion object {
        private const val PREFS_NAME = "penther_reminders_prefs"
        private const val KEY_LIST = "scheduled_reminders"
        private const val CHANNEL_ID = "penther_reminders"
        const val EXTRA_ID = "reminder_id"
        const val EXTRA_TITLE = "reminder_title"
        const val EXTRA_MESSAGE = "reminder_message"

        fun schedule(context: Context, id: Int, triggerAtMillis: Long, title: String, message: String) {
            saveReminder(context, id, triggerAtMillis, title, message)
            scheduleAlarmOnly(context, id, triggerAtMillis, title, message)
        }

        private fun scheduleAlarmOnly(context: Context, id: Int, triggerAtMillis: Long, title: String, message: String) {
            val am = context.getSystemService(Context.ALARM_SERVICE) as AlarmManager
            val intent = Intent(context, PentherReminderReceiver::class.java).apply {
                putExtra(EXTRA_ID, id)
                putExtra(EXTRA_TITLE, title)
                putExtra(EXTRA_MESSAGE, message)
            }
            val pi = PendingIntent.getBroadcast(
                context,
                id,
                intent,
                PendingIntent.FLAG_UPDATE_CURRENT or PendingIntent.FLAG_IMMUTABLE
            )
            if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.M) {
                am.setAndAllowWhileIdle(AlarmManager.RTC_WAKEUP, triggerAtMillis, pi)
            } else {
                am.set(AlarmManager.RTC_WAKEUP, triggerAtMillis, pi)
            }
        }

        private fun saveReminder(context: Context, id: Int, triggerAtMillis: Long, title: String, message: String) {
            val prefs = context.getSharedPreferences(PREFS_NAME, Context.MODE_PRIVATE)
            val arr = JSONArray(prefs.getString(KEY_LIST, "[]") ?: "[]")
            val obj = JSONObject().apply {
                put("id", id)
                put("triggerAt", triggerAtMillis)
                put("title", title)
                put("message", message)
            }
            arr.put(obj)
            prefs.edit().putString(KEY_LIST, arr.toString()).apply()
        }

        private fun removeReminder(context: Context, id: Int) {
            val prefs = context.getSharedPreferences(PREFS_NAME, Context.MODE_PRIVATE)
            val arr = JSONArray(prefs.getString(KEY_LIST, "[]") ?: "[]")
            val next = JSONArray()
            for (i in 0 until arr.length()) {
                val obj = arr.optJSONObject(i) ?: continue
                if (obj.optInt("id", -1) != id) next.put(obj)
            }
            prefs.edit().putString(KEY_LIST, next.toString()).apply()
        }
    }

    override fun onReceive(context: Context, intent: Intent?) {
        if (intent == null) return

        if (intent.action == Intent.ACTION_BOOT_COMPLETED) {
            val prefs = context.getSharedPreferences(PREFS_NAME, Context.MODE_PRIVATE)
            val arr = JSONArray(prefs.getString(KEY_LIST, "[]") ?: "[]")
            val now = System.currentTimeMillis()
            val remaining = JSONArray()
            for (i in 0 until arr.length()) {
                val obj = arr.optJSONObject(i) ?: continue
                val triggerAt = obj.optLong("triggerAt", 0L)
                if (triggerAt > now) {
                    scheduleAlarmOnly(
                        context,
                        obj.optInt("id"),
                        triggerAt,
                        obj.optString("title", "PENTHER Reminder"),
                        obj.optString("message", "")
                    )
                    remaining.put(obj)
                }
            }
            prefs.edit().putString(KEY_LIST, remaining.toString()).apply()
            return
        }

        val id = intent.getIntExtra(EXTRA_ID, (System.currentTimeMillis() / 1000).toInt())
        val title = intent.getStringExtra(EXTRA_TITLE) ?: "PENTHER રિમાઇન્ડર"
        val message = intent.getStringExtra(EXTRA_MESSAGE) ?: ""
        removeReminder(context, id)

        val nm = context.getSystemService(Context.NOTIFICATION_SERVICE) as NotificationManager
        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.O) {
            val channel = NotificationChannel(
                CHANNEL_ID,
                "PENTHER Reminders",
                NotificationManager.IMPORTANCE_HIGH
            )
            nm.createNotificationChannel(channel)
        }

        val openIntent = Intent(context, MainActivity::class.java).apply {
            addFlags(Intent.FLAG_ACTIVITY_NEW_TASK or Intent.FLAG_ACTIVITY_SINGLE_TOP)
        }
        val pi = PendingIntent.getActivity(
            context,
            id,
            openIntent,
            PendingIntent.FLAG_UPDATE_CURRENT or PendingIntent.FLAG_IMMUTABLE
        )

        val builder = if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.O) {
            Notification.Builder(context, CHANNEL_ID)
        } else {
            @Suppress("DEPRECATION")
            Notification.Builder(context)
        }

        val notif = builder
            .setContentTitle(title)
            .setContentText(message)
            .setSmallIcon(R.mipmap.ic_launcher)
            .setContentIntent(pi)
            .setAutoCancel(true)
            .build()

        nm.notify(id, notif)
    }
}

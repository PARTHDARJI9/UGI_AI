package com.ugi.ai.ugi_mobile

import android.app.Notification
import android.content.ComponentName
import android.content.Context
import android.provider.Settings
import android.service.notification.NotificationListenerService
import android.service.notification.StatusBarNotification
import java.util.Collections

class PentherNotificationListener : NotificationListenerService() {

    data class CapturedNotification(
        val packageName: String,
        val appName: String,
        val sender: String,
        val text: String,
        val timestamp: Long
    )

    companion object {
        private val recentList: MutableList<CapturedNotification> =
            Collections.synchronizedList(mutableListOf())

        fun hasAccess(context: Context): Boolean {
            val flat = Settings.Secure.getString(
                context.contentResolver,
                "enabled_notification_listeners"
            ) ?: return false
            val cn = ComponentName(context, PentherNotificationListener::class.java)
            return flat.contains(cn.flattenToString()) || flat.contains(context.packageName)
        }

        fun getRecent(appFilter: String? = null, limit: Int = 5): List<Map<String, Any>> {
            synchronized(recentList) {
                val filtered = if (appFilter.isNullOrBlank()) {
                    recentList
                } else {
                    val f = appFilter.lowercase()
                    recentList.filter {
                        it.packageName.lowercase().contains(f) ||
                            it.appName.lowercase().contains(f)
                    }
                }
                return filtered.take(limit).map {
                    mapOf(
                        "packageName" to it.packageName,
                        "appName" to it.appName,
                        "sender" to it.sender,
                        "text" to it.text,
                        "timestamp" to it.timestamp
                    )
                }
            }
        }
    }

    override fun onNotificationPosted(sbn: StatusBarNotification?) {
        if (sbn == null) return
        val pkg = sbn.packageName ?: return
        if (pkg == packageName || pkg == "android" || pkg == "com.android.systemui") return

        val extras = sbn.notification?.extras ?: return
        // Skip ongoing/group-summary notifications
        if ((sbn.notification.flags and Notification.FLAG_GROUP_SUMMARY) != 0) return

        val title = extras.getCharSequence(Notification.EXTRA_TITLE)?.toString()?.trim() ?: ""
        val bigText = extras.getCharSequence(Notification.EXTRA_BIG_TEXT)?.toString()?.trim()
        val normalText = extras.getCharSequence(Notification.EXTRA_TEXT)?.toString()?.trim()
        val text = (if (!bigText.isNullOrEmpty()) bigText else normalText) ?: ""

        if (title.isEmpty() && text.isEmpty()) return
        // Ignore generic WhatsApp summary like "Checking for new messages"
        if (pkg.contains("whatsapp") && text.contains("Checking for new messages", ignoreCase = true)) {
            return
        }

        val appName = try {
            val ai = packageManager.getApplicationInfo(pkg, 0)
            packageManager.getApplicationLabel(ai).toString()
        } catch (_: Exception) {
            pkg
        }

        val item = CapturedNotification(
            packageName = pkg,
            appName = appName,
            sender = title.ifEmpty { appName },
            text = text,
            timestamp = sbn.postTime
        )

        synchronized(recentList) {
            // Avoid exact duplicate consecutive entries
            recentList.removeAll {
                it.packageName == item.packageName &&
                    it.sender == item.sender &&
                    it.text == item.text
            }
            recentList.add(0, item)
            if (recentList.size > 30) {
                recentList.removeAt(recentList.lastIndex)
            }
        }
    }
}

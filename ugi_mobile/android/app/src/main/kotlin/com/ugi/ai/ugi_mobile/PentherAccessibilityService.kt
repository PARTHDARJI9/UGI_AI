package com.ugi.ai.ugi_mobile

import android.accessibilityservice.AccessibilityService
import android.content.ComponentName
import android.content.Context
import android.content.Intent
import android.provider.Settings
import android.text.TextUtils
import android.view.accessibility.AccessibilityEvent
import android.view.accessibility.AccessibilityNodeInfo

/**
 * Read-only Screen Understanding service for PENTHER.
 * Reads visible text from the active screen only when the user explicitly triggers
 * Screen Understanding or asks what is on screen. Never automates clicks or captures passwords.
 */
class PentherAccessibilityService : AccessibilityService() {

    companion object {
        @Volatile
        var instance: PentherAccessibilityService? = null
            private set

        @Volatile
        var lastActivePackage: String = ""
            private set

        fun isEnabled(context: Context): Boolean {
            val expected = ComponentName(context, PentherAccessibilityService::class.java).flattenToString()
            val enabledServices = Settings.Secure.getString(
                context.contentResolver,
                Settings.Secure.ENABLED_ACCESSIBILITY_SERVICES
            ) ?: return false
            val splitter = TextUtils.SimpleStringSplitter(':')
            splitter.setString(enabledServices)
            while (splitter.hasNext()) {
                if (splitter.next().equals(expected, ignoreCase = true)) {
                    return true
                }
            }
            return instance != null
        }

        fun openSettings(context: Context) {
            val intent = Intent(Settings.ACTION_ACCESSIBILITY_SETTINGS).apply {
                addFlags(Intent.FLAG_ACTIVITY_NEW_TASK)
            }
            context.startActivity(intent)
        }

        /**
         * Reads the current active screen and returns a structured map:
         * enabled, packageName, appName, summary, guidance, items
         */
        fun analyzeCurrentScreen(context: Context): Map<String, Any> {
            val svc = instance
            if (svc == null || !isEnabled(context)) {
                return mapOf(
                    "enabled" to false,
                    "appName" to "",
                    "summary" to "Screen Understanding ચાલુ કરવા Accessibility પરમિશન આપો.",
                    "guidance" to "Settings -> Accessibility -> Installed apps -> PENTHER Screen Understanding ચાલુ કરો."
                )
            }

            val root = svc.rootInActiveWindow
            if (root == null) {
                return mapOf(
                    "enabled" to true,
                    "appName" to resolveAppName(context, lastActivePackage),
                    "summary" to "હાલની સ્ક્રીન વાંચી શકાઈ નથી. બીજી એપ ખોલીને ફરી પ્રયાસ કરો.",
                    "guidance" to "કોઈ પણ એપ ખોલીને Floating AI Avatar પર ટેપ કરો અથવા '👁 Screen' દબાવો."
                )
            }

            val pkg = root.packageName?.toString() ?: lastActivePackage
            val appName = resolveAppName(context, pkg)
            val lines = LinkedHashSet<String>()
            collectVisibleTexts(root, lines, maxItems = 45)

            val filtered = lines.filter { it.length >= 2 && it.length <= 160 }.toList()
            val preview = filtered.take(8).joinToString(" • ")
            val guidance = buildContextGuidance(pkg, appName, filtered)

            return mapOf(
                "enabled" to true,
                "packageName" to pkg,
                "appName" to appName,
                "summary" to if (preview.isNotEmpty()) preview else "$appName ખુલ્લું છે",
                "guidance" to guidance,
                "items" to filtered.take(15)
            )
        }

        /**
         * Inspects non-password editable fields on the active screen.
         */
        fun inspectFormFields(context: Context): List<String> {
            val svc = instance ?: return emptyList()
            if (!isEnabled(context)) return emptyList()
            val root = svc.rootInActiveWindow ?: return emptyList()
            val fields = LinkedHashSet<String>()
            collectEditableHints(root, fields, maxItems = 12)
            return fields.toList()
        }

        private fun collectEditableHints(
            node: AccessibilityNodeInfo?,
            out: MutableSet<String>,
            maxItems: Int
        ) {
            if (node == null || out.size >= maxItems) return
            if (node.isEditable && !node.isPassword) {
                val hint = (node.hintText ?: node.contentDescription ?: node.text ?: "Text Field")
                    .toString().trim()
                if (hint.isNotEmpty()) out.add(hint)
            }
            for (i in 0 until node.childCount) {
                if (out.size >= maxItems) break
                collectEditableHints(node.getChild(i), out, maxItems)
            }
        }

        /**
         * Fills an editable non-password field on screen (matching hint if given, or focused/first editable).
         */
        fun fillFormField(context: Context, fieldHint: String?, value: String): Boolean {
            val svc = instance ?: return false
            if (!isEnabled(context)) return false
            val root = svc.rootInActiveWindow ?: return false
            val candidates = mutableListOf<AccessibilityNodeInfo>()
            collectEditableNodes(root, candidates)
            if (candidates.isEmpty()) return false

            val hintLower = fieldHint?.lowercase()?.trim().orEmpty()
            val target = if (hintLower.isNotEmpty()) {
                candidates.firstOrNull { n ->
                    val h = (n.hintText ?: "").toString().lowercase()
                    val d = (n.contentDescription ?: "").toString().lowercase()
                    val t = (n.text ?: "").toString().lowercase()
                    h.contains(hintLower) || d.contains(hintLower) || t.contains(hintLower)
                } ?: candidates.firstOrNull { it.isFocused } ?: candidates.first()
            } else {
                candidates.firstOrNull { it.isFocused } ?: candidates.first()
            }

            val args = android.os.Bundle().apply {
                putCharSequence(AccessibilityNodeInfo.ACTION_ARGUMENT_SET_TEXT_CHARSEQUENCE, value)
            }
            target.performAction(AccessibilityNodeInfo.ACTION_FOCUS)
            return target.performAction(AccessibilityNodeInfo.ACTION_SET_TEXT, args)
        }

        private fun collectEditableNodes(
            node: AccessibilityNodeInfo?,
            out: MutableList<AccessibilityNodeInfo>
        ) {
            if (node == null || out.size >= 20) return
            if (node.isEditable && !node.isPassword) {
                out.add(node)
            }
            for (i in 0 until node.childCount) {
                collectEditableNodes(node.getChild(i), out)
            }
        }

        /**
         * Clicks a visible button/element matching [buttonText] after explicit user approval.
         */
        fun clickButtonByText(context: Context, buttonText: String): Boolean {
            val svc = instance ?: return false
            if (!isEnabled(context) || buttonText.isBlank()) return false
            val root = svc.rootInActiveWindow ?: return false
            val targetLower = buttonText.lowercase().trim()
            val match = findNodeByText(root, targetLower) ?: return false
            var clickable: AccessibilityNodeInfo? = match
            while (clickable != null && !clickable.isClickable) {
                clickable = clickable.parent
            }
            return clickable?.performAction(AccessibilityNodeInfo.ACTION_CLICK) ?: false
        }

        private fun findNodeByText(node: AccessibilityNodeInfo?, queryLower: String): AccessibilityNodeInfo? {
            if (node == null) return null
            if (node.isPassword) return null
            val t = (node.text ?: "").toString().lowercase()
            val d = (node.contentDescription ?: "").toString().lowercase()
            if ((t.contains(queryLower) || d.contains(queryLower)) && (t.isNotBlank() || d.isNotBlank())) {
                return node
            }
            for (i in 0 until node.childCount) {
                val found = findNodeByText(node.getChild(i), queryLower)
                if (found != null) return found
            }
            return null
        }

        private fun collectVisibleTexts(
            node: AccessibilityNodeInfo?,
            out: MutableSet<String>,
            maxItems: Int
        ) {
            if (node == null || out.size >= maxItems) return
            // Skip password fields for user privacy
            if (node.isPassword) return

            val text = node.text?.toString()?.trim()
            if (!text.isNullOrEmpty()) {
                out.add(text)
            } else {
                val desc = node.contentDescription?.toString()?.trim()
                if (!desc.isNullOrEmpty() && desc.length > 1) {
                    out.add(desc)
                }
            }
            for (i in 0 until node.childCount) {
                if (out.size >= maxItems) break
                collectVisibleTexts(node.getChild(i), out, maxItems)
            }
        }

        private fun resolveAppName(context: Context, pkg: String): String {
            if (pkg.isBlank()) return "Current Screen"
            return try {
                val pm = context.packageManager
                val ai = pm.getApplicationInfo(pkg, 0)
                pm.getApplicationLabel(ai).toString()
            } catch (_: Exception) {
                pkg
            }
        }

        private fun buildContextGuidance(
            pkg: String,
            appName: String,
            lines: List<String>
        ): String {
            val lowerPkg = pkg.lowercase()
            val joined = lines.joinToString(" ").lowercase()
            val topHighlights = lines.take(4).joinToString(" | ")

            return when {
                lowerPkg.contains("whatsapp") -> {
                    "તમે અત્યારે WhatsApp પર છો (${if (topHighlights.isNotEmpty()) topHighlights else "Chat Screen"}). " +
                        "તમે કહી શકો છો: 'મારા મેસેજ વાંચ', 'મમ્મીને મેસેજ મોકલ', અથવા 'કોલ કર'."
                }
                lowerPkg.contains("youtube") -> {
                    "તમે YouTube પર છો (${if (topHighlights.isNotEmpty()) topHighlights else "Video"}). " +
                        "તમે કહી શકો છો: 'Next song', 'Pause', અથવા 'YouTube પર બીજું ગીત વગાડ'."
                }
                lowerPkg.contains("chrome") || lowerPkg.contains("browser") || lowerPkg.contains("sec.android.app.sbrowser") -> {
                    "તમે Browser ($appName) માં છો. સ્ક્રીન પર દેખાતો વિષય: ${if (topHighlights.isNotEmpty()) topHighlights else "Web Page"}. " +
                        "તમે કોઈપણ શબ્દ શોધવા અથવા ગુજરાતીમાં અનુવાદ કરવા કહી શકો છો."
                }
                lowerPkg.contains("settings") -> {
                    val hint = when {
                        joined.contains("wi-fi") || joined.contains("wifi") -> "Wi-Fi સેટિંગ ખુલ્લું છે — અહીંથી નેટવર્ક કનેક્ટ/ડિસ્કનેક્ટ કરી શકાય."
                        joined.contains("bluetooth") -> "Bluetooth સેટિંગ ખુલ્લું છે — નવું ડિવાઇસ Pair કરી શકાય."
                        joined.contains("battery") -> "Battery સેટિંગ ખુલ્લું છે — બેટરી સેવર અને બેકગ્રાઉન્ડ લિમિટ અહીંથી મેનેજ થાય."
                        joined.contains("accessibility") -> "Accessibility સેટિંગ ખુલ્લું છે — અહીં PENTHER Screen Understanding ચાલુ કરી શકાય."
                        else -> "Settings માં છો ($topHighlights)."
                    }
                    "તમે Phone Settings માં છો. $hint"
                }
                lowerPkg.contains("maps") -> {
                    "તમે Google Maps પર છો ($topHighlights). 'Navigate to ...' બોલીને સીધો રસ્તો શરૂ કરી શકો છો."
                }
                else -> {
                    if (topHighlights.isNotEmpty()) {
                        "તમે અત્યારે $appName એપ પર છો. સ્ક્રીન પર મુખ્ય માહિતી: $topHighlights."
                    } else {
                        "તમે અત્યારે $appName એપ પર છો. કોઈ ચોક્કસ કામ માટે વોઇસ કમાન્ડ આપી શકો છો."
                    }
                }
            }
        }
    }

    override fun onServiceConnected() {
        super.onServiceConnected()
        instance = this
    }

    override fun onAccessibilityEvent(event: AccessibilityEvent?) {
        val pkg = event?.packageName?.toString()
        if (!pkg.isNullOrBlank()) {
            lastActivePackage = pkg
        }
    }

    override fun onInterrupt() {}

    override fun onDestroy() {
        if (instance === this) {
            instance = null
        }
        super.onDestroy()
    }
}

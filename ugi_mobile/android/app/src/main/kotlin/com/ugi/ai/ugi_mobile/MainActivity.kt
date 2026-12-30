package com.ugi.ai.ugi_mobile

import android.Manifest
import android.app.Activity
import android.app.SearchManager
import android.content.Context
import android.content.Intent
import android.content.pm.PackageManager
import android.database.Cursor
import android.graphics.BitmapFactory
import android.hardware.Sensor
import android.hardware.SensorEvent
import android.hardware.SensorEventListener
import android.hardware.SensorManager
import android.hardware.camera2.CameraManager
import android.location.Geocoder
import android.location.Location
import android.location.LocationManager
import android.media.AudioManager
import android.net.Uri
import android.os.Build
import android.os.Bundle
import android.provider.AlarmClock
import android.provider.ContactsContract
import android.provider.MediaStore
import android.provider.Settings
import android.content.pm.ApplicationInfo
import android.security.keystore.KeyGenParameterSpec
import android.security.keystore.KeyProperties
import android.util.Base64
import android.view.KeyEvent
import android.view.WindowManager
import androidx.core.content.ContextCompat
import androidx.core.content.FileProvider
import java.security.KeyStore
import javax.crypto.Cipher
import javax.crypto.KeyGenerator
import javax.crypto.SecretKey
import javax.crypto.spec.GCMParameterSpec
import io.flutter.embedding.android.FlutterActivity
import io.flutter.embedding.engine.FlutterEngine
import io.flutter.plugin.common.EventChannel
import io.flutter.plugin.common.MethodChannel
import java.io.File
import java.io.FileOutputStream
import java.util.Locale
import kotlin.math.sqrt

class MainActivity : FlutterActivity(), SensorEventListener {
    private val islandChannelName = "com.ugi.ai.ugi_mobile/dynamic_island"
    private val deviceChannelName = "com.ugi.ai.ugi_mobile/device_control"
    private val shakeChannelName = "com.ugi.ai.ugi_mobile/shake_events"

    private var sensorManager: SensorManager? = null
    private var accelerometer: Sensor? = null
    private var shakeEventSink: EventChannel.EventSink? = null
    private var shakeEnabled = true
    private var lastShakeTimestamp = 0L
    private var lastHitTimestamp = 0L
    private var shakeHitCount = 0

    private var pendingImageResult: MethodChannel.Result? = null
    private var pendingCameraFile: File? = null

    companion object {
        private const val REQ_CAPTURE_IMAGE = 9001
        private const val REQ_PICK_IMAGE = 9002
    }

    private var islandChannel: MethodChannel? = null
    private var pendingAssistWake = false
    private val bgCommandReceiver = object : android.content.BroadcastReceiver() {
        override fun onReceive(context: Context?, intent: Intent?) {
            val cmd = intent?.getStringExtra(DynamicIslandService.EXTRA_COMMAND_TEXT)?.trim() ?: return
            if (cmd.isNotEmpty()) {
                islandChannel?.invokeMethod("onBackgroundCommand", cmd)
            }
        }
    }

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        window.addFlags(WindowManager.LayoutParams.FLAG_SECURE)
        sensorManager = getSystemService(Context.SENSOR_SERVICE) as? SensorManager
        accelerometer = sensorManager?.getDefaultSensor(Sensor.TYPE_ACCELEROMETER)
        val filter = android.content.IntentFilter(DynamicIslandService.ACTION_EXEC_COMMAND)
        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.TIRAMISU) {
            registerReceiver(bgCommandReceiver, filter, Context.RECEIVER_NOT_EXPORTED)
        } else {
            registerReceiver(bgCommandReceiver, filter)
        }
        if (intent?.action == Intent.ACTION_ASSIST ||
            intent?.getBooleanExtra(DynamicIslandService.EXTRA_WAKE_TRIGGERED, false) == true
        ) {
            pendingAssistWake = true
        }
    }

    override fun onDestroy() {
        try {
            unregisterReceiver(bgCommandReceiver)
        } catch (_: Exception) {}
        super.onDestroy()
    }

    override fun onNewIntent(intent: Intent) {
        super.onNewIntent(intent)
        setIntent(intent)
        if (intent.action == Intent.ACTION_ASSIST ||
            intent.getBooleanExtra(DynamicIslandService.EXTRA_WAKE_TRIGGERED, false)
        ) {
            intent.removeExtra(DynamicIslandService.EXTRA_WAKE_TRIGGERED)
            islandChannel?.invokeMethod("onWakeTriggered", null)
        }
    }

    override fun onResume() {
        super.onResume()
        if (shakeEnabled && accelerometer != null) {
            sensorManager?.registerListener(this, accelerometer, SensorManager.SENSOR_DELAY_UI)
        }
    }

    override fun onPause() {
        super.onPause()
        sensorManager?.unregisterListener(this)
    }

    override fun configureFlutterEngine(flutterEngine: FlutterEngine) {
        super.configureFlutterEngine(flutterEngine)

        // 1. Dynamic Island Channel
        val ic = MethodChannel(flutterEngine.dartExecutor.binaryMessenger, islandChannelName)
        islandChannel = ic
        ic.setMethodCallHandler { call, result ->
                when (call.method) {
                    "consumePendingWake" -> {
                        val v = pendingAssistWake
                        pendingAssistWake = false
                        result.success(v)
                    }
                    "hasOverlayPermission" -> result.success(Settings.canDrawOverlays(this))
                    "requestOverlayPermission" -> {
                        if (!Settings.canDrawOverlays(this)) {
                            val intent = Intent(
                                Settings.ACTION_MANAGE_OVERLAY_PERMISSION,
                                Uri.parse("package:$packageName")
                            )
                            startActivity(intent)
                        }
                        result.success(true)
                    }
                    "showIsland" -> {
                        val status = call.argument<String>("status") ?: "Ready"
                        val subtitle = call.argument<String>("subtitle") ?: ""
                        val mode = call.argument<String>("mode") ?: "idle"
                        if (Settings.canDrawOverlays(this)) {
                            val intent = Intent(this, DynamicIslandService::class.java).apply {
                                action = DynamicIslandService.ACTION_SHOW
                                putExtra(DynamicIslandService.EXTRA_STATUS, status)
                                putExtra(DynamicIslandService.EXTRA_SUBTITLE, subtitle)
                                putExtra(DynamicIslandService.EXTRA_MODE, mode)
                            }
                            if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.O) {
                                startForegroundService(intent)
                            } else {
                                startService(intent)
                            }
                            result.success(true)
                        } else {
                            result.success(false)
                        }
                    }
                    "hideIsland" -> {
                        val intent = Intent(this, DynamicIslandService::class.java).apply {
                            action = DynamicIslandService.ACTION_HIDE
                        }
                        startService(intent)
                        result.success(true)
                    }
                    "showFloatingAvatar" -> {
                        if (Settings.canDrawOverlays(this)) {
                            val intent = Intent(this, DynamicIslandService::class.java).apply {
                                action = DynamicIslandService.ACTION_SHOW_FLOATING_AVATAR
                            }
                            if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.O) {
                                startForegroundService(intent)
                            } else {
                                startService(intent)
                            }
                            result.success(true)
                        } else {
                            result.success(false)
                        }
                    }
                    "hideFloatingAvatar" -> {
                        val intent = Intent(this, DynamicIslandService::class.java).apply {
                            action = DynamicIslandService.ACTION_HIDE_FLOATING_AVATAR
                        }
                        startService(intent)
                        result.success(true)
                    }
                    "isScreenReaderEnabled" -> {
                        result.success(PentherAccessibilityService.isEnabled(this))
                    }
                    "openScreenReaderSettings" -> {
                        PentherAccessibilityService.openSettings(this)
                        result.success(true)
                    }
                    "getCurrentScreenContext" -> {
                        result.success(PentherAccessibilityService.analyzeCurrentScreen(this))
                    }
                    "inspectFormFields" -> {
                        result.success(PentherAccessibilityService.inspectFormFields(this))
                    }
                    "fillFormField" -> {
                        val hint = call.argument<String>("fieldHint")
                        val value = call.argument<String>("value") ?: ""
                        result.success(PentherAccessibilityService.fillFormField(this, hint, value))
                    }
                    "clickScreenButton" -> {
                        val btn = call.argument<String>("buttonText") ?: ""
                        result.success(PentherAccessibilityService.clickButtonByText(this, btn))
                    }
                    "showSmartNotification" -> {
                        val title = call.argument<String>("title") ?: "PENTHER AI"
                        val message = call.argument<String>("message") ?: ""
                        if (Settings.canDrawOverlays(this) && message.isNotBlank()) {
                            val intent = Intent(this, DynamicIslandService::class.java).apply {
                                action = DynamicIslandService.ACTION_SMART_NOTIFY
                                putExtra(DynamicIslandService.EXTRA_TITLE, title)
                                putExtra(DynamicIslandService.EXTRA_MESSAGE, message)
                            }
                            startService(intent)
                            result.success(true)
                        } else {
                            result.success(false)
                        }
                    }
                    "prepareBackgroundWake" -> {
                        val intent = Intent(this, DynamicIslandService::class.java).apply {
                            action = DynamicIslandService.ACTION_PREPARE_WAKE
                        }
                        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.O) {
                            startForegroundService(intent)
                        } else {
                            startService(intent)
                        }
                        result.success(true)
                    }
                    "startBackgroundWake" -> {
                        val intent = Intent(this, DynamicIslandService::class.java).apply {
                            action = DynamicIslandService.ACTION_START_WAKE
                        }
                        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.O) {
                            startForegroundService(intent)
                        } else {
                            startService(intent)
                        }
                        result.success(true)
                    }
                    "stopBackgroundWake" -> {
                        val intent = Intent(this, DynamicIslandService::class.java).apply {
                            action = DynamicIslandService.ACTION_STOP_WAKE
                        }
                        startService(intent)
                        result.success(true)
                    }
                    "powerOffApp" -> {
                        val keepWake = call.argument<Boolean>("keepWake") ?: false
                        val intent = Intent(this, DynamicIslandService::class.java).apply {
                            action = if (keepWake) {
                                DynamicIslandService.ACTION_START_WAKE
                            } else {
                                DynamicIslandService.ACTION_STOP
                            }
                        }
                        if (keepWake) {
                            if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.O) {
                                startForegroundService(intent)
                            } else {
                                startService(intent)
                            }
                            // Hide UI while keeping FGS microphone eligibility alive on Android 14/15
                            moveTaskToBack(true)
                        } else {
                            startService(intent)
                            finishAndRemoveTask()
                        }
                        result.success(true)
                    }
                    else -> result.notImplemented()
                }
            }

        // 2. Device Control Channel (Flashlight, Volume, Brightness, Apps, Calls, Alarms, Vision)
        MethodChannel(flutterEngine.dartExecutor.binaryMessenger, deviceChannelName)
            .setMethodCallHandler { call, result ->
                when (call.method) {
                    "toggleFlashlight" -> {
                        val on = call.argument<Boolean>("on") ?: true
                        result.success(setTorch(on))
                    }
                    "setRingerMode" -> {
                        val mode = call.argument<String>("mode") ?: "normal"
                        result.success(applyRingerMode(mode))
                    }
                    "setVolume" -> {
                        val percent = (call.argument<Int>("percent") ?: 50).coerceIn(0, 100)
                        result.success(applyVolume(percent))
                    }
                    "setBrightness" -> {
                        val value = (call.argument<Double>("value") ?: 0.5).coerceIn(0.05, 1.0)
                        runOnUiThread {
                            val lp = window.attributes
                            lp.screenBrightness = value.toFloat()
                            window.attributes = lp
                        }
                        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.M && Settings.System.canWrite(this)) {
                            try {
                                Settings.System.putInt(
                                    contentResolver,
                                    Settings.System.SCREEN_BRIGHTNESS_MODE,
                                    Settings.System.SCREEN_BRIGHTNESS_MODE_MANUAL
                                )
                                Settings.System.putInt(
                                    contentResolver,
                                    Settings.System.SCREEN_BRIGHTNESS,
                                    (value * 255).toInt().coerceIn(10, 255)
                                )
                            } catch (_: Exception) {}
                        }
                        result.success(true)
                    }
                    "openApp" -> {
                        val query = call.argument<String>("query") ?: ""
                        result.success(launchAppByQuery(query))
                    }
                    "openSystemPanel" -> {
                        val panel = call.argument<String>("panel") ?: "wifi"
                        result.success(openSettingsPanel(panel))
                    }
                    "makeCall" -> {
                        val target = call.argument<String>("target") ?: ""
                        result.success(dialTarget(target))
                    }
                    "openWhatsApp" -> {
                        val target = call.argument<String>("target") ?: ""
                        val message = call.argument<String>("message") ?: ""
                        result.success(launchWhatsApp(target, message))
                    }
                    "setAlarm" -> {
                        val hour = call.argument<Int>("hour") ?: 7
                        val minute = call.argument<Int>("minute") ?: 0
                        val label = call.argument<String>("label") ?: "PENTHER Alarm"
                        result.success(createSystemAlarm(hour, minute, label))
                    }
                    "setTimer" -> {
                        val seconds = call.argument<Int>("seconds") ?: 60
                        val label = call.argument<String>("label") ?: "PENTHER Timer"
                        result.success(createSystemTimer(seconds, label))
                    }
                    "setShakeEnabled" -> {
                        shakeEnabled = call.argument<Boolean>("enabled") ?: true
                        if (shakeEnabled && accelerometer != null) {
                            sensorManager?.registerListener(this, accelerometer, SensorManager.SENSOR_DELAY_UI)
                        } else {
                            sensorManager?.unregisterListener(this)
                        }
                        result.success(true)
                    }
                    "captureOrPickImage" -> {
                        val fromCamera = call.argument<Boolean>("fromCamera") ?: false
                        if (pendingImageResult != null) {
                            result.error("BUSY", "Another image picker is active", null)
                            return@setMethodCallHandler
                        }
                        pendingImageResult = result
                        if (fromCamera) {
                            launchCameraCapture()
                        } else {
                            launchGalleryPick()
                        }
                    }
                    "hasNotificationAccess" -> {
                        result.success(PentherNotificationListener.hasAccess(this))
                    }
                    "requestNotificationAccess" -> {
                        val intent = Intent(Settings.ACTION_NOTIFICATION_LISTENER_SETTINGS).apply {
                            addFlags(Intent.FLAG_ACTIVITY_NEW_TASK)
                        }
                        startActivity(intent)
                        result.success(true)
                    }
                    "getRecentNotifications" -> {
                        val appFilter = call.argument<String>("appFilter")
                        val limit = call.argument<Int>("limit") ?: 5
                        result.success(PentherNotificationListener.getRecent(appFilter, limit))
                    }
                    "playYouTube" -> {
                        val query = call.argument<String>("query") ?: ""
                        val videoId = call.argument<String>("videoId") ?: ""
                        result.success(openYouTubeSearch(query, videoId))
                    }
                    "navigateMaps" -> {
                        val destination = call.argument<String>("destination") ?: ""
                        result.success(openMapsNavigation(destination))
                    }
                    "googleSearch" -> {
                        val query = call.argument<String>("query") ?: ""
                        result.success(openGoogleSearch(query))
                    }
                    "mediaControl" -> {
                        val action = call.argument<String>("action") ?: "play_pause"
                        result.success(sendMediaKey(action))
                    }
                    "openCameraApp" -> {
                        val front = call.argument<Boolean>("front") ?: false
                        result.success(launchStillCamera(front))
                    }
                    "sendLatestScreenshotWhatsApp" -> {
                        val target = call.argument<String>("target") ?: ""
                        result.success(sendLatestScreenshotToWhatsApp(target))
                    }
                    "openGallery" -> {
                        result.success(launchGalleryApp())
                    }
                    "scanRiskyApps" -> {
                        result.success(scanInstalledRiskyApps())
                    }
                    "openAppSettings" -> {
                        val pkg = call.argument<String>("packageName") ?: packageName
                        result.success(launchAppDetailsSettings(pkg))
                    }
                    "getCurrentLocation" -> {
                        result.success(fetchCurrentLocation())
                    }
                    "resolveContact" -> {
                        val target = call.argument<String>("target") ?: ""
                        result.success(resolveContactOnly(target))
                    }
                    "playSiriChime" -> {
                        try {
                            val tg = android.media.ToneGenerator(android.media.AudioManager.STREAM_MUSIC, 85)
                            tg.startTone(android.media.ToneGenerator.TONE_PROP_ACK, 160)
                            android.os.Handler(android.os.Looper.getMainLooper()).postDelayed({
                                try { tg.release() } catch (_: Exception) {}
                            }, 300)
                            result.success(true)
                        } catch (_: Exception) {
                            result.success(false)
                        }
                    }
                    "findContacts" -> {
                        val target = call.argument<String>("target") ?: ""
                        result.success(findMatchingContacts(target))
                    }
                    "scheduleReminder" -> {
                        val id = call.argument<Int>("id") ?: (System.currentTimeMillis() / 1000).toInt()
                        val triggerAt = call.argument<Long>("triggerAtMillis") ?: (System.currentTimeMillis() + 60000L)
                        val title = call.argument<String>("title") ?: "PENTHER રિમાઇન્ડર"
                        val message = call.argument<String>("message") ?: ""
                        PentherReminderReceiver.schedule(this, id, triggerAt, title, message)
                        result.success(true)
                    }
                    "vaultEncrypt" -> {
                        val plain = call.argument<String>("text") ?: ""
                        result.success(encryptWithKeystore(plain))
                    }
                    "vaultDecrypt" -> {
                        val cipherText = call.argument<String>("text") ?: ""
                        result.success(decryptWithKeystore(cipherText))
                    }
                    else -> result.notImplemented()
                }
            }

        // 3. Shake Gesture EventChannel
        EventChannel(flutterEngine.dartExecutor.binaryMessenger, shakeChannelName)
            .setStreamHandler(object : EventChannel.StreamHandler {
                override fun onListen(arguments: Any?, events: EventChannel.EventSink?) {
                    shakeEventSink = events
                }

                override fun onCancel(arguments: Any?) {
                    shakeEventSink = null
                }
            })
    }

    override fun onSensorChanged(event: SensorEvent?) {
        if (!shakeEnabled || event?.sensor?.type != Sensor.TYPE_ACCELEROMETER) return

        val x = event.values[0]
        val y = event.values[1]
        val z = event.values[2]
        val gX = x / SensorManager.GRAVITY_EARTH
        val gY = y / SensorManager.GRAVITY_EARTH
        val gZ = z / SensorManager.GRAVITY_EARTH
        val gForce = sqrt(gX * gX + gY * gY + gZ * gZ)

        if (gForce > 2.65f) {
            val now = System.currentTimeMillis()
            if (now - lastShakeTimestamp < 1800) return

            if (now - lastHitTimestamp > 700) {
                shakeHitCount = 0
            }
            lastHitTimestamp = now
            shakeHitCount++

            if (shakeHitCount >= 2) {
                shakeHitCount = 0
                lastShakeTimestamp = now
                runOnUiThread {
                    shakeEventSink?.success("shake")
                }
            }
        }
    }

    override fun onAccuracyChanged(sensor: Sensor?, accuracy: Int) {}

    private fun setTorch(on: Boolean): Boolean {
        return try {
            val camManager = getSystemService(Context.CAMERA_SERVICE) as CameraManager
            val cameraId = camManager.cameraIdList.firstOrNull() ?: return false
            camManager.setTorchMode(cameraId, on)
            true
        } catch (_: Exception) {
            false
        }
    }

    private fun applyRingerMode(mode: String): Boolean {
        return try {
            val audio = getSystemService(Context.AUDIO_SERVICE) as AudioManager
            when (mode.lowercase()) {
                "silent", "mute" -> audio.ringerMode = AudioManager.RINGER_MODE_SILENT
                "vibrate" -> audio.ringerMode = AudioManager.RINGER_MODE_VIBRATE
                else -> audio.ringerMode = AudioManager.RINGER_MODE_NORMAL
            }
            true
        } catch (_: Exception) {
            false
        }
    }

    private fun applyVolume(percent: Int): Boolean {
        return try {
            val audio = getSystemService(Context.AUDIO_SERVICE) as AudioManager
            val maxMusic = audio.getStreamMaxVolume(AudioManager.STREAM_MUSIC)
            val targetVol = ((percent / 100.0) * maxMusic).toInt().coerceIn(0, maxMusic)
            audio.setStreamVolume(AudioManager.STREAM_MUSIC, targetVol, AudioManager.FLAG_SHOW_UI)
            true
        } catch (_: Exception) {
            false
        }
    }

    private fun normalizeAppAlias(raw: String): String {
        val q = raw.trim().lowercase()
        val aliases = mapOf(
            "વોટ્સએપ" to "whatsapp",
            "व्हाट्सएप" to "whatsapp",
            "યુટ્યુબ" to "youtube",
            "यूट्यूब" to "youtube",
            "ક્રોમ" to "chrome",
            "क्रोम" to "chrome",
            "કેમેરા" to "camera",
            "कैमरा" to "camera",
            "સેટિંગ" to "settings",
            "સેટિંગ્સ" to "settings",
            "सेटिंग" to "settings",
            "મેપ્સ" to "maps",
            "मैप्स" to "maps",
            "જીમેલ" to "gmail",
            "ઇન્સ્ટાગ્રામ" to "instagram",
            "ફોન" to "phone",
            "મેસેજ" to "messages",
            "કેલ્ક્યુલેટર" to "calculator",
            "ઘડિયાળ" to "clock",
            "ગેલેરી" to "gallery"
        )
        for ((k, v) in aliases) {
            if (q.contains(k)) return v
        }
        return q
    }

    private fun launchAppByQuery(rawQuery: String): String? {
        val query = normalizeAppAlias(rawQuery)
        if (query.isEmpty()) return null

        val mainIntent = Intent(Intent.ACTION_MAIN, null).apply {
            addCategory(Intent.CATEGORY_LAUNCHER)
        }
        val apps = packageManager.queryIntentActivities(mainIntent, 0)
        for (resolveInfo in apps) {
            val label = resolveInfo.loadLabel(packageManager).toString().lowercase()
            val pkg = resolveInfo.activityInfo.packageName.lowercase()
            if (label.contains(query) || pkg.contains(query)) {
                val launch = packageManager.getLaunchIntentForPackage(resolveInfo.activityInfo.packageName)
                if (launch != null) {
                    launch.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK)
                    startActivity(launch)
                    return resolveInfo.loadLabel(packageManager).toString()
                }
            }
        }
        return null
    }

    private fun openSettingsPanel(panel: String): Boolean {
        return try {
            val intent = when (panel.lowercase()) {
                "wifi" -> if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.Q) {
                    Intent(Settings.Panel.ACTION_WIFI)
                } else {
                    Intent(Settings.ACTION_WIFI_SETTINGS)
                }
                "internet" -> if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.Q) {
                    Intent(Settings.Panel.ACTION_INTERNET_CONNECTIVITY)
                } else {
                    Intent(Settings.ACTION_WIFI_SETTINGS)
                }
                "bluetooth" -> Intent(Settings.ACTION_BLUETOOTH_SETTINGS)
                "volume" -> if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.Q) {
                    Intent(Settings.Panel.ACTION_VOLUME)
                } else {
                    Intent(Settings.ACTION_SOUND_SETTINGS)
                }
                else -> Intent(Settings.ACTION_SETTINGS)
            }
            intent.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK)
            startActivity(intent)
            true
        } catch (_: Exception) {
            false
        }
    }

    private data class ContactMatch(val name: String, val phone: String, val score: Int)

    private fun levenshtein(a: String, b: String): Int {
        val dp = Array(a.length + 1) { IntArray(b.length + 1) }
        for (i in 0..a.length) dp[i][0] = i
        for (j in 0..b.length) dp[0][j] = j
        for (i in 1..a.length) {
            for (j in 1..b.length) {
                val cost = if (a[i - 1] == b[j - 1]) 0 else 1
                dp[i][j] = minOf(dp[i - 1][j] + 1, dp[i][j - 1] + 1, dp[i - 1][j - 1] + cost)
            }
        }
        return dp[a.length][b.length]
    }

    private fun lookupBestContact(name: String): ContactMatch? {
        if (ContextCompat.checkSelfPermission(this, Manifest.permission.READ_CONTACTS)
            != PackageManager.PERMISSION_GRANTED
        ) {
            return null
        }
        val query = name.trim().lowercase().replace(Regex("\\s+"), " ")
        if (query.isEmpty()) return null
        val queryWords = query.split(" ").filter { it.length >= 2 }

        var best: ContactMatch? = null
        var cursor: Cursor? = null
        try {
            cursor = contentResolver.query(
                ContactsContract.CommonDataKinds.Phone.CONTENT_URI,
                arrayOf(
                    ContactsContract.CommonDataKinds.Phone.DISPLAY_NAME,
                    ContactsContract.CommonDataKinds.Phone.NUMBER
                ),
                null,
                null,
                null
            )
            if (cursor != null) {
                while (cursor.moveToNext()) {
                    val rawName = cursor.getString(0) ?: continue
                    val phone = cursor.getString(1) ?: continue
                    val dName = rawName.trim().lowercase().replace(Regex("\\s+"), " ")

                    var score = 0
                    when {
                        dName == query -> score = 1000
                        dName.startsWith(query) -> score = 850
                        dName.contains(query) -> score = 700
                        queryWords.isNotEmpty() && queryWords.all { dName.contains(it) } -> score = 600
                        else -> {
                            val dWords = dName.split(" ").filter { it.length >= 2 }
                            var wordMatches = 0
                            for (qw in queryWords) {
                                if (dWords.any { dw ->
                                        dw == qw || dw.startsWith(qw) ||
                                            (qw.length >= 4 && levenshtein(qw, dw) <= 1)
                                    }
                                ) {
                                    wordMatches++
                                }
                            }
                            if (wordMatches > 0 && queryWords.isNotEmpty()) {
                                score = (wordMatches * 300) / queryWords.size
                            }
                        }
                    }

                    if (score >= 250 && (best == null || score > best.score)) {
                        best = ContactMatch(rawName, phone, score)
                    }
                }
            }
        } catch (_: Exception) {
        } finally {
            cursor?.close()
        }
        return best
    }

    private fun dialTarget(target: String): Map<String, Any> {
        val digitsOnly = target.replace(Regex("[^0-9+]"), "")
        var matchedName = target
        val phone: String? = if (digitsOnly.length >= 6) {
            digitsOnly
        } else {
            val best = lookupBestContact(target)
            if (best != null) {
                matchedName = best.name
                best.phone
            } else {
                null
            }
        }

        if (phone.isNullOrEmpty()) {
            return mapOf(
                "called" to false,
                "contactName" to "",
                "phone" to "",
                "reason" to "not_found"
            )
        }

        return try {
            val hasCallPerm = ContextCompat.checkSelfPermission(
                this,
                Manifest.permission.CALL_PHONE
            ) == PackageManager.PERMISSION_GRANTED

            val action = if (hasCallPerm) Intent.ACTION_CALL else Intent.ACTION_DIAL
            val intent = Intent(action, Uri.parse("tel:$phone")).apply {
                addFlags(Intent.FLAG_ACTIVITY_NEW_TASK)
            }
            startActivity(intent)
            mapOf(
                "called" to true,
                "contactName" to matchedName,
                "phone" to phone,
                "direct" to hasCallPerm
            )
        } catch (_: Exception) {
            mapOf(
                "called" to false,
                "contactName" to "",
                "phone" to "",
                "reason" to "error"
            )
        }
    }

    private fun resolveWhatsAppPackage(): String? {
        if (packageManager.getLaunchIntentForPackage("com.whatsapp") != null) {
            return "com.whatsapp"
        }
        if (packageManager.getLaunchIntentForPackage("com.whatsapp.w4b") != null) {
            return "com.whatsapp.w4b"
        }
        return null
    }

    private fun launchWhatsApp(target: String, message: String): Map<String, Any> {
        val waPackage = resolveWhatsAppPackage()
        if (waPackage == null) {
            return mapOf("opened" to false, "installed" to false, "contactName" to "", "hasContact" to false)
        }
        return try {
            var matchedName = target.trim()
            var rawDigits = target.replace(Regex("[^0-9+]"), "")

            if (rawDigits.length < 8 && matchedName.isNotEmpty()) {
                val best = lookupBestContact(matchedName)
                if (best != null) {
                    matchedName = best.name
                    rawDigits = best.phone.replace(Regex("[^0-9+]"), "")
                }
            }

            // Normalize to international digits without '+'
            var waDigits = rawDigits.replace("+", "")
            if (waDigits.startsWith("0") && waDigits.length == 11) {
                waDigits = "91" + waDigits.substring(1)
            } else if (waDigits.length == 10) {
                waDigits = "91$waDigits"
            }

            val encodedMsg = Uri.encode(message)
            val uri = if (waDigits.length >= 10) {
                if (message.isNotEmpty()) {
                    Uri.parse("https://wa.me/$waDigits?text=$encodedMsg")
                } else {
                    Uri.parse("https://wa.me/$waDigits")
                }
            } else {
                Uri.parse("https://api.whatsapp.com/send?text=$encodedMsg")
            }

            val intent = Intent(Intent.ACTION_VIEW, uri).apply {
                setPackage(waPackage)
                addFlags(Intent.FLAG_ACTIVITY_NEW_TASK)
            }
            try {
                startActivity(intent)
            } catch (_: Exception) {
                val fallback = Intent(Intent.ACTION_VIEW, uri).apply {
                    addFlags(Intent.FLAG_ACTIVITY_NEW_TASK)
                }
                startActivity(fallback)
            }
            mapOf("opened" to true, "installed" to true, "contactName" to matchedName, "hasContact" to (waDigits.length >= 10))
        } catch (_: Exception) {
            mapOf("opened" to false, "installed" to true, "contactName" to "", "hasContact" to false)
        }
    }

    private fun openYouTubeSearch(query: String, videoId: String = ""): Boolean {
        val clean = query.trim()
        if (clean.isEmpty() && videoId.isEmpty()) return false
        return try {
            if (videoId.isNotEmpty()) {
                val watchUri = Uri.parse("https://www.youtube.com/watch?v=$videoId")
                val watchIntent = Intent(Intent.ACTION_VIEW, watchUri).apply {
                    setPackage("com.google.android.youtube")
                    addFlags(Intent.FLAG_ACTIVITY_NEW_TASK)
                }
                try {
                    startActivity(watchIntent)
                    return true
                } catch (_: Exception) {
                    val fallbackWatch = Intent(Intent.ACTION_VIEW, watchUri).apply {
                        addFlags(Intent.FLAG_ACTIVITY_NEW_TASK)
                    }
                    startActivity(fallbackWatch)
                    return true
                }
            }

            val playIntent = Intent(MediaStore.INTENT_ACTION_MEDIA_PLAY_FROM_SEARCH).apply {
                setPackage("com.google.android.youtube")
                putExtra(MediaStore.EXTRA_MEDIA_FOCUS, "vnd.android.cursor.item/*")
                putExtra(SearchManager.QUERY, clean)
                addFlags(Intent.FLAG_ACTIVITY_NEW_TASK)
            }
            try {
                startActivity(playIntent)
                return true
            } catch (_: Exception) {}

            val uri = Uri.parse("https://www.youtube.com/results?search_query=${Uri.encode(clean)}")
            val ytIntent = Intent(Intent.ACTION_VIEW, uri).apply {
                setPackage("com.google.android.youtube")
                addFlags(Intent.FLAG_ACTIVITY_NEW_TASK)
            }
            try {
                startActivity(ytIntent)
            } catch (_: Exception) {
                val fallback = Intent(Intent.ACTION_VIEW, uri).apply {
                    addFlags(Intent.FLAG_ACTIVITY_NEW_TASK)
                }
                startActivity(fallback)
            }
            true
        } catch (_: Exception) {
            false
        }
    }

    private fun openMapsNavigation(destination: String): Boolean {
        val clean = destination.trim()
        if (clean.isEmpty()) return false
        return try {
            val navUri = Uri.parse("google.navigation:q=${Uri.encode(clean)}")
            val navIntent = Intent(Intent.ACTION_VIEW, navUri).apply {
                setPackage("com.google.android.apps.maps")
                addFlags(Intent.FLAG_ACTIVITY_NEW_TASK)
            }
            try {
                startActivity(navIntent)
            } catch (_: Exception) {
                val webUri = Uri.parse("https://www.google.com/maps/search/?api=1&query=${Uri.encode(clean)}")
                val fallback = Intent(Intent.ACTION_VIEW, webUri).apply {
                    addFlags(Intent.FLAG_ACTIVITY_NEW_TASK)
                }
                startActivity(fallback)
            }
            true
        } catch (_: Exception) {
            false
        }
    }

    private fun openGoogleSearch(query: String): Boolean {
        val clean = query.trim()
        if (clean.isEmpty()) return false
        return try {
            val uri = Uri.parse("https://www.google.com/search?q=${Uri.encode(clean)}")
            val intent = Intent(Intent.ACTION_VIEW, uri).apply {
                addFlags(Intent.FLAG_ACTIVITY_NEW_TASK)
            }
            startActivity(intent)
            true
        } catch (_: Exception) {
            false
        }
    }

    private fun sendMediaKey(action: String): Boolean {
        return try {
            val audio = getSystemService(Context.AUDIO_SERVICE) as AudioManager
            val keyCode = when (action.lowercase()) {
                "next" -> KeyEvent.KEYCODE_MEDIA_NEXT
                "previous", "prev" -> KeyEvent.KEYCODE_MEDIA_PREVIOUS
                "pause" -> KeyEvent.KEYCODE_MEDIA_PAUSE
                "play" -> KeyEvent.KEYCODE_MEDIA_PLAY
                else -> KeyEvent.KEYCODE_MEDIA_PLAY_PAUSE
            }
            audio.dispatchMediaKeyEvent(KeyEvent(KeyEvent.ACTION_DOWN, keyCode))
            audio.dispatchMediaKeyEvent(KeyEvent(KeyEvent.ACTION_UP, keyCode))
            true
        } catch (_: Exception) {
            false
        }
    }

    private fun launchStillCamera(front: Boolean = false): Boolean {
        return try {
            val intent = Intent(MediaStore.INTENT_ACTION_STILL_IMAGE_CAMERA).apply {
                if (front) {
                    putExtra("android.intent.extras.CAMERA_FACING", 1)
                    putExtra("android.intent.extras.LENS_FACING_FRONT", 1)
                    putExtra("android.intent.extra.USE_FRONT_CAMERA", true)
                }
                addFlags(Intent.FLAG_ACTIVITY_NEW_TASK)
            }
            startActivity(intent)
            true
        } catch (_: Exception) {
            false
        }
    }

    private fun launchGalleryApp(): Boolean {
        return try {
            val intent = Intent(Intent.ACTION_VIEW, MediaStore.Images.Media.EXTERNAL_CONTENT_URI).apply {
                addFlags(Intent.FLAG_ACTIVITY_NEW_TASK)
            }
            startActivity(intent)
            true
        } catch (_: Exception) {
            false
        }
    }

    private fun getLatestScreenshotUri(): Uri? {
        var cursor: Cursor? = null
        return try {
            val projection = arrayOf(
                MediaStore.Images.Media._ID,
                MediaStore.Images.Media.DISPLAY_NAME
            )
            cursor = contentResolver.query(
                MediaStore.Images.Media.EXTERNAL_CONTENT_URI,
                projection,
                null,
                null,
                "${MediaStore.Images.Media.DATE_ADDED} DESC"
            )
            var fallbackUri: Uri? = null
            if (cursor != null) {
                var checked = 0
                while (cursor.moveToNext() && checked < 15) {
                    checked++
                    val id = cursor.getLong(0)
                    val name = cursor.getString(1) ?: ""
                    val uri = Uri.withAppendedPath(MediaStore.Images.Media.EXTERNAL_CONTENT_URI, id.toString())
                    if (fallbackUri == null) fallbackUri = uri
                    if (name.contains("screenshot", ignoreCase = true)) {
                        return uri
                    }
                }
            }
            fallbackUri
        } catch (_: Exception) {
            null
        } finally {
            cursor?.close()
        }
    }

    private fun sendLatestScreenshotToWhatsApp(target: String): Map<String, Any> {
        val imageUri = getLatestScreenshotUri()
            ?: return mapOf("sent" to false, "reason" to "no_image", "contactName" to "")

        var matchedName = target.trim()
        var rawDigits = target.replace(Regex("[^0-9+]"), "")
        if (rawDigits.length < 8 && matchedName.isNotEmpty()) {
            val best = lookupBestContact(matchedName)
            if (best != null) {
                matchedName = best.name
                rawDigits = best.phone.replace(Regex("[^0-9+]"), "")
            }
        }
        var waDigits = rawDigits.replace("+", "")
        if (waDigits.length == 10) {
            waDigits = "91$waDigits"
        }

        return try {
            val intent = Intent(Intent.ACTION_SEND).apply {
                type = "image/*"
                putExtra(Intent.EXTRA_STREAM, imageUri)
                setPackage("com.whatsapp")
                if (waDigits.length >= 10) {
                    putExtra("jid", "$waDigits@s.whatsapp.net")
                }
                addFlags(Intent.FLAG_GRANT_READ_URI_PERMISSION or Intent.FLAG_ACTIVITY_NEW_TASK)
            }
            startActivity(intent)
            mapOf(
                "sent" to true,
                "contactName" to matchedName,
                "hasContact" to (waDigits.length >= 10)
            )
        } catch (_: Exception) {
            mapOf("sent" to false, "reason" to "error", "contactName" to matchedName)
        }
    }

    private fun launchAppDetailsSettings(pkg: String): Boolean {
        return try {
            val intent = Intent(Settings.ACTION_APPLICATION_DETAILS_SETTINGS).apply {
                data = Uri.parse("package:$pkg")
                addFlags(Intent.FLAG_ACTIVITY_NEW_TASK)
            }
            startActivity(intent)
            true
        } catch (_: Exception) {
            false
        }
    }

    private fun scanInstalledRiskyApps(): List<Map<String, Any>> {
        val results = mutableListOf<Map<String, Any>>()
        val sensitivePerms = mapOf(
            "android.permission.READ_SMS" to "Read SMS",
            "android.permission.RECEIVE_SMS" to "Receive SMS",
            "android.permission.READ_CALL_LOG" to "Call Log",
            "android.permission.CALL_PHONE" to "Make Calls",
            "android.permission.RECORD_AUDIO" to "Microphone",
            "android.permission.CAMERA" to "Camera",
            "android.permission.ACCESS_FINE_LOCATION" to "Precise Location",
            "android.permission.READ_CONTACTS" to "Contacts",
            "android.permission.SYSTEM_ALERT_WINDOW" to "Draw Over Apps",
            "android.permission.REQUEST_INSTALL_PACKAGES" to "Install APKs"
        )
        val trustedInstallers = setOf(
            "com.android.vending",
            "com.sec.android.app.samsungapps",
            "com.google.android.packageinstaller"
        )

        val mainIntent = Intent(Intent.ACTION_MAIN, null).apply {
            addCategory(Intent.CATEGORY_LAUNCHER)
        }
        val launchables = packageManager.queryIntentActivities(mainIntent, 0)
        val seenPackages = HashSet<String>()

        for (ri in launchables) {
            val pkg = ri.activityInfo.packageName ?: continue
            if (!seenPackages.add(pkg) || pkg == packageName) continue

            try {
                val appInfo = packageManager.getApplicationInfo(pkg, 0)
                val isSystem = (appInfo.flags and ApplicationInfo.FLAG_SYSTEM) != 0
                if (isSystem) continue

                val pkgInfo = if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.TIRAMISU) {
                    packageManager.getPackageInfo(
                        pkg,
                        PackageManager.PackageInfoFlags.of(PackageManager.GET_PERMISSIONS.toLong())
                    )
                } else {
                    @Suppress("DEPRECATION")
                    packageManager.getPackageInfo(pkg, PackageManager.GET_PERMISSIONS)
                }

                val requested = pkgInfo.requestedPermissions ?: emptyArray()
                val reqFlags = pkgInfo.requestedPermissionsFlags ?: IntArray(0)
                val grantedSensitive = mutableListOf<String>()

                for (i in requested.indices) {
                    val permName = requested[i]
                    val label = sensitivePerms[permName] ?: continue
                    val isGranted = i < reqFlags.size &&
                        (reqFlags[i] and android.content.pm.PackageInfo.REQUESTED_PERMISSION_GRANTED) != 0
                    if (isGranted) {
                        grantedSensitive.add(label)
                    }
                }

                val installer = try {
                    if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.R) {
                        packageManager.getInstallSourceInfo(pkg).installingPackageName
                    } else {
                        @Suppress("DEPRECATION")
                        packageManager.getInstallerPackageName(pkg)
                    }
                } catch (_: Exception) {
                    null
                }

                val isSideloaded = installer == null || !trustedInstallers.contains(installer)
                if (grantedSensitive.isNotEmpty() && (isSideloaded || grantedSensitive.size >= 3)) {
                    val appLabel = ri.loadLabel(packageManager).toString()
                    val riskLevel = if (isSideloaded && grantedSensitive.size >= 2) "HIGH" else "MEDIUM"
                    results.add(
                        mapOf(
                            "appName" to appLabel,
                            "packageName" to pkg,
                            "sideloaded" to isSideloaded,
                            "installer" to (installer ?: "Unknown/Sideloaded"),
                            "permissions" to grantedSensitive,
                            "riskLevel" to riskLevel
                        )
                    )
                }
            } catch (_: Exception) {
            }
        }

        results.sortByDescending { if (it["riskLevel"] == "HIGH") 1 else 0 }
        return results
    }

    private fun fetchCurrentLocation(): Map<String, Any> {
        val fineGranted = ContextCompat.checkSelfPermission(
            this,
            Manifest.permission.ACCESS_FINE_LOCATION
        ) == PackageManager.PERMISSION_GRANTED
        val coarseGranted = ContextCompat.checkSelfPermission(
            this,
            Manifest.permission.ACCESS_COARSE_LOCATION
        ) == PackageManager.PERMISSION_GRANTED

        if (!fineGranted && !coarseGranted) {
            return mapOf("ok" to false, "reason" to "permission_denied")
        }

        return try {
            val lm = getSystemService(Context.LOCATION_SERVICE) as LocationManager
            val providers = lm.getProviders(true)
            var bestLocation: Location? = null
            for (p in providers) {
                val loc = lm.getLastKnownLocation(p) ?: continue
                if (bestLocation == null || loc.accuracy < bestLocation.accuracy) {
                    bestLocation = loc
                }
            }

            if (bestLocation == null) {
                return mapOf("ok" to false, "reason" to "gps_unavailable")
            }

            val lat = bestLocation.latitude
            val lon = bestLocation.longitude
            var addressText = ""
            try {
                val geocoder = Geocoder(this, Locale.getDefault())
                @Suppress("DEPRECATION")
                val list = geocoder.getFromLocation(lat, lon, 1)
                if (!list.isNullOrEmpty()) {
                    val addr = list[0]
                    val parts = listOfNotNull(
                        addr.subLocality,
                        addr.locality,
                        addr.adminArea
                    ).distinct().filter { it.isNotBlank() }
                    addressText = parts.joinToString(", ")
                }
            } catch (_: Exception) {
            }

            mapOf(
                "ok" to true,
                "lat" to lat,
                "lon" to lon,
                "address" to addressText
            )
        } catch (_: Exception) {
            mapOf("ok" to false, "reason" to "error")
        }
    }

    private fun createSystemAlarm(hour: Int, minute: Int, label: String): Boolean {
        return try {
            val intent = Intent(AlarmClock.ACTION_SET_ALARM).apply {
                putExtra(AlarmClock.EXTRA_HOUR, hour.coerceIn(0, 23))
                putExtra(AlarmClock.EXTRA_MINUTES, minute.coerceIn(0, 59))
                putExtra(AlarmClock.EXTRA_MESSAGE, label)
                putExtra(AlarmClock.EXTRA_SKIP_UI, false)
                addFlags(Intent.FLAG_ACTIVITY_NEW_TASK)
            }
            startActivity(intent)
            true
        } catch (_: Exception) {
            false
        }
    }

    private fun createSystemTimer(seconds: Int, label: String): Boolean {
        return try {
            val intent = Intent(AlarmClock.ACTION_SET_TIMER).apply {
                putExtra(AlarmClock.EXTRA_LENGTH, seconds.coerceAtLeast(1))
                putExtra(AlarmClock.EXTRA_MESSAGE, label)
                putExtra(AlarmClock.EXTRA_SKIP_UI, false)
                addFlags(Intent.FLAG_ACTIVITY_NEW_TASK)
            }
            startActivity(intent)
            true
        } catch (_: Exception) {
            false
        }
    }

    private fun launchCameraCapture() {
        try {
            val photoFile = File(cacheDir, "penther_vision_${System.currentTimeMillis()}.jpg")
            pendingCameraFile = photoFile
            val intent = Intent(MediaStore.ACTION_IMAGE_CAPTURE)
            // Use basic thumbnail capture if no FileProvider is configured, or EXTRA_OUTPUT if available
            startActivityForResult(intent, REQ_CAPTURE_IMAGE)
        } catch (e: Exception) {
            pendingImageResult?.error("CAMERA_ERR", e.message, null)
            pendingImageResult = null
        }
    }

    private fun launchGalleryPick() {
        try {
            val intent = Intent(Intent.ACTION_GET_CONTENT).apply {
                type = "image/*"
            }
            startActivityForResult(Intent.createChooser(intent, "Select Image"), REQ_PICK_IMAGE)
        } catch (e: Exception) {
            pendingImageResult?.error("PICK_ERR", e.message, null)
            pendingImageResult = null
        }
    }

    @Deprecated("Deprecated in Java")
    override fun onActivityResult(requestCode: Int, resultCode: Int, data: Intent?) {
        super.onActivityResult(requestCode, resultCode, data)
        if (requestCode == REQ_CAPTURE_IMAGE) {
            val res = pendingImageResult
            pendingImageResult = null
            if (resultCode == Activity.RESULT_OK) {
                val bmp = data?.extras?.get("data") as? android.graphics.Bitmap
                if (bmp != null) {
                    val outFile = File(cacheDir, "penther_cam_${System.currentTimeMillis()}.jpg")
                    FileOutputStream(outFile).use { fos ->
                        bmp.compress(android.graphics.Bitmap.CompressFormat.JPEG, 92, fos)
                    }
                    res?.success(outFile.absolutePath)
                    return
                }
            }
            res?.success(null)
        } else if (requestCode == REQ_PICK_IMAGE) {
            val res = pendingImageResult
            pendingImageResult = null
            if (resultCode == Activity.RESULT_OK && data?.data != null) {
                try {
                    val uri = data.data!!
                    val outFile = File(cacheDir, "penther_pick_${System.currentTimeMillis()}.jpg")
                    contentResolver.openInputStream(uri)?.use { input ->
                        FileOutputStream(outFile).use { output ->
                            input.copyTo(output)
                        }
                    }
                    res?.success(outFile.absolutePath)
                } catch (_: Exception) {
                    res?.success(null)
                }
            } else {
                res?.success(null)
            }
        }
    }

    private fun findMatchingContacts(target: String): List<Map<String, String>> {
        val clean = target.trim().lowercase()
        if (clean.isEmpty()) return emptyList()
        val permGranted = ContextCompat.checkSelfPermission(
            this,
            Manifest.permission.READ_CONTACTS
        ) == PackageManager.PERMISSION_GRANTED
        if (!permGranted) return emptyList()

        val results = mutableListOf<Map<String, String>>()
        val seenNames = mutableSetOf<String>()
        try {
            val cursor = contentResolver.query(
                ContactsContract.CommonDataKinds.Phone.CONTENT_URI,
                arrayOf(
                    ContactsContract.CommonDataKinds.Phone.DISPLAY_NAME,
                    ContactsContract.CommonDataKinds.Phone.NUMBER
                ),
                "${ContactsContract.CommonDataKinds.Phone.DISPLAY_NAME} LIKE ?",
                arrayOf("%$clean%"),
                "${ContactsContract.CommonDataKinds.Phone.DISPLAY_NAME} ASC"
            )
            cursor?.use {
                val nameIdx = it.getColumnIndex(ContactsContract.CommonDataKinds.Phone.DISPLAY_NAME)
                val numIdx = it.getColumnIndex(ContactsContract.CommonDataKinds.Phone.NUMBER)
                while (it.moveToNext() && results.size < 5) {
                    val name = it.getString(nameIdx)?.trim() ?: continue
                    val phone = it.getString(numIdx)?.trim() ?: continue
                    val key = name.lowercase()
                    if (seenNames.add(key)) {
                        results.add(mapOf("name" to name, "phone" to phone))
                    }
                }
            }
        } catch (_: Exception) {}
        if (results.isEmpty()) {
            val fuzzy = lookupBestContact(clean)
            if (fuzzy != null) {
                results.add(mapOf("name" to fuzzy.name, "phone" to fuzzy.phone))
            }
        }
        return results
    }

    private fun resolveContactOnly(target: String): Map<String, Any> {
        val digitsOnly = target.replace(Regex("[^0-9+]"), "")
        if (digitsOnly.length >= 6) {
            return mapOf("found" to true, "contactName" to digitsOnly, "phone" to digitsOnly)
        }
        val permGranted = ContextCompat.checkSelfPermission(
            this,
            Manifest.permission.READ_CONTACTS
        ) == PackageManager.PERMISSION_GRANTED
        if (!permGranted) {
            return mapOf("found" to false, "reason" to "permission_denied", "contactName" to "", "phone" to "")
        }
        val best = lookupBestContact(target)
        return if (best != null) {
            mapOf("found" to true, "contactName" to best.name, "phone" to best.phone)
        } else {
            mapOf("found" to false, "reason" to "not_found", "contactName" to "", "phone" to "")
        }
    }

    private fun getOrCreateVaultKey(): SecretKey {
        val keyStore = KeyStore.getInstance("AndroidKeyStore").apply { load(null) }
        val alias = "penther_vault_aes_key"
        val existing = keyStore.getKey(alias, null) as? SecretKey
        if (existing != null) return existing

        val keyGen = KeyGenerator.getInstance(KeyProperties.KEY_ALGORITHM_AES, "AndroidKeyStore")
        keyGen.init(
            KeyGenParameterSpec.Builder(
                alias,
                KeyProperties.PURPOSE_ENCRYPT or KeyProperties.PURPOSE_DECRYPT
            )
                .setBlockModes(KeyProperties.BLOCK_MODE_GCM)
                .setEncryptionPaddings(KeyProperties.ENCRYPTION_PADDING_NONE)
                .setKeySize(256)
                .build()
        )
        return keyGen.generateKey()
    }

    private fun encryptWithKeystore(plainText: String): String {
        if (plainText.isEmpty()) return ""
        return try {
            val cipher = Cipher.getInstance("AES/GCM/NoPadding")
            cipher.init(Cipher.ENCRYPT_MODE, getOrCreateVaultKey())
            val iv = cipher.iv
            val encrypted = cipher.doFinal(plainText.toByteArray(Charsets.UTF_8))
            val combined = ByteArray(1 + iv.size + encrypted.size)
            combined[0] = iv.size.toByte()
            System.arraycopy(iv, 0, combined, 1, iv.size)
            System.arraycopy(encrypted, 0, combined, 1 + iv.size, encrypted.size)
            "ENC_GCM:" + Base64.encodeToString(combined, Base64.NO_WRAP)
        } catch (_: Exception) {
            plainText
        }
    }

    private fun decryptWithKeystore(stored: String): String {
        if (!stored.startsWith("ENC_GCM:")) return stored
        return try {
            val raw = Base64.decode(stored.removePrefix("ENC_GCM:"), Base64.NO_WRAP)
            val ivLen = raw[0].toInt() and 0xFF
            val iv = raw.copyOfRange(1, 1 + ivLen)
            val cipherBytes = raw.copyOfRange(1 + ivLen, raw.size)
            val cipher = Cipher.getInstance("AES/GCM/NoPadding")
            cipher.init(Cipher.DECRYPT_MODE, getOrCreateVaultKey(), GCMParameterSpec(128, iv))
            String(cipher.doFinal(cipherBytes), Charsets.UTF_8)
        } catch (_: Exception) {
            stored
        }
    }
}

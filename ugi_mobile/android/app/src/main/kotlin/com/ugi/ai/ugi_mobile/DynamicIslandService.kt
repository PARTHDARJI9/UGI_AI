package com.ugi.ai.ugi_mobile

import android.animation.ObjectAnimator
import android.animation.PropertyValuesHolder
import android.animation.ValueAnimator
import android.app.Notification
import android.app.NotificationChannel
import android.app.NotificationManager
import android.app.PendingIntent
import android.app.Service
import android.content.Context
import android.content.Intent
import android.content.pm.PackageManager
import android.content.pm.ServiceInfo
import android.graphics.Color
import android.graphics.PixelFormat
import android.graphics.Typeface
import android.graphics.drawable.GradientDrawable
import android.media.AudioManager
import android.media.ToneGenerator
import android.os.Build
import android.os.Bundle
import android.os.Handler
import android.os.IBinder
import android.os.Looper
import android.provider.Settings
import android.speech.RecognitionListener
import android.speech.RecognizerIntent
import android.speech.SpeechRecognizer
import android.speech.tts.TextToSpeech
import android.speech.tts.UtteranceProgressListener
import android.util.TypedValue
import android.view.Gravity
import android.view.MotionEvent
import android.view.View
import android.view.WindowManager
import android.widget.ImageView
import android.widget.LinearLayout
import android.widget.TextView
import androidx.core.content.ContextCompat
import java.util.Locale
import kotlin.math.abs

class DynamicIslandService : Service() {

    companion object {
        const val ACTION_SHOW = "com.ugi.ai.ugi_mobile.ACTION_SHOW_ISLAND"
        const val ACTION_HIDE = "com.ugi.ai.ugi_mobile.ACTION_HIDE_ISLAND"
        const val ACTION_STOP = "com.ugi.ai.ugi_mobile.ACTION_STOP_ISLAND"
        const val ACTION_START_WAKE = "com.ugi.ai.ugi_mobile.ACTION_START_WAKE"
        const val ACTION_STOP_WAKE = "com.ugi.ai.ugi_mobile.ACTION_STOP_WAKE"
        const val ACTION_PREPARE_WAKE = "com.ugi.ai.ugi_mobile.ACTION_PREPARE_WAKE"
        const val ACTION_EXEC_COMMAND = "com.ugi.ai.ugi_mobile.ACTION_EXEC_COMMAND"
        const val EXTRA_STATUS = "status_text"
        const val EXTRA_SUBTITLE = "subtitle_text"
        const val EXTRA_MODE = "island_mode"
        const val EXTRA_WAKE_TRIGGERED = "wake_triggered"
        const val EXTRA_COMMAND_TEXT = "command_text"
        private const val CHANNEL_ID = "ugi_dynamic_island_channel"
        private const val NOTIF_ID = 8842
    }

    private var windowManager: WindowManager? = null
    private var islandView: LinearLayout? = null
    private var quickMenuRow: LinearLayout? = null
    private var torchQuickOn = false
    private var statusTextView: TextView? = null
    private var layoutParams: WindowManager.LayoutParams? = null
    private var isForegroundStarted = false

    private val mainHandler = Handler(Looper.getMainLooper())
    private var speechRecognizer: SpeechRecognizer? = null
    private var wakeActive = false
    private var tts: TextToSpeech? = null
    private var ttsReady = false

    private var siriOverlayView: LinearLayout? = null
    private var siriCircleView: View? = null
    private var siriCaptionView: TextView? = null
    private var siriPulseAnimator: ObjectAnimator? = null
    private var siriSilenceRunnable: Runnable? = null

    override fun onBind(intent: Intent?): IBinder? = null

    override fun onStartCommand(intent: Intent?, flags: Int, startId: Int): Int {
        when (intent?.action) {
            ACTION_SHOW -> {
                if (Settings.canDrawOverlays(this)) {
                    ensureForeground()
                    val status = intent.getStringExtra(EXTRA_STATUS) ?: "Ready"
                    val subtitle = intent.getStringExtra(EXTRA_SUBTITLE) ?: ""
                    val mode = intent.getStringExtra(EXTRA_MODE) ?: "idle"
                    showIslandView(status, subtitle, mode)
                }
            }
            ACTION_HIDE -> {
                removeIslandView()
            }
            ACTION_STOP -> {
                stopWakeListener()
                removeIslandView()
                if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.N) {
                    stopForeground(STOP_FOREGROUND_REMOVE)
                } else {
                    @Suppress("DEPRECATION")
                    stopForeground(true)
                }
                isForegroundStarted = false
                stopSelf()
            }
            ACTION_PREPARE_WAKE -> {
                val hasMic = ContextCompat.checkSelfPermission(
                    this,
                    android.Manifest.permission.RECORD_AUDIO
                ) == PackageManager.PERMISSION_GRANTED
                if (hasMic) {
                    ensureForeground(includeMic = true)
                }
            }
            ACTION_START_WAKE -> {
                val hasMic = ContextCompat.checkSelfPermission(
                    this,
                    android.Manifest.permission.RECORD_AUDIO
                ) == PackageManager.PERMISSION_GRANTED
                if (hasMic) {
                    if (!isForegroundStarted) {
                        ensureForeground(includeMic = false)
                    }
                    startWakeListener()
                }
            }
            ACTION_STOP_WAKE -> {
                stopWakeListener()
            }
        }
        return START_STICKY
    }

    private fun ensureTts() {
        if (tts != null) return
        tts = TextToSpeech(this) { status ->
            if (status == TextToSpeech.SUCCESS) {
                ttsReady = true
                tts?.language = Locale("en", "IN")
                tts?.setSpeechRate(0.95f)
            }
        }
    }

    private fun isWakePhrase(text: String): Boolean {
        val lower = text.lowercase().trim()
        return lower.contains("hey penther") ||
            lower.contains("hey panther") ||
            lower.contains("hey pentar") ||
            lower.contains("hey penter") ||
            lower.contains("hey painter") ||
            lower.contains("a panther") ||
            lower.contains("ok penther") ||
            lower.contains("ok panther") ||
            lower == "penther" ||
            lower == "panther" ||
            lower.contains("હે પેન્થર") ||
            lower.contains("પેન્થર")
    }

    private fun startWakeListener() {
        if (wakeActive) return
        wakeActive = true
        ensureTts()
        mainHandler.post { beginWakeCycle() }
    }

    private fun stopWakeListener() {
        wakeActive = false
        mainHandler.post {
            try {
                speechRecognizer?.cancel()
                speechRecognizer?.destroy()
            } catch (_: Exception) {}
            speechRecognizer = null
        }
    }

    private fun beginWakeCycle() {
        if (!wakeActive) return
        if (!SpeechRecognizer.isRecognitionAvailable(this)) return
        try {
            speechRecognizer?.destroy()
            val sr = SpeechRecognizer.createSpeechRecognizer(this)
            speechRecognizer = sr
            sr.setRecognitionListener(object : RecognitionListener {
                override fun onReadyForSpeech(params: Bundle?) {}
                override fun onBeginningOfSpeech() {}
                override fun onRmsChanged(rmsdB: Float) {}
                override fun onBufferReceived(buffer: ByteArray?) {}
                override fun onEndOfSpeech() {}
                override fun onPartialResults(partialResults: Bundle?) {
                    val list = partialResults?.getStringArrayList(SpeechRecognizer.RESULTS_RECOGNITION)
                    val text = list?.firstOrNull() ?: ""
                    if (isWakePhrase(text)) {
                        handleBackgroundWakeTriggered()
                    }
                }
                override fun onResults(results: Bundle?) {
                    val list = results?.getStringArrayList(SpeechRecognizer.RESULTS_RECOGNITION)
                    val text = list?.firstOrNull() ?: ""
                    if (isWakePhrase(text)) {
                        handleBackgroundWakeTriggered()
                    } else if (wakeActive) {
                        mainHandler.postDelayed({ beginWakeCycle() }, 600)
                    }
                }
                override fun onError(error: Int) {
                    if (wakeActive) {
                        mainHandler.postDelayed({ beginWakeCycle() }, 900)
                    }
                }
                override fun onEvent(eventType: Int, params: Bundle?) {}
            })
            val intent = Intent(RecognizerIntent.ACTION_RECOGNIZE_SPEECH).apply {
                putExtra(RecognizerIntent.EXTRA_LANGUAGE_MODEL, RecognizerIntent.LANGUAGE_MODEL_FREE_FORM)
                putExtra(RecognizerIntent.EXTRA_LANGUAGE, "en-IN")
                putExtra(RecognizerIntent.EXTRA_PARTIAL_RESULTS, true)
                putExtra(RecognizerIntent.EXTRA_MAX_RESULTS, 3)
            }
            sr.startListening(intent)
        } catch (_: Exception) {
            if (wakeActive) {
                mainHandler.postDelayed({ beginWakeCycle() }, 1500)
            }
        }
    }

    private fun handleBackgroundWakeTriggered() {
        if (!wakeActive) return
        stopWakeListener()
        try {
            val tg = ToneGenerator(AudioManager.STREAM_MUSIC, 85)
            tg.startTone(ToneGenerator.TONE_PROP_ACK, 160)
            mainHandler.postDelayed({ try { tg.release() } catch (_: Exception) {} }, 300)
        } catch (_: Exception) {}

        if (Settings.canDrawOverlays(this)) {
            mainHandler.post {
                showSiriCircleOverlay()
                speakAndListenInOverlay()
            }
        } else {
            val launchIntent = Intent(this, MainActivity::class.java).apply {
                putExtra(EXTRA_WAKE_TRIGGERED, true)
                addFlags(
                    Intent.FLAG_ACTIVITY_NEW_TASK or
                        Intent.FLAG_ACTIVITY_REORDER_TO_FRONT or
                        Intent.FLAG_ACTIVITY_SINGLE_TOP
                )
            }
            startActivity(launchIntent)
        }
    }

    private fun showSiriCircleOverlay() {
        if (windowManager == null) {
            windowManager = getSystemService(Context.WINDOW_SERVICE) as WindowManager
        }
        dismissSiriCircle(resumeWake = false)

        val root = LinearLayout(this).apply {
            orientation = LinearLayout.VERTICAL
            gravity = Gravity.CENTER_HORIZONTAL
            setBackgroundColor(Color.TRANSPARENT)
        }

        // Pure glowing round Siri sphere (no box!)
        val sphere = View(this).apply {
            background = GradientDrawable(
                GradientDrawable.Orientation.TL_BR,
                intArrayOf(
                    Color.parseColor("#5EEBFF"),
                    Color.parseColor("#0077FF"),
                    Color.parseColor("#9B51E0")
                )
            ).apply {
                shape = GradientDrawable.OVAL
                setStroke(dp(2), Color.parseColor("#CCF6FF"))
            }
            elevation = dp(14).toFloat()
        }
        val sphereParams = LinearLayout.LayoutParams(dp(86), dp(86))
        root.addView(sphere, sphereParams)
        siriCircleView = sphere

        val caption = TextView(this).apply {
            text = "Hey Parth!"
            setTextColor(Color.parseColor("#EAF6FF"))
            setTextSize(TypedValue.COMPLEX_UNIT_SP, 13f)
            typeface = Typeface.DEFAULT_BOLD
            setShadowLayer(8f, 0f, 2f, Color.BLACK)
            gravity = Gravity.CENTER
            setPadding(dp(12), dp(8), dp(12), 0)
        }
        root.addView(caption)
        siriCaptionView = caption

        sphere.setOnClickListener {
            dismissSiriCircle(resumeWake = true)
        }

        val overlayType = if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.O) {
            WindowManager.LayoutParams.TYPE_APPLICATION_OVERLAY
        } else {
            @Suppress("DEPRECATION")
            WindowManager.LayoutParams.TYPE_PHONE
        }

        val params = WindowManager.LayoutParams(
            WindowManager.LayoutParams.WRAP_CONTENT,
            WindowManager.LayoutParams.WRAP_CONTENT,
            overlayType,
            WindowManager.LayoutParams.FLAG_NOT_FOCUSABLE or WindowManager.LayoutParams.FLAG_LAYOUT_IN_SCREEN,
            PixelFormat.TRANSLUCENT
        ).apply {
            gravity = Gravity.BOTTOM or Gravity.CENTER_HORIZONTAL
            x = 0
            y = dp(48)
        }

        windowManager?.addView(root, params)
        siriOverlayView = root

        siriPulseAnimator = ObjectAnimator.ofPropertyValuesHolder(
            sphere,
            PropertyValuesHolder.ofFloat(View.SCALE_X, 0.92f, 1.12f),
            PropertyValuesHolder.ofFloat(View.SCALE_Y, 0.92f, 1.12f)
        ).apply {
            duration = 650
            repeatCount = ValueAnimator.INFINITE
            repeatMode = ValueAnimator.REVERSE
            start()
        }
    }

    private fun speakAndListenInOverlay() {
        ensureTts()
        if (ttsReady && tts != null) {
            tts?.setOnUtteranceProgressListener(object : UtteranceProgressListener() {
                override fun onStart(utteranceId: String?) {}
                override fun onDone(utteranceId: String?) {
                    if (utteranceId == "penther_hey_parth") {
                        mainHandler.post { listenForBackgroundCommand() }
                    }
                }
                @Deprecated("Deprecated in Java")
                override fun onError(utteranceId: String?) {
                    if (utteranceId == "penther_hey_parth") {
                        mainHandler.post { listenForBackgroundCommand() }
                    }
                }
            })
            val params = Bundle()
            tts?.speak("Hey Parth!", TextToSpeech.QUEUE_FLUSH, params, "penther_hey_parth")
        } else {
            mainHandler.postDelayed({ listenForBackgroundCommand() }, 500)
        }
    }

    private fun listenForBackgroundCommand() {
        if (siriOverlayView == null) return
        siriCaptionView?.text = "Listening..."
        resetSiriSilenceTimer()

        try {
            speechRecognizer?.cancel()
            speechRecognizer?.destroy()
            speechRecognizer = null
        } catch (_: Exception) {}

        // Give Samsung/Google SpeechRecognizer 250ms after destroy() to avoid ERROR_RECOGNIZER_BUSY
        mainHandler.postDelayed({
            if (siriOverlayView == null) return@postDelayed
            try {
                val sr = SpeechRecognizer.createSpeechRecognizer(this)
                speechRecognizer = sr
            var commandHandled = false
            sr.setRecognitionListener(object : RecognitionListener {
                override fun onReadyForSpeech(params: Bundle?) {}
                override fun onBeginningOfSpeech() {
                    resetSiriSilenceTimer()
                }
                override fun onRmsChanged(rmsdB: Float) {}
                override fun onBufferReceived(buffer: ByteArray?) {}
                override fun onEndOfSpeech() {}
                override fun onPartialResults(partialResults: Bundle?) {
                    val text = partialResults?.getStringArrayList(SpeechRecognizer.RESULTS_RECOGNITION)?.firstOrNull() ?: ""
                    if (text.isNotBlank()) {
                        siriCaptionView?.text = "\"$text\""
                        resetSiriSilenceTimer()
                    }
                }
                override fun onResults(results: Bundle?) {
                    if (commandHandled) return
                    val text = results?.getStringArrayList(SpeechRecognizer.RESULTS_RECOGNITION)?.firstOrNull()?.trim() ?: ""
                    if (text.isBlank()) {
                        dismissSiriCircle(resumeWake = true)
                        return
                    }
                    commandHandled = true
                    siriCaptionView?.text = "\"$text\""
                    val handledDirectly = executeBackgroundCommandDirectly(text)
                    if (!handledDirectly) {
                        val execIntent = Intent(ACTION_EXEC_COMMAND).apply {
                            setPackage(packageName)
                            putExtra(EXTRA_COMMAND_TEXT, text)
                        }
                        sendBroadcast(execIntent)
                    }
                    mainHandler.postDelayed({ dismissSiriCircle(resumeWake = true) }, 1600)
                }
                override fun onError(error: Int) {
                    if (!commandHandled) {
                        dismissSiriCircle(resumeWake = true)
                    }
                }
                override fun onEvent(eventType: Int, params: Bundle?) {}
            })
            val intent = Intent(RecognizerIntent.ACTION_RECOGNIZE_SPEECH).apply {
                putExtra(RecognizerIntent.EXTRA_LANGUAGE_MODEL, RecognizerIntent.LANGUAGE_MODEL_FREE_FORM)
                putExtra(RecognizerIntent.EXTRA_LANGUAGE, "en-IN")
                putExtra(RecognizerIntent.EXTRA_PARTIAL_RESULTS, true)
                putExtra(RecognizerIntent.EXTRA_MAX_RESULTS, 1)
            }
            sr.startListening(intent)
        } catch (_: Exception) {
            dismissSiriCircle(resumeWake = true)
        }
        }, 250)
    }

    private fun executeBackgroundCommandDirectly(raw: String): Boolean {
        val lower = raw.lowercase().trim()
        try {
            // 1. Flashlight
            if (lower.contains("torch") || lower.contains("flashlight") || lower.contains("ટોર્ચ")) {
                val off = lower.contains("off") || lower.contains("બંધ")
                val cm = getSystemService(Context.CAMERA_SERVICE) as android.hardware.camera2.CameraManager
                val id = cm.cameraIdList.firstOrNull()
                if (id != null) {
                    cm.setTorchMode(id, !off)
                    tts?.speak(if (off) "Flashlight off" else "Flashlight on", TextToSpeech.QUEUE_FLUSH, null, null)
                    return true
                }
            }
            // 2. WhatsApp
            if (lower.contains("whatsapp") || lower.contains("વોટ્સએપ")) {
                val wa = packageManager.getLaunchIntentForPackage("com.whatsapp")
                    ?: packageManager.getLaunchIntentForPackage("com.whatsapp.w4b")
                if (wa != null) {
                    wa.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK)
                    startActivity(wa)
                    tts?.speak("Opening WhatsApp", TextToSpeech.QUEUE_FLUSH, null, null)
                    return true
                }
            }
            // 3. YouTube
            if (lower.contains("youtube") || lower.contains("યુટ્યુબ")) {
                val q = raw.replace(Regex("(?i)\\b(open|play|on|in|ma|par|youtube|song|video|vagad|chala|khol|kholo)\\b"), " ")
                    .replace(Regex("\\s+"), " ").trim()
                val intent = if (q.isNotEmpty()) {
                    Intent(Intent.ACTION_VIEW, android.net.Uri.parse("https://www.youtube.com/results?search_query=${android.net.Uri.encode(q)}")).apply {
                        setPackage("com.google.android.youtube")
                        addFlags(Intent.FLAG_ACTIVITY_NEW_TASK)
                    }
                } else {
                    packageManager.getLaunchIntentForPackage("com.google.android.youtube")?.apply {
                        addFlags(Intent.FLAG_ACTIVITY_NEW_TASK)
                    }
                }
                if (intent != null) {
                    startActivity(intent)
                    tts?.speak("Opening YouTube", TextToSpeech.QUEUE_FLUSH, null, null)
                    return true
                }
            }
            // 4. Wi-Fi / Bluetooth / Settings
            if (lower.contains("wifi") || lower.contains("wi-fi")) {
                startActivity(Intent(Settings.ACTION_WIFI_SETTINGS).apply { addFlags(Intent.FLAG_ACTIVITY_NEW_TASK) })
                return true
            }
            if (lower.contains("bluetooth")) {
                startActivity(Intent(Settings.ACTION_BLUETOOTH_SETTINGS).apply { addFlags(Intent.FLAG_ACTIVITY_NEW_TASK) })
                return true
            }
            // 5. Google Search
            if (lower.startsWith("search ") || lower.contains("google")) {
                val q = raw.replace(Regex("(?i)\\b(search|google|for|on|in|ma|par)\\b"), " ").trim()
                if (q.isNotEmpty()) {
                    startActivity(Intent(Intent.ACTION_VIEW, android.net.Uri.parse("https://www.google.com/search?q=${android.net.Uri.encode(q)}")).apply {
                        addFlags(Intent.FLAG_ACTIVITY_NEW_TASK)
                    })
                    return true
                }
            }
            // 6. Maps Navigation
            if (lower.contains("navigate") || lower.contains("maps") || lower.contains("rasto")) {
                val dest = raw.replace(Regex("(?i)\\b(navigate|to|maps|rasto|batav|show)\\b"), " ").trim()
                if (dest.isNotEmpty()) {
                    startActivity(Intent(Intent.ACTION_VIEW, android.net.Uri.parse("google.navigation:q=${android.net.Uri.encode(dest)}")).apply {
                        addFlags(Intent.FLAG_ACTIVITY_NEW_TASK)
                    })
                    return true
                }
            }
            // 7. Generic Open App ("open <app>" / "<app> kholo")
            if (lower.startsWith("open ") || lower.contains("khol") || lower.contains("ખોલ")) {
                val query = lower.replace(Regex("(open|launch|kholo|khol|ખોલો|ખોલ|app)"), "").trim()
                if (query.isNotEmpty()) {
                    val mainIntent = Intent(Intent.ACTION_MAIN, null).apply { addCategory(Intent.CATEGORY_LAUNCHER) }
                    for (ri in packageManager.queryIntentActivities(mainIntent, 0)) {
                        val label = ri.loadLabel(packageManager).toString().lowercase()
                        if (label.contains(query) || ri.activityInfo.packageName.lowercase().contains(query)) {
                            val launch = packageManager.getLaunchIntentForPackage(ri.activityInfo.packageName)
                            if (launch != null) {
                                launch.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK)
                                startActivity(launch)
                                tts?.speak("Opening ${ri.loadLabel(packageManager)}", TextToSpeech.QUEUE_FLUSH, null, null)
                                return true
                            }
                        }
                    }
                }
            }
        } catch (_: Exception) {}
        return false
    }

    private fun resetSiriSilenceTimer() {
        siriSilenceRunnable?.let { mainHandler.removeCallbacks(it) }
        val r = Runnable { dismissSiriCircle(resumeWake = true) }
        siriSilenceRunnable = r
        mainHandler.postDelayed(r, 7000)
    }

    private fun dismissSiriCircle(resumeWake: Boolean) {
        siriSilenceRunnable?.let { mainHandler.removeCallbacks(it) }
        siriSilenceRunnable = null
        siriPulseAnimator?.cancel()
        siriPulseAnimator = null
        siriOverlayView?.let { v ->
            try { windowManager?.removeView(v) } catch (_: Exception) {}
        }
        siriOverlayView = null
        siriCircleView = null
        siriCaptionView = null
        try {
            speechRecognizer?.cancel()
            speechRecognizer?.destroy()
        } catch (_: Exception) {}
        speechRecognizer = null
        if (resumeWake) {
            startWakeListener()
        }
    }

    private fun ensureForeground(includeMic: Boolean = false) {
        if (isForegroundStarted && !includeMic) return
        val nm = getSystemService(Context.NOTIFICATION_SERVICE) as NotificationManager
        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.O) {
            val channel = NotificationChannel(
                CHANNEL_ID,
                "UGI Dynamic Island",
                NotificationManager.IMPORTANCE_LOW
            ).apply {
                setShowBadge(false)
                description = "Keeps UGI Dynamic Island active when minimized"
            }
            nm.createNotificationChannel(channel)
        }

        val openIntent = Intent(this, MainActivity::class.java).apply {
            addFlags(Intent.FLAG_ACTIVITY_NEW_TASK or Intent.FLAG_ACTIVITY_SINGLE_TOP or Intent.FLAG_ACTIVITY_REORDER_TO_FRONT)
        }
        val pi = PendingIntent.getActivity(
            this, 0, openIntent,
            PendingIntent.FLAG_UPDATE_CURRENT or PendingIntent.FLAG_IMMUTABLE
        )

        val builder = if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.O) {
            Notification.Builder(this, CHANNEL_ID)
        } else {
            @Suppress("DEPRECATION")
            Notification.Builder(this)
        }

        val notification = builder
            .setContentTitle("PENTHER Dynamic Island")
            .setContentText("Tap Dynamic Island to open PENTHER")
            .setSmallIcon(R.mipmap.ic_launcher)
            .setContentIntent(pi)
            .setOngoing(true)
            .build()

        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.Q) {
            val fgsType = if (includeMic && Build.VERSION.SDK_INT >= Build.VERSION_CODES.R) {
                ServiceInfo.FOREGROUND_SERVICE_TYPE_SPECIAL_USE or ServiceInfo.FOREGROUND_SERVICE_TYPE_MICROPHONE
            } else {
                ServiceInfo.FOREGROUND_SERVICE_TYPE_SPECIAL_USE
            }
            try {
                startForeground(NOTIF_ID, notification, fgsType)
            } catch (_: SecurityException) {
                // Fallback to SPECIAL_USE if Android 14/15 restricts background MICROPHONE FGS
                try {
                    startForeground(NOTIF_ID, notification, ServiceInfo.FOREGROUND_SERVICE_TYPE_SPECIAL_USE)
                } catch (_: Exception) {}
            }
        } else {
            startForeground(NOTIF_ID, notification)
        }
        isForegroundStarted = true
    }

    private fun dp(value: Int): Int {
        return TypedValue.applyDimension(
            TypedValue.COMPLEX_UNIT_DIP,
            value.toFloat(),
            resources.displayMetrics
        ).toInt()
    }

    private fun modeAccentColor(mode: String): Int {
        return when (mode.lowercase()) {
            "driving" -> Color.parseColor("#34D399") // Emerald
            "sleep" -> Color.parseColor("#A78BFA")   // Purple
            "meeting" -> Color.parseColor("#FBBF24") // Amber
            "timer" -> Color.parseColor("#FB923C")   // Orange
            "listening" -> Color.parseColor("#38BDF8") // Cyan
            else -> Color.parseColor("#34D399")
        }
    }

    private fun showIslandView(status: String, subtitle: String = "", mode: String = "idle") {
        if (windowManager == null) {
            windowManager = getSystemService(Context.WINDOW_SERVICE) as WindowManager
        }

        val displayLine = if (subtitle.isNotBlank()) "● $status • $subtitle" else "● $status"
        val accent = modeAccentColor(mode)

        if (islandView != null) {
            statusTextView?.text = displayLine
            statusTextView?.setTextColor(accent)
            islandView?.visibility = View.VISIBLE
            return
        }

        val pillBg = GradientDrawable().apply {
            shape = GradientDrawable.RECTANGLE
            cornerRadius = dp(24).toFloat()
            setColor(Color.parseColor("#F5090B10"))
            setStroke(dp(1), Color.parseColor("#4438BDF8"))
        }

        val container = LinearLayout(this).apply {
            orientation = LinearLayout.VERTICAL
            gravity = Gravity.CENTER_HORIZONTAL
            background = pillBg
            setPadding(dp(12), dp(7), dp(14), dp(7))
            elevation = dp(12).toFloat()
        }

        val topRow = LinearLayout(this).apply {
            orientation = LinearLayout.HORIZONTAL
            gravity = Gravity.CENTER_VERTICAL
        }

        val iconView = ImageView(this).apply {
            setImageResource(R.mipmap.ic_launcher)
            layoutParams = LinearLayout.LayoutParams(dp(22), dp(22)).apply {
                marginEnd = dp(8)
            }
        }
        topRow.addView(iconView)

        val titleView = TextView(this).apply {
            text = "PENTHER"
            setTextColor(Color.WHITE)
            setTextSize(TypedValue.COMPLEX_UNIT_SP, 12.5f)
            typeface = Typeface.create("sans-serif-medium", Typeface.BOLD)
            layoutParams = LinearLayout.LayoutParams(
                LinearLayout.LayoutParams.WRAP_CONTENT,
                LinearLayout.LayoutParams.WRAP_CONTENT
            ).apply {
                marginEnd = dp(8)
            }
        }
        topRow.addView(titleView)

        val statusView = TextView(this).apply {
            text = displayLine
            setTextColor(accent)
            setTextSize(TypedValue.COMPLEX_UNIT_SP, 11.5f)
            typeface = Typeface.create("sans-serif", Typeface.BOLD)
            layoutParams = LinearLayout.LayoutParams(
                LinearLayout.LayoutParams.WRAP_CONTENT,
                LinearLayout.LayoutParams.WRAP_CONTENT
            ).apply {
                marginEnd = dp(8)
            }
        }
        topRow.addView(statusView)
        statusTextView = statusView

        val expandView = TextView(this).apply {
            text = "⚡"
            setTextColor(Color.parseColor("#5EEBFF"))
            setTextSize(TypedValue.COMPLEX_UNIT_SP, 12f)
            typeface = Typeface.DEFAULT_BOLD
        }
        topRow.addView(expandView)
        container.addView(topRow)

        val quickRow = LinearLayout(this).apply {
            orientation = LinearLayout.HORIZONTAL
            gravity = Gravity.CENTER
            visibility = View.GONE
            setPadding(0, dp(8), 0, dp(2))
        }
        fun addQuickBtn(label: String, onClick: () -> Unit) {
            val btn = TextView(this).apply {
                text = label
                setTextColor(Color.parseColor("#EAF6FF"))
                setTextSize(TypedValue.COMPLEX_UNIT_SP, 11f)
                typeface = Typeface.DEFAULT_BOLD
                setPadding(dp(9), dp(4), dp(9), dp(4))
                background = GradientDrawable().apply {
                    cornerRadius = dp(12).toFloat()
                    setColor(Color.parseColor("#2238BDF8"))
                    setStroke(dp(1), Color.parseColor("#555EEBFF"))
                }
                layoutParams = LinearLayout.LayoutParams(
                    LinearLayout.LayoutParams.WRAP_CONTENT,
                    LinearLayout.LayoutParams.WRAP_CONTENT
                ).apply { marginEnd = dp(6) }
                setOnClickListener { onClick() }
            }
            quickRow.addView(btn)
        }
        addQuickBtn("🎙 Mic") {
            quickRow.visibility = View.GONE
            showSiriCircleOverlay()
            speakAndListenInOverlay()
        }
        addQuickBtn("🔦 Torch") {
            try {
                val cm = getSystemService(Context.CAMERA_SERVICE) as android.hardware.camera2.CameraManager
                val id = cm.cameraIdList.firstOrNull()
                if (id != null) {
                    torchQuickOn = !torchQuickOn
                    cm.setTorchMode(id, torchQuickOn)
                }
            } catch (_: Exception) {}
        }
        addQuickBtn("💬 WA") {
            quickRow.visibility = View.GONE
            val wa = packageManager.getLaunchIntentForPackage("com.whatsapp")
                ?: packageManager.getLaunchIntentForPackage("com.whatsapp.w4b")
            if (wa != null) {
                wa.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK)
                startActivity(wa)
            }
        }
        addQuickBtn("↗ App") {
            openMainApp()
        }
        container.addView(quickRow)
        quickMenuRow = quickRow

        val overlayType = if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.O) {
            WindowManager.LayoutParams.TYPE_APPLICATION_OVERLAY
        } else {
            @Suppress("DEPRECATION")
            WindowManager.LayoutParams.TYPE_PHONE
        }

        val params = WindowManager.LayoutParams(
            WindowManager.LayoutParams.WRAP_CONTENT,
            WindowManager.LayoutParams.WRAP_CONTENT,
            overlayType,
            WindowManager.LayoutParams.FLAG_NOT_FOCUSABLE or WindowManager.LayoutParams.FLAG_LAYOUT_IN_SCREEN,
            PixelFormat.TRANSLUCENT
        ).apply {
            gravity = Gravity.TOP or Gravity.CENTER_HORIZONTAL
            x = 0
            y = dp(10)
        }

        var startX = 0
        var startY = 0
        var touchX = 0f
        var touchY = 0f
        var moved = false

        container.setOnTouchListener { _, event ->
            when (event.action) {
                MotionEvent.ACTION_DOWN -> {
                    startX = params.x
                    startY = params.y
                    touchX = event.rawX
                    touchY = event.rawY
                    moved = false
                    true
                }
                MotionEvent.ACTION_MOVE -> {
                    val dx = (event.rawX - touchX).toInt()
                    val dy = (event.rawY - touchY).toInt()
                    if (abs(dx) > 10 || abs(dy) > 10) {
                        moved = true
                        params.x = startX + dx
                        params.y = (startY + dy).coerceAtLeast(dp(4))
                        windowManager?.updateViewLayout(container, params)
                    }
                    true
                }
                MotionEvent.ACTION_UP -> {
                    if (!moved) {
                        quickMenuRow?.visibility = if (quickMenuRow?.visibility == View.VISIBLE) {
                            View.GONE
                        } else {
                            View.VISIBLE
                        }
                    }
                    true
                }
                else -> false
            }
        }

        windowManager?.addView(container, params)
        islandView = container
        layoutParams = params
    }

    private fun openMainApp() {
        removeIslandView()
        val intent = Intent(this, MainActivity::class.java).apply {
            addFlags(
                Intent.FLAG_ACTIVITY_NEW_TASK
                    or Intent.FLAG_ACTIVITY_REORDER_TO_FRONT
                    or Intent.FLAG_ACTIVITY_SINGLE_TOP
            )
        }
        startActivity(intent)
    }

    private fun removeIslandView() {
        islandView?.let { v ->
            try {
                windowManager?.removeView(v)
            } catch (_: Exception) {
            }
        }
        islandView = null
        quickMenuRow = null
        statusTextView = null
    }

    override fun onDestroy() {
        dismissSiriCircle(resumeWake = false)
        stopWakeListener()
        try { tts?.shutdown() } catch (_: Exception) {}
        removeIslandView()
        super.onDestroy()
    }
}

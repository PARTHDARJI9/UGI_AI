package com.ugi.ai.ugi_mobile

import android.content.Intent
import android.net.Uri
import android.os.Build
import android.provider.Settings
import io.flutter.embedding.android.FlutterActivity
import io.flutter.embedding.engine.FlutterEngine
import io.flutter.plugin.common.MethodChannel

class MainActivity : FlutterActivity() {
    private val channelName = "com.ugi.ai.ugi_mobile/dynamic_island"

    override fun configureFlutterEngine(flutterEngine: FlutterEngine) {
        super.configureFlutterEngine(flutterEngine)

        MethodChannel(flutterEngine.dartExecutor.binaryMessenger, channelName)
            .setMethodCallHandler { call, result ->
                when (call.method) {
                    "hasOverlayPermission" -> {
                        result.success(Settings.canDrawOverlays(this))
                    }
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
                        if (Settings.canDrawOverlays(this)) {
                            val intent = Intent(this, DynamicIslandService::class.java).apply {
                                action = DynamicIslandService.ACTION_SHOW
                                putExtra(DynamicIslandService.EXTRA_STATUS, status)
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
                    "powerOffApp" -> {
                        val intent = Intent(this, DynamicIslandService::class.java).apply {
                            action = DynamicIslandService.ACTION_STOP
                        }
                        startService(intent)
                        finishAndRemoveTask()
                        result.success(true)
                    }
                    else -> result.notImplemented()
                }
            }
    }
}

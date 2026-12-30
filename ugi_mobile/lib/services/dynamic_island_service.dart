import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:flutter_secure_storage/flutter_secure_storage.dart';
import '../core/ugi_core.dart';
import 'device_intelligence_service.dart';
import 'pc_connection_service.dart';
import 'voice_service.dart';

class DynamicIslandBridge with WidgetsBindingObserver {
  static final DynamicIslandBridge _instance = DynamicIslandBridge._internal();
  factory DynamicIslandBridge() => _instance;
  DynamicIslandBridge._internal();

  static const MethodChannel _channel = MethodChannel('com.ugi.ai.ugi_mobile/dynamic_island');
  static const String _prefFloatingAvatar = 'floating_ai_avatar_enabled';
  static const String _prefSmartNotify = 'smart_notifications_enabled';
  static const FlutterSecureStorage _storage = FlutterSecureStorage();

  bool _initialized = false;
  bool isPoweredOff = false;
  bool floatingAvatarEnabled = false;
  bool smartNotificationsEnabled = true;
  bool _suppressNextIsland = false;
  String _liveStatus = '';
  String _liveSubtitle = '';
  String _liveMode = 'idle';

  void setLiveActivity({required String status, String subtitle = '', String mode = 'idle'}) {
    _liveStatus = status;
    _liveSubtitle = subtitle;
    _liveMode = mode;
  }

  void clearLiveActivity() {
    _liveStatus = '';
    _liveSubtitle = '';
    _liveMode = 'idle';
  }

  void initialize() {
    if (_initialized) return;
    _initialized = true;
    WidgetsBinding.instance.addObserver(this);
    _loadFloatingAvatarPref();
    _channel.setMethodCallHandler((call) async {
      if (call.method == 'onWakeTriggered') {
        VoiceService().onWakeWordDetected?.call();
      } else if (call.method == 'onBackgroundCommand') {
        final cmd = (call.arguments as String? ?? '').trim();
        if (cmd.isNotEmpty) {
          await UgiCore().processUserInput(cmd);
        }
      }
      return null;
    });
  }

  Future<void> prepareBackgroundWake() async {
    if (isPoweredOff) return;
    try {
      await _channel.invokeMethod('prepareBackgroundWake');
    } catch (_) {}
  }

  Future<void> startBackgroundWake() async {
    if (isPoweredOff) return;
    try {
      await _channel.invokeMethod('startBackgroundWake');
    } catch (_) {}
  }

  Future<void> stopBackgroundWake() async {
    try {
      await _channel.invokeMethod('stopBackgroundWake');
    } catch (_) {}
  }

  Future<bool> consumePendingWake() async {
    try {
      return await _channel.invokeMethod<bool>('consumePendingWake') ?? false;
    } catch (_) {
      return false;
    }
  }

  Future<bool> hasOverlayPermission() async {
    try {
      return await _channel.invokeMethod<bool>('hasOverlayPermission') ?? false;
    } catch (_) {
      return false;
    }
  }

  Future<void> requestOverlayPermission() async {
    try {
      await _channel.invokeMethod('requestOverlayPermission');
    } catch (_) {}
  }

  Future<void> showIsland({
    String status = 'Ready',
    String subtitle = '',
    String mode = 'idle',
  }) async {
    if (isPoweredOff) return;
    try {
      await _channel.invokeMethod('showIsland', {
        'status': status,
        'subtitle': subtitle,
        'mode': mode,
      });
    } catch (_) {}
  }

  Future<void> _loadFloatingAvatarPref() async {
    try {
      final val = await _storage.read(key: _prefFloatingAvatar);
      floatingAvatarEnabled = val == 'true';
      final snVal = await _storage.read(key: _prefSmartNotify);
      smartNotificationsEnabled = snVal == null ? true : snVal == 'true';
      if (floatingAvatarEnabled && !isPoweredOff) {
        await showFloatingAvatar();
      }
    } catch (_) {}
  }

  Future<void> setSmartNotificationsEnabled(bool enabled) async {
    smartNotificationsEnabled = enabled;
    try {
      await _storage.write(key: _prefSmartNotify, value: enabled ? 'true' : 'false');
    } catch (_) {}
  }

  Future<bool> showSmartNotification({
    String title = 'PENTHER AI',
    required String message,
  }) async {
    if (isPoweredOff || !smartNotificationsEnabled || message.trim().isEmpty) {
      return false;
    }
    try {
      return await _channel.invokeMethod<bool>('showSmartNotification', {
            'title': title,
            'message': message,
          }) ??
          false;
    } catch (_) {
      return false;
    }
  }

  Future<bool> showFloatingAvatar() async {
    if (isPoweredOff) return false;
    try {
      return await _channel.invokeMethod<bool>('showFloatingAvatar') ?? false;
    } catch (_) {
      return false;
    }
  }

  Future<void> hideFloatingAvatar() async {
    try {
      await _channel.invokeMethod('hideFloatingAvatar');
    } catch (_) {}
  }

  Future<bool> isScreenReaderEnabled() async {
    try {
      return await _channel.invokeMethod<bool>('isScreenReaderEnabled') ?? false;
    } catch (_) {
      return false;
    }
  }

  Future<void> openScreenReaderSettings() async {
    try {
      await _channel.invokeMethod('openScreenReaderSettings');
    } catch (_) {}
  }

  Future<Map<String, dynamic>> getCurrentScreenContext() async {
    try {
      final res = await _channel.invokeMapMethod<String, dynamic>('getCurrentScreenContext');
      return res ?? const {'enabled': false};
    } catch (_) {
      return const {'enabled': false};
    }
  }

  Future<List<String>> inspectFormFields() async {
    try {
      final list = await _channel.invokeListMethod<String>('inspectFormFields');
      return list ?? const [];
    } catch (_) {
      return const [];
    }
  }

  Future<bool> fillFormField({String? fieldHint, required String value}) async {
    try {
      return await _channel.invokeMethod<bool>('fillFormField', {
            'fieldHint': fieldHint,
            'value': value,
          }) ??
          false;
    } catch (_) {
      return false;
    }
  }

  Future<bool> clickScreenButton(String buttonText) async {
    try {
      return await _channel.invokeMethod<bool>('clickScreenButton', {
            'buttonText': buttonText,
          }) ??
          false;
    } catch (_) {
      return false;
    }
  }

  Future<bool> setFloatingAvatarEnabled(bool enabled) async {
    if (enabled) {
      final ok = await hasOverlayPermission();
      if (!ok) {
        await requestOverlayPermission();
        return false;
      }
    }
    floatingAvatarEnabled = enabled;
    try {
      await _storage.write(key: _prefFloatingAvatar, value: enabled ? 'true' : 'false');
    } catch (_) {}
    if (enabled) {
      return await showFloatingAvatar();
    } else {
      await hideFloatingAvatar();
      return true;
    }
  }

  Future<void> hideIsland() async {
    try {
      await _channel.invokeMethod('hideIsland');
    } catch (_) {}
  }

  Future<void> powerOffApp({bool keepWake = false}) async {
    isPoweredOff = !keepWake;
    _suppressNextIsland = keepWake;
    try {
      await VoiceService().stopWakeWordListening();
      await VoiceService().stopListening();
      await VoiceService().stopSpeaking();
      await hideIsland();
      if (!keepWake) {
        await hideFloatingAvatar();
        DeviceIntelligenceService().dispose();
        PcConnectionService().disconnect();
      } else {
        await VoiceService().setWakeWordEnabled(true);
        await prepareBackgroundWake();
      }
    } catch (_) {}

    try {
      await _channel.invokeMethod('powerOffApp', {'keepWake': keepWake});
    } catch (_) {
      await SystemNavigator.pop();
    }
  }

  @override
  void didChangeAppLifecycleState(AppLifecycleState state) {
    if (isPoweredOff) return;
    if (state == AppLifecycleState.paused || state == AppLifecycleState.hidden) {
      if (!_suppressNextIsland && _liveStatus.isNotEmpty) {
        showIsland(status: _liveStatus, subtitle: _liveSubtitle, mode: _liveMode);
      }
      if (floatingAvatarEnabled) {
        showFloatingAvatar();
      }
      if (VoiceService().wakeWordEnabled) {
        VoiceService().stopWakeWordListening().then((_) => startBackgroundWake());
      }
    } else if (state == AppLifecycleState.resumed) {
      _suppressNextIsland = false;
      hideIsland();
      stopBackgroundWake().then((_) => VoiceService().resumeWakeWordIfEnabled());
    }
  }
}

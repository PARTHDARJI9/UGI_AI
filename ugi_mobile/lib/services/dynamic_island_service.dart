import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import '../core/ugi_core.dart';
import 'device_intelligence_service.dart';
import 'pc_connection_service.dart';
import 'voice_service.dart';

class DynamicIslandBridge with WidgetsBindingObserver {
  static final DynamicIslandBridge _instance = DynamicIslandBridge._internal();
  factory DynamicIslandBridge() => _instance;
  DynamicIslandBridge._internal();

  static const MethodChannel _channel = MethodChannel('com.ugi.ai.ugi_mobile/dynamic_island');

  bool _initialized = false;
  bool isPoweredOff = false;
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

  Future<void> hideIsland() async {
    try {
      await _channel.invokeMethod('hideIsland');
    } catch (_) {}
  }

  Future<void> powerOffApp() async {
    final keepWake = VoiceService().wakeWordEnabled;
    if (!keepWake) {
      isPoweredOff = true;
    }
    try {
      await VoiceService().stopListening();
      await VoiceService().stopSpeaking();
      if (!keepWake) {
        DeviceIntelligenceService().dispose();
        PcConnectionService().disconnect();
      } else {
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
      final bat = DeviceIntelligenceService().currentTelemetry.batteryLevel;
      final isListening = VoiceService().state.name == 'listening';
      final statusText = _liveStatus.isNotEmpty
          ? _liveStatus
          : (isListening ? 'Listening' : 'Ready');
      final subText = _liveSubtitle.isNotEmpty ? _liveSubtitle : '🔋 $bat%';
      final mode = _liveStatus.isNotEmpty ? _liveMode : (isListening ? 'listening' : 'idle');
      showIsland(status: statusText, subtitle: subText, mode: mode);
      if (VoiceService().wakeWordEnabled) {
        VoiceService().stopWakeWordListening().then((_) => startBackgroundWake());
      }
    } else if (state == AppLifecycleState.resumed) {
      hideIsland();
      stopBackgroundWake().then((_) => VoiceService().resumeWakeWordIfEnabled());
    }
  }
}

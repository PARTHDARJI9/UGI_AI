import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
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

  void initialize() {
    if (_initialized) return;
    _initialized = true;
    WidgetsBinding.instance.addObserver(this);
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

  Future<void> showIsland({String status = 'Ready'}) async {
    if (isPoweredOff) return;
    try {
      await _channel.invokeMethod('showIsland', {'status': status});
    } catch (_) {}
  }

  Future<void> hideIsland() async {
    try {
      await _channel.invokeMethod('hideIsland');
    } catch (_) {}
  }

  Future<void> powerOffApp() async {
    isPoweredOff = true;
    try {
      await VoiceService().stopListening();
      await VoiceService().stopSpeaking();
      DeviceIntelligenceService().dispose();
      PcConnectionService().disconnect();
    } catch (_) {}

    try {
      await _channel.invokeMethod('powerOffApp');
    } catch (_) {
      await SystemNavigator.pop();
    }
  }

  @override
  void didChangeAppLifecycleState(AppLifecycleState state) {
    if (isPoweredOff) return;
    if (state == AppLifecycleState.paused || state == AppLifecycleState.hidden) {
      final statusText = VoiceService().state.name == 'listening' ? 'Listening' : 'Ready';
      showIsland(status: statusText);
    } else if (state == AppLifecycleState.resumed) {
      hideIsland();
    }
  }
}

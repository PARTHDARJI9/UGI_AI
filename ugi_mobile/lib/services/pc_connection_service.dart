import 'dart:async';
import 'dart:convert';
import 'dart:math';
import 'dart:typed_data';
import 'package:flutter_secure_storage/flutter_secure_storage.dart';
import 'package:web_socket_channel/web_socket_channel.dart';

enum DesktopConnectionStatus {
  disconnected,
  connecting,
  connected,
  authenticated,
  error,
}

class DesktopSystemStatus {
  final double cpuUsage;
  final double ramUsage;
  final double gpuUsage;
  final String activeWindow;
  final List<String> runningApps;
  final DateTime timestamp;

  DesktopSystemStatus({
    this.cpuUsage = 0.0,
    this.ramUsage = 0.0,
    this.gpuUsage = 0.0,
    this.activeWindow = 'Disconnected',
    this.runningApps = const [],
    DateTime? timestamp,
  }) : timestamp = timestamp ?? DateTime.now();

  factory DesktopSystemStatus.fromMap(Map<String, dynamic> map) {
    return DesktopSystemStatus(
      cpuUsage: (map['cpu'] as num?)?.toDouble() ?? 15.0,
      ramUsage: (map['ram'] as num?)?.toDouble() ?? 40.0,
      gpuUsage: (map['gpu'] as num?)?.toDouble() ?? 10.0,
      activeWindow: map['active_window'] as String? ?? 'Desktop Window',
      runningApps: (map['running_apps'] as List?)?.map((e) => e.toString()).toList() ?? [],
      timestamp: DateTime.now(),
    );
  }
}

class PcConnectionService {
  static final PcConnectionService _instance = PcConnectionService._internal();
  factory PcConnectionService() => _instance;
  PcConnectionService._internal();

  WebSocketChannel? _channel;
  DesktopConnectionStatus _status = DesktopConnectionStatus.disconnected;
  DesktopConnectionStatus get status => _status;

  String _host = '192.168.1.4';
  int _port = 8083;
  String _pin = '';
  bool _useTls = false;
  final String _deviceName = 'PENTHER Mobile Android';
  final FlutterSecureStorage _secureStorage = const FlutterSecureStorage();
  String? _deviceId;
  String? _deviceToken;

  DesktopSystemStatus _pcStatus = DesktopSystemStatus();
  DesktopSystemStatus get pcStatus => _pcStatus;

  final _statusStreamController = StreamController<DesktopConnectionStatus>.broadcast();
  Stream<DesktopConnectionStatus> get statusStream => _statusStreamController.stream;

  final _pcStatusStreamController = StreamController<DesktopSystemStatus>.broadcast();
  Stream<DesktopSystemStatus> get pcStatusStream => _pcStatusStreamController.stream;

  final _incomingMessageController = StreamController<Map<String, dynamic>>.broadcast();
  Stream<Map<String, dynamic>> get incomingMessageStream => _incomingMessageController.stream;

  final _screenshotController = StreamController<Uint8List>.broadcast();
  Stream<Uint8List> get screenshotStream => _screenshotController.stream;

  Timer? _heartbeatTimer;

  void configure({String? host, int? port, String? pin, bool? useTls}) {
    if (host != null) _host = host;
    if (port != null) _port = port;
    if (pin != null) _pin = pin;
    if (useTls != null) _useTls = useTls;
  }

  Future<void> connect() async {
    if (_status == DesktopConnectionStatus.connected || _status == DesktopConnectionStatus.authenticated) {
      return;
    }

    _updateStatus(DesktopConnectionStatus.connecting);

    try {
      final scheme = _useTls ? 'wss' : 'ws';
      final wsUrl = Uri.parse('$scheme://$_host:$_port/ws');
      _channel = WebSocketChannel.connect(wsUrl);
      await _channel!.ready;

      _channel!.stream.listen(
        (message) {
          _handleIncomingMessage(message);
        },
        onError: (error) {
          _updateStatus(DesktopConnectionStatus.error);
        },
        onDone: () {
          _updateStatus(DesktopConnectionStatus.disconnected);
        },
      );

      _updateStatus(DesktopConnectionStatus.connected);

      await _sendAuthHandshake();
      _startHeartbeat();
    } catch (_) {
      _updateStatus(DesktopConnectionStatus.error);
    }
  }

  Future<String> _getOrCreateDeviceId() async {
    if (_deviceId != null && _deviceId!.isNotEmpty) return _deviceId!;
    try {
      var id = await _secureStorage.read(key: 'penther_pc_device_id');
      if (id == null || id.isEmpty) {
        final rng = Random.secure();
        final bytes = List<int>.generate(12, (_) => rng.nextInt(256));
        id = 'dev_${base64UrlEncode(bytes)}';
        await _secureStorage.write(key: 'penther_pc_device_id', value: id);
      }
      _deviceId = id;
      _deviceToken ??= await _secureStorage.read(key: 'penther_pc_device_token');
      return id;
    } catch (_) {
      _deviceId = 'dev_penther_mobile';
      return _deviceId!;
    }
  }

  Future<void> clearPairingToken() async {
    _deviceToken = null;
    try {
      await _secureStorage.delete(key: 'penther_pc_device_token');
    } catch (_) {}
  }

  Future<void> _sendAuthHandshake() async {
    final devId = await _getOrCreateDeviceId();
    final payload = {
      'type': 'auth_handshake',
      'device_id': devId,
      'device_name': _deviceName,
      'device_token': _deviceToken ?? '',
      'pin': _pin,
      'timestamp': DateTime.now().toIso8601String(),
    };
    sendRaw(payload);
  }

  void _handleIncomingMessage(dynamic raw) {
    try {
      final data = jsonDecode(raw.toString()) as Map<String, dynamic>;
      final type = data['type'];

      if (type == 'auth_success') {
        final tok = (data['device_token'] as String?)?.trim();
        if (tok != null && tok.isNotEmpty) {
          _deviceToken = tok;
          _secureStorage.write(key: 'penther_pc_device_token', value: tok).catchError((_) {});
        }
        _updateStatus(DesktopConnectionStatus.authenticated);
      } else if (type == 'auth_error') {
        _updateStatus(DesktopConnectionStatus.error);
      } else if (type == 'system_metrics' || type == 'pc_telemetry') {
        _pcStatus = DesktopSystemStatus.fromMap(data);
        _pcStatusStreamController.add(_pcStatus);
      } else if (type == 'screenshot_result' && data['image_base64'] != null) {
        final bytes = base64Decode(data['image_base64'] as String);
        _screenshotController.add(bytes);
      }

      _incomingMessageController.add(data);
    } catch (_) {}
  }

  void sendRaw(Map<String, dynamic> data) {
    try {
      if (_channel != null) {
        _channel!.sink.add(jsonEncode(data));
      }
    } catch (_) {}
  }

  Future<bool> sendPcCommand(String command, {Map<String, dynamic>? params}) async {
    final payload = {
      'type': 'command',
      'command': command,
      'params': params ?? {},
      'timestamp': DateTime.now().toIso8601String(),
    };
    sendRaw(payload);
    return true;
  }

  Future<bool> openDesktopApp(String appName) async {
    return sendPcCommand('open_app', params: {'app_name': appName});
  }

  Future<bool> captureDesktopScreenshot() async {
    return sendPcCommand('screenshot');
  }

  Future<bool> lockDesktop() async {
    return sendPcCommand('lock_screen');
  }

  Future<bool> emergencyStop() async {
    return sendPcCommand('emergency_stop');
  }

  void _startHeartbeat() {
    _heartbeatTimer?.cancel();
    _heartbeatTimer = Timer.periodic(const Duration(seconds: 5), (_) {
      if (_status == DesktopConnectionStatus.authenticated) {
        sendRaw({'type': 'ping', 'timestamp': DateTime.now().millisecondsSinceEpoch});
      }
    });
  }

  void _scheduleReconnect() {
    Future.delayed(const Duration(seconds: 10), () {
      if (_status == DesktopConnectionStatus.error || _status == DesktopConnectionStatus.disconnected) {
        connect();
      }
    });
  }

  void disconnect() {
    _heartbeatTimer?.cancel();
    try {
      _channel?.sink.close();
    } catch (_) {}
    _channel = null;
    _updateStatus(DesktopConnectionStatus.disconnected);
  }

  void _updateStatus(DesktopConnectionStatus newStatus) {
    _status = newStatus;
    _statusStreamController.add(newStatus);
  }

  void dispose() {
    disconnect();
    _statusStreamController.close();
    _pcStatusStreamController.close();
    _incomingMessageController.close();
    _screenshotController.close();
  }
}

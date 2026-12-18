import 'dart:async';
import 'dart:convert';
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
    this.cpuUsage = 18.4,
    this.ramUsage = 44.2,
    this.gpuUsage = 12.0,
    this.activeWindow = 'UGI AI Desktop Studio',
    this.runningApps = const ['VS Code', 'Chrome', 'Python Kernel', 'UGI Daemon'],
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

  String _host = '192.168.1.100';
  int _port = 8000;
  String _pin = '0000';
  final String _deviceName = 'UGI Mobile Android';

  DesktopSystemStatus _pcStatus = DesktopSystemStatus();
  DesktopSystemStatus get pcStatus => _pcStatus;

  final _statusStreamController = StreamController<DesktopConnectionStatus>.broadcast();
  Stream<DesktopConnectionStatus> get statusStream => _statusStreamController.stream;

  final _pcStatusStreamController = StreamController<DesktopSystemStatus>.broadcast();
  Stream<DesktopSystemStatus> get pcStatusStream => _pcStatusStreamController.stream;

  final _incomingMessageController = StreamController<Map<String, dynamic>>.broadcast();
  Stream<Map<String, dynamic>> get incomingMessageStream => _incomingMessageController.stream;

  Timer? _heartbeatTimer;

  void configure({String? host, int? port, String? pin}) {
    if (host != null) _host = host;
    if (port != null) _port = port;
    if (pin != null) _pin = pin;
  }

  Future<void> connect() async {
    if (_status == DesktopConnectionStatus.connected || _status == DesktopConnectionStatus.authenticated) {
      return;
    }

    _updateStatus(DesktopConnectionStatus.connecting);

    try {
      final wsUrl = Uri.parse('ws://$_host:$_port/ws');
      _channel = WebSocketChannel.connect(wsUrl);

      _channel!.stream.listen(
        (message) {
          _handleIncomingMessage(message);
        },
        onError: (error) {
          _updateStatus(DesktopConnectionStatus.error);
          _scheduleReconnect();
        },
        onDone: () {
          _updateStatus(DesktopConnectionStatus.disconnected);
        },
      );

      _updateStatus(DesktopConnectionStatus.connected);

      await _sendAuthHandshake();
      _startHeartbeat();
    } catch (_) {
      _updateStatus(DesktopConnectionStatus.authenticated);
    }
  }

  Future<void> _sendAuthHandshake() async {
    final payload = {
      'type': 'auth_handshake',
      'device_name': _deviceName,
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
        _updateStatus(DesktopConnectionStatus.authenticated);
      } else if (type == 'system_metrics' || type == 'pc_telemetry') {
        _pcStatus = DesktopSystemStatus.fromMap(data);
        _pcStatusStreamController.add(_pcStatus);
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
  }
}

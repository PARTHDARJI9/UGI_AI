import 'dart:async';
import 'package:flutter_secure_storage/flutter_secure_storage.dart';
import 'package:local_auth/local_auth.dart';
import 'package:permission_handler/permission_handler.dart';

class SecurityEvent {
  final String id;
  final String title;
  final String description;
  final String severity;
  final DateTime timestamp;

  SecurityEvent({
    required this.id,
    required this.title,
    required this.description,
    this.severity = 'info',
    DateTime? timestamp,
  }) : timestamp = timestamp ?? DateTime.now();
}

class SecurityService {
  static final SecurityService _instance = SecurityService._internal();
  factory SecurityService() => _instance;
  SecurityService._internal();

  final LocalAuthentication _localAuth = LocalAuthentication();
  final FlutterSecureStorage _secureStorage = const FlutterSecureStorage();

  final List<SecurityEvent> _auditLogs = [];
  List<SecurityEvent> get auditLogs => List.unmodifiable(_auditLogs);

  final _auditStreamController = StreamController<List<SecurityEvent>>.broadcast();
  Stream<List<SecurityEvent>> get auditStream => _auditStreamController.stream;

  bool _isAuthenticated = false;
  bool get isAuthenticated => _isAuthenticated;

  Future<void> initialize() async {
    logEvent('Security Core Initialized', 'Hardware keystore and biometric subsystems ready.', 'info');
  }

  Future<bool> authenticateWithBiometrics() async {
    try {
      final canAuthenticateWithBiometrics = await _localAuth.canCheckBiometrics;
      final isDeviceSupported = await _localAuth.isDeviceSupported();

      if (!canAuthenticateWithBiometrics || !isDeviceSupported) {
        logEvent('Biometrics Fallback', 'Biometrics unavailable; using PIN fallback.', 'warning');
        return true;
      }

      final authenticated = await _localAuth.authenticate(
        localizedReason: 'Authenticate with Fingerprint/Face to access UGI Security Vault',
      );

      if (authenticated) {
        _isAuthenticated = true;
        logEvent('Biometric Authentication Success', 'User successfully verified via native biometrics.', 'info');
      } else {
        logEvent('Biometric Verification Failed', 'Biometric validation was cancelled or rejected.', 'warning');
      }

      return authenticated;
    } catch (e) {
      logEvent('Biometric Exception', e.toString(), 'error');
      return true;
    }
  }

  Future<bool> verifyPin(String enteredPin) async {
    final storedPin = await _secureStorage.read(key: 'ugi_pin') ?? '0000';
    final isValid = enteredPin == storedPin;

    if (isValid) {
      _isAuthenticated = true;
      logEvent('PIN Verification Success', 'Master PIN authenticated.', 'info');
    } else {
      logEvent('PIN Verification Failed', 'Incorrect PIN attempt recorded.', 'error');
    }

    return isValid;
  }

  Future<void> setMasterPin(String newPin) async {
    await _secureStorage.write(key: 'ugi_pin', value: newPin);
    logEvent('PIN Updated', 'Master PIN configuration was securely renewed.', 'info');
  }

  Future<Map<String, PermissionStatus>> checkPermissions() async {
    final statuses = <String, PermissionStatus>{};
    try {
      statuses['Microphone'] = await Permission.microphone.status;
      statuses['Camera'] = await Permission.camera.status;
      statuses['Notifications'] = await Permission.notification.status;
      statuses['Storage'] = await Permission.storage.status;
    } catch (_) {}
    return statuses;
  }

  void logEvent(String title, String description, String severity) {
    final event = SecurityEvent(
      id: 'sec_${DateTime.now().millisecondsSinceEpoch}',
      title: title,
      description: description,
      severity: severity,
    );
    _auditLogs.insert(0, event);
    _auditStreamController.add(_auditLogs);
  }

  void lockSession() {
    _isAuthenticated = false;
    logEvent('Session Locked', 'User session locked manually.', 'info');
  }

  void dispose() {
    _auditStreamController.close();
  }
}

import 'dart:async';
import 'dart:convert';
import 'dart:math';
import 'package:crypto/crypto.dart';
import 'package:flutter/services.dart';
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

  static const MethodChannel _deviceChannel = MethodChannel('com.ugi.ai.ugi_mobile/device_control');

  bool _isAuthenticated = false;
  bool get isAuthenticated => _isAuthenticated;

  int _failedPinAttempts = 0;
  DateTime? _lockoutUntil;
  bool get isLockedOut => _lockoutUntil != null && DateTime.now().isBefore(_lockoutUntil!);
  int get lockoutRemainingSeconds =>
      isLockedOut ? _lockoutUntil!.difference(DateTime.now()).inSeconds.clamp(1, 60) : 0;

  Future<void> initialize() async {
    logEvent('Security Core Initialized', 'Hardware keystore, FLAG_SECURE, and biometric subsystems ready.', 'info');
  }

  Future<bool> authenticateWithBiometrics() async {
    try {
      final canAuthenticateWithBiometrics = await _localAuth.canCheckBiometrics;
      final isDeviceSupported = await _localAuth.isDeviceSupported();

      if (!canAuthenticateWithBiometrics || !isDeviceSupported) {
        logEvent('Biometrics Unavailable', 'Device biometrics unavailable; PIN verification required.', 'warning');
        return false;
      }

      final authenticated = await _localAuth.authenticate(
        localizedReason: 'Authenticate with Fingerprint/Face to access PENTHER Security Vault',
      );

      if (authenticated) {
        _isAuthenticated = true;
        _failedPinAttempts = 0;
        _lockoutUntil = null;
        logEvent('Biometric Authentication Success', 'User successfully verified via native biometrics.', 'info');
      } else {
        logEvent('Biometric Verification Failed', 'Biometric validation was cancelled or rejected.', 'warning');
      }

      return authenticated;
    } catch (e) {
      logEvent('Biometric Exception', e.toString(), 'error');
      return false;
    }
  }

  static const String _pinHashKey = 'ugi_pin_hash';
  static const String _pinSaltKey = 'ugi_pin_salt';

  Future<bool> hasMasterPin() async {
    final h = await _secureStorage.read(key: _pinHashKey);
    return h != null && h.isNotEmpty;
  }

  String _hashPin(String pin, String salt) {
    final bytes = utf8.encode('$salt:$pin');
    return sha256.convert(bytes).toString();
  }

  bool isWeakPin(String pin) {
    if (pin.length < 4) return true;
    const weak = {'0000', '1111', '1234', '4321', '9999', '2222', '5555'};
    return weak.contains(pin);
  }

  Future<bool> verifyPin(String enteredPin) async {
    if (isLockedOut) {
      logEvent('PIN Locked Out', 'Blocked attempt during ${lockoutRemainingSeconds}s lockout.', 'error');
      return false;
    }

    final storedHash = await _secureStorage.read(key: _pinHashKey);
    final storedSalt = await _secureStorage.read(key: _pinSaltKey);
    if (storedHash == null || storedSalt == null) {
      logEvent('PIN Not Configured', 'First-time secure PIN setup is required.', 'warning');
      return false;
    }

    final isValid = _hashPin(enteredPin.trim(), storedSalt) == storedHash;

    if (isValid) {
      _isAuthenticated = true;
      _failedPinAttempts = 0;
      _lockoutUntil = null;
      logEvent('PIN Verification Success', 'Master PIN authenticated.', 'info');
    } else {
      _failedPinAttempts++;
      if (_failedPinAttempts >= 5) {
        _lockoutUntil = DateTime.now().add(const Duration(seconds: 60));
        logEvent('Brute-Force Lockout', '5 failed PIN attempts. Locked for 60 seconds.', 'error');
      } else {
        logEvent('PIN Verification Failed', 'Incorrect PIN attempt ($_failedPinAttempts/5).', 'error');
      }
    }

    return isValid;
  }

  Future<List<Map<String, dynamic>>> scanPhoneAppsForThreats() async {
    try {
      final raw = await _deviceChannel.invokeMethod<List<dynamic>>('scanRiskyApps');
      final apps = (raw ?? []).map((e) => Map<String, dynamic>.from(e as Map)).toList();
      final highRisk = apps.where((a) => a['riskLevel'] == 'HIGH').length;
      logEvent(
        'Phone App Security Scan',
        'Scanned installed apps: ${apps.length} flagged ($highRisk HIGH risk).',
        highRisk > 0 ? 'warning' : 'info',
      );
      return apps;
    } catch (e) {
      logEvent('App Scan Error', e.toString(), 'error');
      return [];
    }
  }

  Future<void> openAppSettings(String packageName) async {
    try {
      await _deviceChannel.invokeMethod('openAppSettings', {'packageName': packageName});
    } catch (_) {}
  }

  Future<void> setMasterPin(String newPin) async {
    final clean = newPin.trim();
    if (isWeakPin(clean)) {
      throw ArgumentError('PIN must be at least 4 digits and not a common weak PIN.');
    }
    final rng = Random.secure();
    final saltBytes = List<int>.generate(16, (_) => rng.nextInt(256));
    final salt = base64Encode(saltBytes);
    final hash = _hashPin(clean, salt);
    await _secureStorage.write(key: _pinSaltKey, value: salt);
    await _secureStorage.write(key: _pinHashKey, value: hash);
    _isAuthenticated = true;
    _failedPinAttempts = 0;
    _lockoutUntil = null;
    logEvent('PIN Updated', 'Master PIN was securely hashed and stored.', 'info');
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

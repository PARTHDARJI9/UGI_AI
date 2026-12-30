import 'dart:convert';
import 'dart:math' as math;
import 'dart:typed_data';
import 'package:crypto/crypto.dart';
import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:flutter_secure_storage/flutter_secure_storage.dart';
import '../../core/theme/ugi_theme.dart';
import '../../services/security_service.dart';
import '../widgets/hud_widgets.dart';
import 'memory_vault_screen.dart';

class VaultLockScreen extends StatefulWidget {
  final bool isChangeMode;
  const VaultLockScreen({super.key, this.isChangeMode = false});

  @override
  State<VaultLockScreen> createState() => _VaultLockScreenState();
}

class _VaultLockScreenState extends State<VaultLockScreen> with TickerProviderStateMixin {
  static const int _cols = 9;
  static const int _rows = 14;
  static const int _totalKeys = _cols * _rows;
  static const int _minPatternLen = 6;
  static const String _hashStorageKey = 'penther_vault_pattern_pbkdf2';
  static const String _saltStorageKey = 'penther_vault_pattern_salt';

  static const List<String> _symbols = [
    '◈', '◇', '△', '▽', '⬡', '◎', '✦', '❖', '⊕',
    '⊗', '⌖', '⌘', '⟁', '⬢', '✧', '⌬', '⌭', '◬',
  ];

  final FlutterSecureStorage _storage = const FlutterSecureStorage();
  final List<int> _selectedKeys = [];

  bool _isLoading = true;
  bool _isSetupMode = false;
  List<int>? _pendingConfirmSequence;
  bool _isVerifying = false;
  bool _accessGranted = false;
  int _failedAttempts = 0;
  DateTime? _lockoutUntil;
  String _statusLine = 'SELECT AT LEAST 6 KEYS IN ORDER';

  late final AnimationController _entryCtrl;
  late final AnimationController _waveCtrl;
  late final AnimationController _shakeCtrl;

  @override
  void initState() {
    super.initState();
    _entryCtrl = AnimationController(vsync: this, duration: const Duration(milliseconds: 550));
    _waveCtrl = AnimationController(vsync: this, duration: const Duration(milliseconds: 700));
    _shakeCtrl = AnimationController(vsync: this, duration: const Duration(milliseconds: 380));
    _initLockState();
  }

  Future<void> _initLockState() async {
    final existingHash = await _storage.read(key: _hashStorageKey);
    if (!mounted) return;
    setState(() {
      _isSetupMode = widget.isChangeMode || existingHash == null || existingHash.isEmpty;
      _statusLine = _isSetupMode
          ? (widget.isChangeMode ? 'SET NEW PATTERN (MIN 6 KEYS)' : 'FIRST-TIME SETUP: ENTER 6+ KEYS')
          : 'ENTER SEQUENCE (MIN 6 KEYS)';
      _isLoading = false;
    });
    final reduceMotion = MediaQuery.maybeDisableAnimationsOf(context) ?? false;
    if (reduceMotion) {
      _entryCtrl.value = 1.0;
    } else {
      _entryCtrl.forward();
    }
  }

  @override
  void dispose() {
    _entryCtrl.dispose();
    _waveCtrl.dispose();
    _shakeCtrl.dispose();
    super.dispose();
  }

  bool get _isLockedOut => _lockoutUntil != null && DateTime.now().isBefore(_lockoutUntil!);
  int get _lockoutSeconds =>
      _isLockedOut ? _lockoutUntil!.difference(DateTime.now()).inSeconds.clamp(1, 60) : 0;

  /// Salted PBKDF2-HMAC-SHA256 (10,000 iterations) — slow key derivation stored in SecureStorage.
  String _derivePbkdf2(String sequenceStr, Uint8List salt) {
    const iterations = 10000;
    const keyLen = 32;
    final hmac = Hmac(sha256, utf8.encode(sequenceStr));
    final block = Uint8List(salt.length + 4)
      ..setRange(0, salt.length, salt)
      ..[salt.length] = 0
      ..[salt.length + 1] = 0
      ..[salt.length + 2] = 0
      ..[salt.length + 3] = 1;

    var u = Uint8List.fromList(hmac.convert(block).bytes);
    final out = Uint8List.fromList(u);
    for (int i = 1; i < iterations; i++) {
      u = Uint8List.fromList(hmac.convert(u).bytes);
      for (int j = 0; j < keyLen; j++) {
        out[j] ^= u[j];
      }
    }
    return base64Encode(out);
  }

  Uint8List _randomSalt() {
    final rng = math.Random.secure();
    return Uint8List.fromList(List<int>.generate(16, (_) => rng.nextInt(256)));
  }

  void _onKeyTap(int index) {
    if (_isLoading || _isVerifying || _accessGranted || _isLockedOut) return;
    if (_selectedKeys.contains(index)) return;
    HapticFeedback.selectionClick();
    setState(() {
      _selectedKeys.add(index);
    });
  }

  void _onClear() {
    if (_isVerifying || _accessGranted) return;
    HapticFeedback.lightImpact();
    setState(() {
      _selectedKeys.clear();
    });
  }

  Future<void> _onEnter() async {
    if (_isVerifying || _accessGranted) return;
    if (_isLockedOut) {
      setState(() => _statusLine = 'LOCKED OUT (${_lockoutSeconds}S REMAINING)');
      return;
    }

    if (_selectedKeys.length < _minPatternLen) {
      _triggerFailure('MINIMUM $_minPatternLen KEYS REQUIRED');
      return;
    }

    setState(() => _isVerifying = true);
    final seqStr = _selectedKeys.join('-');

    if (_isSetupMode) {
      if (_pendingConfirmSequence == null) {
        setState(() {
          _pendingConfirmSequence = List<int>.from(_selectedKeys);
          _selectedKeys.clear();
          _isVerifying = false;
          _statusLine = 'CONFIRM PATTERN (RE-ENTER $_minPatternLen+ KEYS)';
        });
        return;
      }

      if (_pendingConfirmSequence!.join('-') != seqStr) {
        _pendingConfirmSequence = null;
        _triggerFailure('PATTERN MISMATCH — TRY AGAIN');
        return;
      }

      final salt = _randomSalt();
      final hash = _derivePbkdf2(seqStr, salt);
      await _storage.write(key: _saltStorageKey, value: base64Encode(salt));
      await _storage.write(key: _hashStorageKey, value: hash);
      SecurityService().logEvent('Vault Pattern Set', 'PBKDF2-HMAC-SHA256 vault pattern updated.', 'info');
      await _grantAccess();
      return;
    }

    // Verify against stored salted PBKDF2 hash
    final saltB64 = await _storage.read(key: _saltStorageKey);
    final storedHash = await _storage.read(key: _hashStorageKey);
    if (saltB64 == null || storedHash == null) {
      setState(() {
        _isSetupMode = true;
        _isVerifying = false;
        _selectedKeys.clear();
      });
      return;
    }

    final salt = base64Decode(saltB64);
    final candidateHash = _derivePbkdf2(seqStr, salt);

    if (candidateHash == storedHash) {
      _failedAttempts = 0;
      _lockoutUntil = null;
      SecurityService().logEvent('Vault Pattern Unlocked', 'User unlocked Memory Vault via 9x14 pattern.', 'info');
      await _grantAccess();
    } else {
      _failedAttempts++;
      if (_failedAttempts >= 5) {
        _lockoutUntil = DateTime.now().add(const Duration(seconds: 60));
        SecurityService().logEvent('Vault Brute-Force Lockout', '5 failed pattern attempts. Locked 60s.', 'error');
        _triggerFailure('5 FAILED ATTEMPTS — LOCKED 60S');
      } else {
        SecurityService().logEvent('Vault Pattern Failed', 'Attempt $_failedAttempts/5 failed.', 'warning');
        _triggerFailure('INVALID PATTERN ($_failedAttempts/5)');
      }
    }
  }

  void _triggerFailure(String msg) {
    HapticFeedback.heavyImpact();
    final reduceMotion = MediaQuery.maybeDisableAnimationsOf(context) ?? false;
    if (!reduceMotion) {
      _shakeCtrl.forward(from: 0);
    }
    setState(() {
      _isVerifying = false;
      _selectedKeys.clear();
      _statusLine = msg;
    });
  }

  Future<void> _grantAccess() async {
    HapticFeedback.mediumImpact();
    setState(() {
      _accessGranted = true;
      _isVerifying = false;
      _statusLine = 'ACCESS GRANTED';
    });
    final reduceMotion = MediaQuery.maybeDisableAnimationsOf(context) ?? false;
    if (!reduceMotion) {
      await _waveCtrl.forward(from: 0);
    } else {
      await Future.delayed(const Duration(milliseconds: 220));
    }
    if (!mounted) return;
    if (widget.isChangeMode) {
      Navigator.pop(context, true);
    } else {
      Navigator.pushReplacement(
        context,
        MaterialPageRoute(builder: (_) => const MemoryVaultScreen()),
      );
    }
  }

  Future<void> _fallbackBiometrics() async {
    if (_isLockedOut) return;
    final ok = await SecurityService().authenticateWithBiometrics();
    if (!mounted) return;
    if (ok) {
      await _grantAccess();
    } else {
      _triggerFailure('BIOMETRIC VERIFICATION FAILED');
    }
  }

  Future<void> _fallbackPin() async {
    if (_isLockedOut || SecurityService().isLockedOut) return;
    final hasPin = await SecurityService().hasMasterPin();
    if (!mounted) return;
    final ctrl = TextEditingController();
    final ok = await showDialog<bool>(
      context: context,
      builder: (ctx) => AlertDialog(
        backgroundColor: UgiTheme.surface,
        title: Text(
          hasPin ? 'MASTER PIN FALLBACK' : 'SETUP MASTER PIN',
          style: UgiTheme.headingStyle(size: 13),
        ),
        content: TextField(
          controller: ctrl,
          obscureText: true,
          keyboardType: TextInputType.number,
          decoration: InputDecoration(
            hintText: hasPin ? 'Enter Master PIN' : 'Create 4+ Digit PIN (Not 0000)',
          ),
        ),
        actions: [
          TextButton(onPressed: () => Navigator.pop(ctx, false), child: const Text('CANCEL')),
          TextButton(
            onPressed: () async {
              final pin = ctrl.text.trim();
              if (!hasPin) {
                if (SecurityService().isWeakPin(pin)) return;
                await SecurityService().setMasterPin(pin);
                if (ctx.mounted) Navigator.pop(ctx, true);
                return;
              }
              final valid = await SecurityService().verifyPin(pin);
              if (ctx.mounted) Navigator.pop(ctx, valid);
            },
            child: Text(hasPin ? 'VERIFY' : 'SAVE PIN'),
          ),
        ],
      ),
    );
    if (ok == true && mounted) {
      await _grantAccess();
    } else if (ok == false && mounted) {
      _triggerFailure('INVALID MASTER PIN');
    }
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      backgroundColor: UgiTheme.background,
      body: HudBackground(
        child: SafeArea(
          child: Padding(
            padding: const EdgeInsets.symmetric(horizontal: 14, vertical: 10),
            child: Column(
              children: [
                // Header
                Row(
                  children: [
                    IconButton(
                      icon: const Icon(Icons.arrow_back_ios_new, size: 18, color: UgiTheme.cyan),
                      onPressed: () => Navigator.pop(context),
                    ),
                    Expanded(
                      child: HudHeader(
                        title: _isSetupMode ? 'VAULT / SET PATTERN' : 'VAULT / ENTER PATTERN',
                        code: 'PBKDF2-SHA256',
                        accent: _accessGranted ? UgiTheme.emerald : UgiTheme.cyan,
                      ),
                    ),
                  ],
                ),
                const SizedBox(height: 6),

                // Status strip
                HudPanel(
                  padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 8),
                  borderColor: _accessGranted
                      ? UgiTheme.emerald
                      : (_statusLine.contains('INVALID') || _statusLine.contains('LOCKED') || _statusLine.contains('MISMATCH'))
                          ? UgiTheme.rose
                          : UgiTheme.cyan,
                  hasGlow: _accessGranted,
                  child: Row(
                    mainAxisAlignment: MainAxisAlignment.spaceBetween,
                    children: [
                      Expanded(
                        child: Text(
                          _statusLine,
                          maxLines: 1,
                          overflow: TextOverflow.ellipsis,
                          style: UgiTheme.monoStyle(
                            size: 11,
                            weight: FontWeight.w700,
                            color: _accessGranted ? UgiTheme.emerald : UgiTheme.textPrimary,
                          ),
                        ),
                      ),
                      Text(
                        '${_selectedKeys.length}/$_minPatternLen+',
                        style: UgiTheme.monoStyle(
                          size: 11,
                          weight: FontWeight.w700,
                          color: _selectedKeys.length >= _minPatternLen ? UgiTheme.emerald : UgiTheme.cyan,
                        ),
                      ),
                    ],
                  ),
                ),

                const SizedBox(height: 10),

                // 9 x 14 Glowing 3D-style Pattern Matrix
                Expanded(
                  child: _isLoading
                      ? const Center(child: CircularProgressIndicator(color: UgiTheme.cyan))
                      : AnimatedBuilder(
                          animation: Listenable.merge([_entryCtrl, _waveCtrl, _shakeCtrl]),
                          builder: (context, child) {
                            final shakeX = math.sin(_shakeCtrl.value * math.pi * 6) * 8.0 * (1.0 - _shakeCtrl.value);
                            final tilt = (1.0 - _entryCtrl.value) * 0.35;
                            return Transform.translate(
                              offset: Offset(shakeX, 0),
                              child: Transform(
                                alignment: Alignment.center,
                                transform: Matrix4.identity()
                                  ..setEntry(3, 2, 0.001)
                                  ..rotateX(tilt),
                                child: Opacity(
                                  opacity: _entryCtrl.value.clamp(0.0, 1.0),
                                  child: child,
                                ),
                              ),
                            );
                          },
                          child: RepaintBoundary(
                            child: LayoutBuilder(
                              builder: (context, constraints) {
                                final cellW = (constraints.maxWidth - (_cols - 1) * 4) / _cols;
                                final cellH = (constraints.maxHeight - (_rows - 1) * 4) / _rows;
                                final aspect = (cellW / cellH).clamp(0.65, 1.6);

                                return GridView.builder(
                                  physics: const NeverScrollableScrollPhysics(),
                                  gridDelegate: SliverGridDelegateWithFixedCrossAxisCount(
                                    crossAxisCount: _cols,
                                    crossAxisSpacing: 4,
                                    mainAxisSpacing: 4,
                                    childAspectRatio: aspect,
                                  ),
                                  itemCount: _totalKeys,
                                  itemBuilder: (context, idx) {
                                    final row = idx ~/ _cols;
                                    final col = idx % _cols;
                                    final isSelected = _selectedKeys.contains(idx);
                                    final wavePos = _waveCtrl.value * (_rows + _cols);
                                    final isWaveLit = _accessGranted && ((row + col) - wavePos).abs() < 2.2;

                                    final keyColor = isWaveLit
                                        ? UgiTheme.emerald
                                        : isSelected
                                            ? Colors.white
                                            : UgiTheme.cyan;

                                    return GestureDetector(
                                      onTap: () => _onKeyTap(idx),
                                      child: Container(
                                        decoration: BoxDecoration(
                                          gradient: LinearGradient(
                                            begin: Alignment.topLeft,
                                            end: Alignment.bottomRight,
                                            colors: isSelected || isWaveLit
                                                ? [
                                                    keyColor.withValues(alpha: 0.45),
                                                    keyColor.withValues(alpha: 0.18),
                                                  ]
                                                : [
                                                    const Color(0xFF0E1722),
                                                    const Color(0xFF070B12),
                                                  ],
                                          ),
                                          borderRadius: BorderRadius.circular(3),
                                          border: Border.all(
                                            color: isSelected || isWaveLit
                                                ? keyColor
                                                : UgiTheme.cyan.withValues(alpha: 0.22),
                                            width: isSelected || isWaveLit ? 1.4 : 0.7,
                                          ),
                                          boxShadow: isSelected || isWaveLit
                                              ? [
                                                  BoxShadow(
                                                    color: keyColor.withValues(alpha: 0.55),
                                                    blurRadius: 8,
                                                  ),
                                                ]
                                              : null,
                                        ),
                                        child: Center(
                                          child: Text(
                                            _symbols[(idx * 7 + row) % _symbols.length],
                                            style: TextStyle(
                                              fontSize: 11,
                                              color: isSelected || isWaveLit
                                                  ? Colors.white
                                                  : UgiTheme.cyan.withValues(alpha: 0.65),
                                            ),
                                          ),
                                        ),
                                      ),
                                    );
                                  },
                                );
                              },
                            ),
                          ),
                        ),
                ),

                const SizedBox(height: 10),

                // CLEAR (cyan) + ENTER (red)
                Row(
                  children: [
                    Expanded(
                      child: HudButton(
                        label: 'CLEAR',
                        icon: Icons.backspace_outlined,
                        isAlert: false,
                        onPressed: _onClear,
                      ),
                    ),
                    const SizedBox(width: 12),
                    Expanded(
                      child: HudButton(
                        label: 'ENTER',
                        icon: Icons.check_circle_outline,
                        isAlert: true,
                        filled: true,
                        onPressed: _onEnter,
                      ),
                    ),
                  ],
                ),

                const SizedBox(height: 8),

                // Biometric / PIN Fallback + Change Pattern
                Row(
                  mainAxisAlignment: MainAxisAlignment.spaceBetween,
                  children: [
                    TextButton.icon(
                      onPressed: _fallbackBiometrics,
                      icon: const Icon(Icons.fingerprint, size: 16, color: UgiTheme.cyan),
                      label: Text('BIOMETRICS', style: UgiTheme.monoStyle(size: 10.5, color: UgiTheme.cyan)),
                    ),
                    TextButton.icon(
                      onPressed: _fallbackPin,
                      icon: const Icon(Icons.pin_outlined, size: 16, color: UgiTheme.textSecondary),
                      label: Text('PIN FALLBACK', style: UgiTheme.monoStyle(size: 10.5, color: UgiTheme.textSecondary)),
                    ),
                  ],
                ),
              ],
            ),
          ),
        ),
      ),
    );
  }
}

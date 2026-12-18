import 'package:flutter/material.dart';
import 'package:google_fonts/google_fonts.dart';
import 'package:intl/intl.dart';
import 'package:permission_handler/permission_handler.dart';
import '../../core/theme/ugi_theme.dart';
import '../../services/security_service.dart';
import '../widgets/glass_card.dart';

class SecurityScreen extends StatefulWidget {
  const SecurityScreen({super.key});

  @override
  State<SecurityScreen> createState() => _SecurityScreenState();
}

class _SecurityScreenState extends State<SecurityScreen> {
  final TextEditingController _pinCtrl = TextEditingController();
  Map<String, PermissionStatus> _permissionStatuses = {};
  bool _isLoadingPerms = true;

  @override
  void initState() {
    super.initState();
    _loadPermissions();
  }

  Future<void> _loadPermissions() async {
    final perms = await SecurityService().checkPermissions();
    if (!mounted) return;
    setState(() {
      _permissionStatuses = perms;
      _isLoadingPerms = false;
    });
  }

  @override
  Widget build(BuildContext context) {
    final messenger = ScaffoldMessenger.of(context);

    return Scaffold(
      backgroundColor: UgiTheme.background,
      appBar: AppBar(
        title: Text('SECURITY & VAULT', style: GoogleFonts.orbitron(fontSize: 16, fontWeight: FontWeight.bold)),
      ),
      body: ListView(
        padding: const EdgeInsets.all(16),
        children: [
          // 1. Biometrics & PIN Card
          GlassCard(
            borderColor: SecurityService().isAuthenticated ? UgiTheme.emerald.withValues(alpha: 0.5) : UgiTheme.amber.withValues(alpha: 0.5),
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Row(
                  mainAxisAlignment: MainAxisAlignment.spaceBetween,
                  children: [
                    Row(
                      children: [
                        Icon(
                          SecurityService().isAuthenticated ? Icons.verified_user : Icons.gpp_maybe,
                          color: SecurityService().isAuthenticated ? UgiTheme.emerald : UgiTheme.amber,
                          size: 22,
                        ),
                        const SizedBox(width: 8),
                        Text(
                          SecurityService().isAuthenticated ? 'SESSION AUTHENTICATED' : 'AUTHENTICATION REQUIRED',
                          style: GoogleFonts.orbitron(
                            fontSize: 11,
                            fontWeight: FontWeight.bold,
                            color: SecurityService().isAuthenticated ? UgiTheme.emerald : UgiTheme.amber,
                          ),
                        ),
                      ],
                    ),
                    if (SecurityService().isAuthenticated)
                      TextButton(
                        onPressed: () {
                          setState(() {
                            SecurityService().lockSession();
                          });
                        },
                        child: const Text('Lock', style: TextStyle(color: UgiTheme.rose, fontSize: 11)),
                      ),
                  ],
                ),
                const SizedBox(height: 12),
                Row(
                  children: [
                    Expanded(
                      child: ElevatedButton.icon(
                        icon: const Icon(Icons.fingerprint),
                        label: const Text('BIOMETRICS'),
                        onPressed: () async {
                          final ok = await SecurityService().authenticateWithBiometrics();
                          if (!mounted) return;
                          setState(() {});
                          if (ok) {
                            messenger.showSnackBar(const SnackBar(content: Text('Biometrics verified!')));
                          }
                        },
                      ),
                    ),
                    const SizedBox(width: 8),
                    Expanded(
                      child: OutlinedButton.icon(
                        icon: const Icon(Icons.pin),
                        label: const Text('ENTER PIN'),
                        onPressed: () => _showEnterPinModal(messenger),
                      ),
                    ),
                  ],
                ),
              ],
            ),
          ),

          const SizedBox(height: 16),

          // 2. Android Permission Manager
          Text('PERMISSION MANAGER', style: GoogleFonts.orbitron(fontSize: 11, fontWeight: FontWeight.bold, color: UgiTheme.textSecondary)),
          const SizedBox(height: 8),
          GlassCard(
            child: _isLoadingPerms
                ? const Center(child: CircularProgressIndicator(color: UgiTheme.cyan))
                : Column(
                    children: _permissionStatuses.entries.map((entry) {
                      final isGranted = entry.value == PermissionStatus.granted;
                      return Padding(
                        padding: const EdgeInsets.symmetric(vertical: 6),
                        child: Row(
                          mainAxisAlignment: MainAxisAlignment.spaceBetween,
                          children: [
                            Text(entry.key, style: const TextStyle(fontSize: 12, fontWeight: FontWeight.w600)),
                            Container(
                              padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 2),
                              decoration: BoxDecoration(
                                color: isGranted ? UgiTheme.emerald.withValues(alpha: 0.15) : UgiTheme.amber.withValues(alpha: 0.15),
                                borderRadius: BorderRadius.circular(4),
                              ),
                              child: Text(
                                isGranted ? 'GRANTED' : 'DENIED',
                                style: TextStyle(
                                  fontSize: 9,
                                  fontWeight: FontWeight.bold,
                                  color: isGranted ? UgiTheme.emerald : UgiTheme.amber,
                                ),
                              ),
                            ),
                          ],
                        ),
                      );
                    }).toList(),
                  ),
          ),

          const SizedBox(height: 16),

          // 3. Security Event Audit Logs
          Text('SECURITY AUDIT LOG', style: GoogleFonts.orbitron(fontSize: 11, fontWeight: FontWeight.bold, color: UgiTheme.textSecondary)),
          const SizedBox(height: 8),
          StreamBuilder<List<SecurityEvent>>(
            stream: SecurityService().auditStream,
            initialData: SecurityService().auditLogs,
            builder: (context, snap) {
              final logs = snap.data ?? [];
              if (logs.isEmpty) {
                return const Text('No security events recorded.', style: TextStyle(color: UgiTheme.textMuted));
              }

              return Column(
                children: logs.take(6).map((log) {
                  Color sevColor = UgiTheme.cyan;
                  if (log.severity == 'warning') sevColor = UgiTheme.amber;
                  if (log.severity == 'error') sevColor = UgiTheme.rose;

                  return GlassCard(
                    margin: const EdgeInsets.only(bottom: 8),
                    padding: const EdgeInsets.all(10),
                    child: Row(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                        Icon(Icons.shield, size: 16, color: sevColor),
                        const SizedBox(width: 8),
                        Expanded(
                          child: Column(
                            crossAxisAlignment: CrossAxisAlignment.start,
                            children: [
                              Row(
                                mainAxisAlignment: MainAxisAlignment.spaceBetween,
                                children: [
                                  Text(log.title, style: const TextStyle(fontSize: 12, fontWeight: FontWeight.bold)),
                                  Text(
                                    DateFormat('h:mm:ss a').format(log.timestamp),
                                    style: const TextStyle(fontSize: 9, color: UgiTheme.textMuted),
                                  ),
                                ],
                              ),
                              Text(log.description, style: const TextStyle(fontSize: 10, color: UgiTheme.textSecondary)),
                            ],
                          ),
                        ),
                      ],
                    ),
                  );
                }).toList(),
              );
            },
          ),
        ],
      ),
    );
  }

  void _showEnterPinModal(ScaffoldMessengerState messenger) {
    showDialog(
      context: context,
      builder: (dlgContext) {
        return AlertDialog(
          backgroundColor: UgiTheme.surface,
          title: Text('Security PIN', style: GoogleFonts.orbitron(fontSize: 14, color: UgiTheme.cyan)),
          content: TextField(
            controller: _pinCtrl,
            obscureText: true,
            keyboardType: TextInputType.number,
            decoration: const InputDecoration(labelText: 'Enter 4-Digit PIN'),
          ),
          actions: [
            TextButton(onPressed: () => Navigator.of(dlgContext).pop(), child: const Text('Cancel')),
            ElevatedButton(
              onPressed: () async {
                final pin = _pinCtrl.text.trim();
                _pinCtrl.clear();
                Navigator.of(dlgContext).pop();

                final ok = await SecurityService().verifyPin(pin);
                if (!mounted) return;
                setState(() {});
                if (ok) {
                  messenger.showSnackBar(const SnackBar(content: Text('PIN verified successfully!')));
                } else {
                  messenger.showSnackBar(const SnackBar(content: Text('Incorrect PIN!')));
                }
              },
              child: const Text('Verify'),
            ),
          ],
        );
      },
    );
  }
}

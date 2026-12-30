import 'dart:async';
import 'dart:typed_data';
import 'package:flutter/material.dart';
import 'package:google_fonts/google_fonts.dart';
import '../../core/theme/ugi_theme.dart';
import '../../services/file_transfer_service.dart';
import '../../services/pc_connection_service.dart';
import '../widgets/glass_card.dart';
import '../widgets/hud_widgets.dart';

class PcControlScreen extends StatefulWidget {
  const PcControlScreen({super.key});

  @override
  State<PcControlScreen> createState() => _PcControlScreenState();
}

class _PcControlScreenState extends State<PcControlScreen> {
  final TextEditingController _hostCtrl = TextEditingController(text: '192.168.1.4');
  final TextEditingController _portCtrl = TextEditingController(text: '8083');
  final TextEditingController _pinCtrl = TextEditingController();
  final TextEditingController _appLaunchCtrl = TextEditingController();
  bool _hideIp = true;
  bool _shownConnectedPopup = false;
  StreamSubscription<Uint8List>? _screenshotSub;
  StreamSubscription<DesktopConnectionStatus>? _statusSub;

  @override
  void initState() {
    super.initState();
    _statusSub = PcConnectionService().statusStream.listen((status) {
      if (!mounted) return;
      if (status == DesktopConnectionStatus.authenticated && !_shownConnectedPopup) {
        _shownConnectedPopup = true;
        showDialog(
          context: context,
          builder: (ctx) => AlertDialog(
            backgroundColor: UgiTheme.surface,
            title: Row(
              children: const [
                Icon(Icons.check_circle_rounded, color: UgiTheme.emerald, size: 22),
                SizedBox(width: 8),
                Text('CONNECTION SUCCESSFUL', style: TextStyle(color: UgiTheme.emerald, fontSize: 15)),
              ],
            ),
            content: const Text(
              'તમારો ફોન PC સાથે સુરક્ષિત રીતે કનેક્ટ થઈ ગયો છે!',
              style: TextStyle(color: UgiTheme.textPrimary, fontSize: 13.5),
            ),
            actions: [
              ElevatedButton(
                onPressed: () => Navigator.pop(ctx),
                child: const Text('OK'),
              ),
            ],
          ),
        );
      } else if (status == DesktopConnectionStatus.disconnected) {
        _shownConnectedPopup = false;
      } else if (status == DesktopConnectionStatus.error) {
        _shownConnectedPopup = false;
        ScaffoldMessenger.of(context).showSnackBar(
          const SnackBar(
            content: Text('કનેક્શન ન થયું — Port 8083, Wi-Fi અને 6-digit PIN ચકાસો.'),
            duration: Duration(seconds: 3),
          ),
        );
      }
    });
    _screenshotSub = PcConnectionService().screenshotStream.listen((bytes) {
      if (!mounted) return;
      showDialog(
        context: context,
        builder: (ctx) => AlertDialog(
          title: const Text('PC Screenshot'),
          content: ClipRRect(
            borderRadius: BorderRadius.circular(10),
            child: Image.memory(bytes, fit: BoxFit.contain),
          ),
          actions: [
            TextButton(
              onPressed: () => Navigator.pop(ctx),
              child: const Text('Close'),
            ),
          ],
        ),
      );
    });
  }

  @override
  void dispose() {
    _statusSub?.cancel();
    _screenshotSub?.cancel();
    _hostCtrl.dispose();
    _portCtrl.dispose();
    _pinCtrl.dispose();
    _appLaunchCtrl.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      backgroundColor: UgiTheme.background,
      appBar: AppBar(
        title: Text(
          'PC Control & Bridge',
          style: GoogleFonts.inter(fontSize: 17, fontWeight: FontWeight.w600, letterSpacing: -0.3),
        ),
      ),
      body: HudBackground(
        child: SafeArea(
        child: ListView(
          padding: const EdgeInsets.all(16),
          children: [
            // 1. Connection Header & Setup
            GlassCard(
              borderColor: UgiTheme.cyan.withValues(alpha: 0.35),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Row(
                    children: [
                      const Icon(Icons.laptop_mac_rounded, color: UgiTheme.cyan, size: 20),
                      const SizedBox(width: 8),
                      Expanded(
                        child: Text(
                          'Desktop Bridge',
                          maxLines: 1,
                          overflow: TextOverflow.ellipsis,
                          style: GoogleFonts.inter(
                            fontSize: 14,
                            fontWeight: FontWeight.w700,
                            color: UgiTheme.textPrimary,
                          ),
                        ),
                      ),
                      const SizedBox(width: 8),
                      StreamBuilder<DesktopConnectionStatus>(
                        stream: PcConnectionService().statusStream,
                        initialData: PcConnectionService().status,
                        builder: (context, snap) {
                          final s = snap.data ?? DesktopConnectionStatus.disconnected;
                          final isAuth = s == DesktopConnectionStatus.authenticated;
                          final badgeColor = isAuth ? UgiTheme.emerald : UgiTheme.rose;
                          return Container(
                            padding: const EdgeInsets.symmetric(horizontal: 9, vertical: 3),
                            decoration: BoxDecoration(
                              color: badgeColor.withValues(alpha: 0.16),
                              borderRadius: BorderRadius.circular(999),
                              border: Border.all(color: badgeColor.withValues(alpha: 0.5), width: 0.7),
                            ),
                            child: Text(
                              s.name.toUpperCase(),
                              style: TextStyle(
                                fontSize: 9.5,
                                fontWeight: FontWeight.w700,
                                color: badgeColor,
                              ),
                            ),
                          );
                        },
                      ),
                    ],
                  ),
                  const SizedBox(height: 14),
                  Row(
                    children: [
                      Expanded(
                        flex: 4,
                        child: TextField(
                          controller: _hostCtrl,
                          obscureText: _hideIp,
                          style: const TextStyle(fontSize: 13),
                          decoration: InputDecoration(
                            labelText: 'PC IP (Hidden)',
                            hintText: 'Protected',
                            suffixIcon: IconButton(
                              icon: Icon(
                                _hideIp ? Icons.visibility_off_outlined : Icons.visibility_outlined,
                                size: 17,
                                color: UgiTheme.cyan,
                              ),
                              onPressed: () => setState(() => _hideIp = !_hideIp),
                            ),
                          ),
                        ),
                      ),
                      const SizedBox(width: 8),
                      Expanded(
                        flex: 2,
                        child: TextField(
                          controller: _portCtrl,
                          keyboardType: TextInputType.number,
                          style: const TextStyle(fontSize: 13),
                          decoration: const InputDecoration(
                            labelText: 'Port',
                            hintText: '8083',
                          ),
                        ),
                      ),
                      const SizedBox(width: 8),
                      Expanded(
                        flex: 4,
                        child: TextField(
                          controller: _pinCtrl,
                          obscureText: true,
                          keyboardType: TextInputType.number,
                          style: const TextStyle(fontSize: 13),
                          decoration: const InputDecoration(
                            labelText: 'Auth PIN',
                            hintText: '6-digit code',
                          ),
                        ),
                      ),
                    ],
                  ),
                  const SizedBox(height: 6),
                  Text(
                    'Google Authenticator નો 6-આંકડાનો કોડ PIN માં નાખો (Port: 8083).',
                    style: TextStyle(fontSize: 11, color: UgiTheme.textMuted),
                  ),
                  const SizedBox(height: 14),
                  Row(
                    children: [
                      Expanded(
                        flex: 3,
                        child: ElevatedButton.icon(
                          icon: const Icon(Icons.link_rounded, size: 18),
                          label: const Text('Pair & Connect', maxLines: 1, overflow: TextOverflow.ellipsis),
                          onPressed: () {
                            PcConnectionService().configure(
                              host: _hostCtrl.text.trim(),
                              port: int.tryParse(_portCtrl.text.trim()) ?? 8083,
                              pin: _pinCtrl.text.trim(),
                            );
                            PcConnectionService().connect();
                          },
                        ),
                      ),
                      const SizedBox(width: 8),
                      Expanded(
                        flex: 2,
                        child: OutlinedButton(
                          onPressed: () {
                            PcConnectionService().disconnect();
                          },
                          child: const Text('Disconnect', maxLines: 1, overflow: TextOverflow.ellipsis),
                        ),
                      ),
                    ],
                  ),
                ],
              ),
            ),

            const SizedBox(height: 18),

            // 2. Real-Time PC Telemetry & Active Window
            _sectionTitle('LIVE PC TELEMETRY'),
            const SizedBox(height: 8),
            StreamBuilder<DesktopSystemStatus>(
              stream: PcConnectionService().pcStatusStream,
              initialData: PcConnectionService().pcStatus,
              builder: (context, snap) {
                final pc = snap.data ?? DesktopSystemStatus();

                return GlassCard(
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      Row(
                        children: [
                          Expanded(child: _buildMetricCol('CPU LOAD', '${pc.cpuUsage.toStringAsFixed(1)}%', UgiTheme.cyan)),
                          Expanded(child: _buildMetricCol('RAM USAGE', '${pc.ramUsage.toStringAsFixed(1)}%', UgiTheme.amber)),
                          Expanded(child: _buildMetricCol('GPU LOAD', '${pc.gpuUsage.toStringAsFixed(1)}%', UgiTheme.purple)),
                        ],
                      ),
                      const Divider(color: UgiTheme.surfaceBorder, height: 22),
                      Row(
                        children: [
                          const Icon(Icons.window_rounded, size: 15, color: UgiTheme.cyan),
                          const SizedBox(width: 6),
                          const Text('Active Window: ', style: TextStyle(fontSize: 12, color: UgiTheme.textMuted)),
                          Expanded(
                            child: Text(
                              pc.activeWindow,
                              maxLines: 1,
                              overflow: TextOverflow.ellipsis,
                              style: const TextStyle(fontSize: 12, fontWeight: FontWeight.w600, color: UgiTheme.textPrimary),
                            ),
                          ),
                        ],
                      ),
                    ],
                  ),
                );
              },
            ),

            const SizedBox(height: 18),

            // 3. Remote Commands & Launcher
            _sectionTitle('DESKTOP REMOTE COMMANDS'),
            const SizedBox(height: 8),
            GlassCard(
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Row(
                    children: [
                      Expanded(
                        child: TextField(
                          controller: _appLaunchCtrl,
                          style: const TextStyle(fontSize: 13),
                          decoration: const InputDecoration(
                            hintText: 'App name (e.g. chrome, code, notepad)',
                          ),
                        ),
                      ),
                      const SizedBox(width: 8),
                      ElevatedButton(
                        onPressed: () async {
                          if (_appLaunchCtrl.text.trim().isNotEmpty) {
                            await PcConnectionService().openDesktopApp(_appLaunchCtrl.text.trim());
                            _appLaunchCtrl.clear();
                            if (!context.mounted) return;
                            ScaffoldMessenger.of(context).showSnackBar(
                              const SnackBar(content: Text('Launch command sent to PC!')),
                            );
                          }
                        },
                        child: const Text('Open'),
                      ),
                    ],
                  ),
                  const SizedBox(height: 14),
                  Row(
                    children: [
                      Expanded(
                        child: _buildIosActionTile(
                          icon: Icons.camera_alt_rounded,
                          label: 'Screenshot',
                          color: UgiTheme.cyan,
                          onTap: () async {
                            await PcConnectionService().captureDesktopScreenshot();
                            if (!context.mounted) return;
                            ScaffoldMessenger.of(context).showSnackBar(
                              const SnackBar(content: Text('Screenshot requested from PC!')),
                            );
                          },
                        ),
                      ),
                      const SizedBox(width: 8),
                      Expanded(
                        child: _buildIosActionTile(
                          icon: Icons.lock_rounded,
                          label: 'Lock PC',
                          color: UgiTheme.amber,
                          onTap: () async {
                            await PcConnectionService().lockDesktop();
                            if (!context.mounted) return;
                            ScaffoldMessenger.of(context).showSnackBar(
                              const SnackBar(content: Text('Lock signal dispatched!')),
                            );
                          },
                        ),
                      ),
                      const SizedBox(width: 8),
                      Expanded(
                        child: _buildIosActionTile(
                          icon: Icons.power_settings_new_rounded,
                          label: 'Halt',
                          color: UgiTheme.rose,
                          onTap: () async {
                            await PcConnectionService().emergencyStop();
                          },
                        ),
                      ),
                    ],
                  ),
                ],
              ),
            ),

            const SizedBox(height: 18),

            // 4. Secure File Transfer to PC
            _sectionTitle('SECURE FILE TRANSFER (SHA-256)'),
            const SizedBox(height: 8),
            GlassCard(
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  SizedBox(
                    width: double.infinity,
                    child: ElevatedButton.icon(
                      icon: const Icon(Icons.upload_file_rounded, size: 18),
                      label: const Text('Send File to PC'),
                      onPressed: () {
                        ScaffoldMessenger.of(context).showSnackBar(
                          const SnackBar(content: Text('Selecting and hashing file...')),
                        );
                      },
                    ),
                  ),
                  const SizedBox(height: 12),
                  StreamBuilder<List<FileTransferRecord>>(
                    stream: FileTransferService().transferStream,
                    initialData: FileTransferService().history,
                    builder: (context, snap) {
                      final transfers = snap.data ?? [];
                      if (transfers.isEmpty) {
                        return const Text(
                          'No active file transfers. Encrypted SHA-256 channel standing by.',
                          style: TextStyle(fontSize: 12, color: UgiTheme.textMuted),
                        );
                      }

                      return Column(
                        children: transfers.map((t) {
                          return Padding(
                            padding: const EdgeInsets.symmetric(vertical: 4),
                            child: Column(
                              crossAxisAlignment: CrossAxisAlignment.start,
                              children: [
                                Row(
                                  children: [
                                    Expanded(
                                      child: Text(
                                        t.fileName,
                                        maxLines: 1,
                                        overflow: TextOverflow.ellipsis,
                                        style: const TextStyle(fontSize: 12, fontWeight: FontWeight.w600),
                                      ),
                                    ),
                                    const SizedBox(width: 8),
                                    Text(
                                      '${(t.progress * 100).toInt()}%',
                                      style: const TextStyle(fontSize: 11, color: UgiTheme.cyan, fontWeight: FontWeight.w600),
                                    ),
                                  ],
                                ),
                                const SizedBox(height: 4),
                                LinearProgressIndicator(
                                  value: t.progress,
                                  backgroundColor: UgiTheme.surfaceLight,
                                  color: t.status == TransferStatus.completed ? UgiTheme.emerald : UgiTheme.cyan,
                                ),
                                if (t.status == TransferStatus.completed)
                                  Padding(
                                    padding: const EdgeInsets.only(top: 2),
                                    child: Text(
                                      'SHA-256: ${t.checksumSha256.substring(0, 16)}...',
                                      style: const TextStyle(fontSize: 10, color: UgiTheme.emerald),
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
            ),
          ],
        ),
      ),
    ),
    );
  }

  Widget _sectionTitle(String text) {
    return Padding(
      padding: const EdgeInsets.only(left: 4),
      child: Text(
        text,
        style: GoogleFonts.inter(
          fontSize: 11,
          fontWeight: FontWeight.w700,
          letterSpacing: 0.4,
          color: UgiTheme.textSecondary,
        ),
      ),
    );
  }

  Widget _buildMetricCol(String label, String val, Color color) {
    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Text(
          label,
          maxLines: 1,
          overflow: TextOverflow.ellipsis,
          style: const TextStyle(fontSize: 9.5, color: UgiTheme.textMuted, fontWeight: FontWeight.w600),
        ),
        const SizedBox(height: 3),
        Text(
          val,
          maxLines: 1,
          overflow: TextOverflow.ellipsis,
          style: GoogleFonts.inter(fontSize: 16, fontWeight: FontWeight.w700, color: color),
        ),
      ],
    );
  }

  Widget _buildIosActionTile({
    required IconData icon,
    required String label,
    required Color color,
    required VoidCallback onTap,
  }) {
    return Material(
      color: UgiTheme.surfaceLight,
      borderRadius: BorderRadius.circular(14),
      child: InkWell(
        onTap: onTap,
        borderRadius: BorderRadius.circular(14),
        child: Container(
          padding: const EdgeInsets.symmetric(vertical: 12, horizontal: 6),
          decoration: BoxDecoration(
            borderRadius: BorderRadius.circular(14),
            border: Border.all(color: color.withValues(alpha: 0.35), width: 0.8),
          ),
          child: Column(
            mainAxisSize: MainAxisSize.min,
            children: [
              Icon(icon, size: 20, color: color),
              const SizedBox(height: 5),
              Text(
                label,
                maxLines: 1,
                overflow: TextOverflow.ellipsis,
                style: GoogleFonts.inter(
                  fontSize: 11.5,
                  fontWeight: FontWeight.w600,
                  color: color == UgiTheme.rose ? UgiTheme.rose : UgiTheme.textPrimary,
                ),
              ),
            ],
          ),
        ),
      ),
    );
  }
}

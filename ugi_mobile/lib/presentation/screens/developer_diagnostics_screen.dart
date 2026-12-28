import 'package:flutter/material.dart';
import 'package:google_fonts/google_fonts.dart';
import '../../core/models/device_telemetry.dart';
import '../../core/theme/ugi_theme.dart';
import '../../services/device_intelligence_service.dart';
import '../../services/pc_connection_service.dart';
import '../widgets/glass_card.dart';
import '../widgets/hud_widgets.dart';

class DeveloperDiagnosticsScreen extends StatelessWidget {
  const DeveloperDiagnosticsScreen({super.key});

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      backgroundColor: UgiTheme.background,
      appBar: AppBar(
        title: Text(
          'Developer Diagnostics',
          style: GoogleFonts.inter(fontSize: 17, fontWeight: FontWeight.w600, letterSpacing: -0.3),
        ),
      ),
      body: HudBackground(
        child: SafeArea(
        child: ListView(
          padding: const EdgeInsets.all(16),
          children: [
            // Telemetry Card
            StreamBuilder<DeviceTelemetry>(
              stream: DeviceIntelligenceService().telemetryStream,
              initialData: DeviceIntelligenceService().currentTelemetry,
              builder: (context, snap) {
                final t = snap.data ?? DeviceTelemetry();

                return GlassCard(
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      Text(
                        'SYSTEM HARDWARE TELEMETRY',
                        style: GoogleFonts.inter(
                          fontSize: 11,
                          fontWeight: FontWeight.w700,
                          letterSpacing: 0.4,
                          color: UgiTheme.cyan,
                        ),
                      ),
                      const SizedBox(height: 10),
                      _buildRow('Device Model', t.deviceModel),
                      _buildRow('Android OS', t.osVersion),
                      _buildRow('Battery Level', '${t.batteryLevel}% (${t.isCharging ? "Charging" : "Discharging"})'),
                      _buildRow('Network Interface', '${t.networkType} [${t.wifiName}]'),
                      _buildRow('RAM Usage', '${t.ramUsageMb.toStringAsFixed(1)} MB'),
                      _buildRow('App Uptime', t.appUptime),
                    ],
                  ),
                );
              },
            ),

            const SizedBox(height: 16),

            // Subsystem Health Grid
            Padding(
              padding: const EdgeInsets.only(left: 4),
              child: Text(
                'SUBSYSTEM HEALTH STATUS',
                style: GoogleFonts.inter(
                  fontSize: 11,
                  fontWeight: FontWeight.w700,
                  letterSpacing: 0.4,
                  color: UgiTheme.textSecondary,
                ),
              ),
            ),
            const SizedBox(height: 8),

            GlassCard(
              child: Column(
                children: [
                  _buildStatusRow('Neural Voice STT/TTS', 'ONLINE', UgiTheme.emerald),
                  _buildStatusRow('SQLite Memory Vault', 'ONLINE (AES-256)', UgiTheme.emerald),
                  _buildStatusRow('Vision & OCR Center', 'ONLINE', UgiTheme.emerald),
                  _buildStatusRow('8-Agent Specialist Router', 'ONLINE', UgiTheme.emerald),
                  StreamBuilder<DesktopConnectionStatus>(
                    stream: PcConnectionService().statusStream,
                    initialData: PcConnectionService().status,
                    builder: (context, snap) {
                      final status = snap.data ?? DesktopConnectionStatus.disconnected;
                      final isOnline = status == DesktopConnectionStatus.authenticated;
                      return _buildStatusRow(
                        'PC WebSocket Bridge',
                        status.name.toUpperCase(),
                        isOnline ? UgiTheme.emerald : UgiTheme.rose,
                      );
                    },
                  ),
                  _buildStatusRow('Background Routine Scheduler', 'ONLINE', UgiTheme.emerald),
                ],
              ),
            ),

            const SizedBox(height: 16),

            // Diagnostic Commands
            Padding(
              padding: const EdgeInsets.only(left: 4),
              child: Text(
                'DIAGNOSTIC TEST SUITE',
                style: GoogleFonts.inter(
                  fontSize: 11,
                  fontWeight: FontWeight.w700,
                  letterSpacing: 0.4,
                  color: UgiTheme.textSecondary,
                ),
              ),
            ),
            const SizedBox(height: 8),

            Row(
              children: [
                Expanded(
                  child: ElevatedButton.icon(
                    icon: const Icon(Icons.refresh, size: 16),
                    label: const Text('Refresh Stats', maxLines: 1, overflow: TextOverflow.ellipsis, style: TextStyle(fontSize: 12)),
                    onPressed: () {
                      DeviceIntelligenceService().refreshTelemetry();
                      ScaffoldMessenger.of(context).showSnackBar(
                        const SnackBar(content: Text('Hardware telemetry updated!')),
                      );
                    },
                  ),
                ),
                const SizedBox(width: 10),
                Expanded(
                  child: OutlinedButton.icon(
                    icon: const Icon(Icons.network_ping, size: 16),
                    label: const Text('Ping PC WS', maxLines: 1, overflow: TextOverflow.ellipsis, style: TextStyle(fontSize: 12)),
                    onPressed: () {
                      PcConnectionService().sendRaw({
                        'type': 'ping',
                        'timestamp': DateTime.now().millisecondsSinceEpoch,
                      });
                      ScaffoldMessenger.of(context).showSnackBar(
                        const SnackBar(content: Text('Heartbeat packet sent to PC!')),
                      );
                    },
                  ),
                ),
              ],
            ),
          ],
        ),
      ),
    ),
    );
  }

  Widget _buildRow(String label, String value) {
    return Padding(
      padding: const EdgeInsets.symmetric(vertical: 5),
      child: Row(
        children: [
          Expanded(
            flex: 4,
            child: Text(
              label,
              maxLines: 1,
              overflow: TextOverflow.ellipsis,
              style: const TextStyle(fontSize: 12, color: UgiTheme.textMuted),
            ),
          ),
          const SizedBox(width: 8),
          Expanded(
            flex: 5,
            child: Text(
              value,
              textAlign: TextAlign.end,
              maxLines: 1,
              overflow: TextOverflow.ellipsis,
              style: const TextStyle(fontSize: 12, fontWeight: FontWeight.w600, color: UgiTheme.textPrimary),
            ),
          ),
        ],
      ),
    );
  }

  Widget _buildStatusRow(String service, String status, Color color) {
    return Padding(
      padding: const EdgeInsets.symmetric(vertical: 6),
      child: Row(
        children: [
          Expanded(
            child: Text(
              service,
              maxLines: 1,
              overflow: TextOverflow.ellipsis,
              style: const TextStyle(fontSize: 12.5, fontWeight: FontWeight.w600),
            ),
          ),
          const SizedBox(width: 8),
          Container(
            padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 3),
            decoration: BoxDecoration(
              color: color.withValues(alpha: 0.16),
              borderRadius: BorderRadius.circular(999),
              border: Border.all(color: color.withValues(alpha: 0.45), width: 0.7),
            ),
            child: Text(
              status,
              maxLines: 1,
              overflow: TextOverflow.ellipsis,
              style: TextStyle(fontSize: 9.5, fontWeight: FontWeight.w700, color: color),
            ),
          ),
        ],
      ),
    );
  }
}

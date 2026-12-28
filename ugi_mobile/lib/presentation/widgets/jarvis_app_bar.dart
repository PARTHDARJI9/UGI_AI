import 'package:flutter/material.dart';
import '../../core/models/device_telemetry.dart';
import '../../core/theme/ugi_theme.dart';
import '../../services/device_intelligence_service.dart';
import '../../services/pc_connection_service.dart';
import '../../services/voice_service.dart';

class JarvisAppBar extends StatelessWidget implements PreferredSizeWidget {
  final String title;
  final List<Widget>? actions;
  final VoidCallback? onLanguageTap;

  const JarvisAppBar({
    super.key,
    this.title = 'PENTHER',
    this.actions,
    this.onLanguageTap,
  });

  @override
  Size get preferredSize => const Size.fromHeight(88);

  @override
  Widget build(BuildContext context) {
    return Container(
      decoration: BoxDecoration(
        color: UgiTheme.background.withValues(alpha: 0.94),
        border: Border(
          bottom: BorderSide(color: UgiTheme.cyan.withValues(alpha: 0.25), width: 1.0),
        ),
      ),
      child: SafeArea(
        bottom: false,
        child: Padding(
          padding: const EdgeInsets.fromLTRB(14, 6, 10, 8),
          child: Column(
            mainAxisSize: MainAxisSize.min,
            children: [
              // Row 1: Brand + Primary Action Icons
              Row(
                children: [
                  Container(
                    padding: const EdgeInsets.all(2),
                    decoration: BoxDecoration(
                      border: Border.all(color: UgiTheme.cyan.withValues(alpha: 0.45), width: 1),
                      borderRadius: BorderRadius.circular(4),
                    ),
                    child: Image.asset(
                      'assets/images/ugi_logo.png',
                      width: 28,
                      height: 28,
                      fit: BoxFit.contain,
                      errorBuilder: (_, __, ___) => const Icon(
                        Icons.memory,
                        size: 24,
                        color: UgiTheme.cyan,
                      ),
                    ),
                  ),
                  const SizedBox(width: 10),
                  Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      Text(
                        'PENTHER',
                        maxLines: 1,
                        overflow: TextOverflow.ellipsis,
                        style: UgiTheme.headingStyle(
                          size: 16,
                          weight: FontWeight.w800,
                          color: UgiTheme.textPrimary,
                          letterSpacing: 2.0,
                        ),
                      ),
                      Text(
                        'HUD OS // ONLINE',
                        style: UgiTheme.monoStyle(
                          size: 8.5,
                          color: UgiTheme.cyan,
                          letterSpacing: 1.0,
                        ),
                      ),
                    ],
                  ),
                  const Spacer(),
                  if (actions != null)
                    Row(
                      mainAxisSize: MainAxisSize.min,
                      children: actions!,
                    ),
                ],
              ),
              const SizedBox(height: 6),
              // Row 2: Crisp HUD status badges
              Row(
                children: [
                  StreamBuilder<DeviceTelemetry>(
                    stream: DeviceIntelligenceService().telemetryStream,
                    initialData: DeviceIntelligenceService().currentTelemetry,
                    builder: (context, snap) {
                      final telemetry = snap.data ?? DeviceTelemetry();
                      final batColor = telemetry.batteryLevel > 20 ? UgiTheme.emerald : UgiTheme.rose;
                      return _hudPill(
                        icon: telemetry.isCharging ? Icons.battery_charging_full : Icons.battery_std,
                        label: '${telemetry.batteryLevel}%',
                        color: batColor,
                      );
                    },
                  ),
                  const SizedBox(width: 8),
                  StreamBuilder<DesktopConnectionStatus>(
                    stream: PcConnectionService().statusStream,
                    initialData: PcConnectionService().status,
                    builder: (context, snap) {
                      final status = snap.data ?? DesktopConnectionStatus.disconnected;
                      final isOnline = status == DesktopConnectionStatus.authenticated ||
                          status == DesktopConnectionStatus.connected;
                      return _hudPill(
                        icon: Icons.laptop_chromebook,
                        label: isOnline ? 'PC LIVE' : 'PC OFFLINE',
                        color: isOnline ? UgiTheme.emerald : UgiTheme.textMuted,
                      );
                    },
                  ),
                  const Spacer(),
                  InkWell(
                    onTap: onLanguageTap,
                    borderRadius: BorderRadius.circular(4),
                    child: _hudPill(
                      icon: Icons.language,
                      label: VoiceService().currentLanguage.nativeLabel,
                      color: UgiTheme.cyan,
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

  Widget _hudPill({
    required IconData icon,
    required String label,
    required Color color,
  }) {
    return Container(
      padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 3),
      decoration: BoxDecoration(
        color: color.withValues(alpha: 0.1),
        borderRadius: BorderRadius.circular(3),
        border: Border.all(color: color.withValues(alpha: 0.4), width: 0.8),
      ),
      child: Row(
        mainAxisSize: MainAxisSize.min,
        children: [
          Icon(icon, size: 13, color: color),
          const SizedBox(width: 4),
          Text(
            label,
            style: UgiTheme.monoStyle(
              size: 10.5,
              weight: FontWeight.w700,
              color: color,
            ),
          ),
        ],
      ),
    );
  }
}

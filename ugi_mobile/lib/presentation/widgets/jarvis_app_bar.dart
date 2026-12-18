import 'package:flutter/material.dart';
import 'package:google_fonts/google_fonts.dart';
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
    this.title = 'UGI AI OS',
    this.actions,
    this.onLanguageTap,
  });

  @override
  Size get preferredSize => const Size.fromHeight(60);

  @override
  Widget build(BuildContext context) {
    return Container(
      decoration: BoxDecoration(
        color: UgiTheme.surface.withValues(alpha: 0.92),
        border: const Border(
          bottom: BorderSide(color: UgiTheme.surfaceBorder, width: 0.6),
        ),
      ),
      child: SafeArea(
        bottom: false,
        child: Padding(
          padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 8),
          child: Row(
            children: [
              Row(
                mainAxisSize: MainAxisSize.min,
                children: [
                  ClipRRect(
                    borderRadius: BorderRadius.circular(8),
                    child: Image.asset(
                      'assets/images/ugi_logo.png',
                      width: 28,
                      height: 28,
                      fit: BoxFit.contain,
                      errorBuilder: (_, __, ___) => Container(
                        width: 10,
                        height: 10,
                        decoration: const BoxDecoration(
                          shape: BoxShape.circle,
                          color: UgiTheme.cyan,
                        ),
                      ),
                    ),
                  ),
                  const SizedBox(width: 8),
                  Text(
                    'PENTHER',
                    maxLines: 1,
                    overflow: TextOverflow.ellipsis,
                    style: GoogleFonts.inter(
                      fontSize: 15,
                      fontWeight: FontWeight.w700,
                      letterSpacing: -0.4,
                      color: UgiTheme.textPrimary,
                    ),
                  ),
                ],
              ),
              const SizedBox(width: 8),
              Expanded(
                child: Align(
                  alignment: Alignment.centerRight,
                  child: FittedBox(
                    fit: BoxFit.scaleDown,
                    alignment: Alignment.centerRight,
                    child: Row(
                      mainAxisSize: MainAxisSize.min,
                      children: [
              StreamBuilder<DeviceTelemetry>(
                stream: DeviceIntelligenceService().telemetryStream,
                initialData: DeviceIntelligenceService().currentTelemetry,
                builder: (context, snap) {
                  final telemetry = snap.data ?? DeviceTelemetry();
                  return Row(
                    children: [
                      Icon(
                        telemetry.isCharging ? Icons.battery_charging_full : Icons.battery_std,
                        size: 16,
                        color: telemetry.batteryLevel > 20 ? UgiTheme.emerald : UgiTheme.rose,
                      ),
                      const SizedBox(width: 2),
                      Text(
                        '${telemetry.batteryLevel}%',
                        style: const TextStyle(fontSize: 10, fontWeight: FontWeight.bold),
                      ),
                      const SizedBox(width: 8),
                    ],
                  );
                },
              ),
              StreamBuilder<DesktopConnectionStatus>(
                stream: PcConnectionService().statusStream,
                initialData: PcConnectionService().status,
                builder: (context, snap) {
                  final status = snap.data ?? DesktopConnectionStatus.disconnected;
                  final isOnline = status == DesktopConnectionStatus.authenticated || status == DesktopConnectionStatus.connected;
                  return Container(
                    padding: const EdgeInsets.symmetric(horizontal: 6, vertical: 2),
                    margin: const EdgeInsets.only(right: 8),
                    decoration: BoxDecoration(
                      color: isOnline ? UgiTheme.emerald.withValues(alpha: 0.15) : Colors.white10,
                      borderRadius: BorderRadius.circular(6),
                      border: Border.all(
                        color: isOnline ? UgiTheme.emerald.withValues(alpha: 0.5) : UgiTheme.surfaceBorder,
                        width: 0.8,
                      ),
                    ),
                    child: Row(
                      children: [
                        Icon(
                          Icons.laptop_chromebook,
                          size: 12,
                          color: isOnline ? UgiTheme.emerald : UgiTheme.textMuted,
                        ),
                        const SizedBox(width: 3),
                        Text(
                          isOnline ? 'PC SYNC' : 'OFFLINE',
                          style: TextStyle(
                            fontSize: 9,
                            fontWeight: FontWeight.w700,
                            color: isOnline ? UgiTheme.emerald : UgiTheme.textMuted,
                          ),
                        ),
                      ],
                    ),
                  );
                },
              ),
              InkWell(
                onTap: onLanguageTap,
                borderRadius: BorderRadius.circular(8),
                child: Container(
                  padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 4),
                  decoration: BoxDecoration(
                    color: UgiTheme.cyan.withValues(alpha: 0.12),
                    borderRadius: BorderRadius.circular(8),
                    border: Border.all(color: UgiTheme.cyan.withValues(alpha: 0.3)),
                  ),
                  child: Row(
                    children: [
                      const Icon(Icons.language, size: 14, color: UgiTheme.cyan),
                      const SizedBox(width: 4),
                      Text(
                        VoiceService().currentLanguage.nativeLabel,
                        style: const TextStyle(fontSize: 10, fontWeight: FontWeight.bold, color: UgiTheme.cyan),
                      ),
                    ],
                  ),
                ),
              ),
              ...?actions,
                      ],
                    ),
                  ),
                ),
              ),
            ],
          ),
        ),
      ),
    );
  }
}

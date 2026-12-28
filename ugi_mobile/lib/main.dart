import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'core/theme/ugi_theme.dart';
import 'core/ugi_core.dart';
import 'services/device_control_service.dart';
import 'services/dynamic_island_service.dart';
import 'presentation/screens/dashboard_screen.dart';

final GlobalKey<NavigatorState> pentherNavigatorKey = GlobalKey<NavigatorState>();

void main() async {
  WidgetsFlutterBinding.ensureInitialized();

  // iOS-style edge-to-edge dark system bars
  SystemChrome.setSystemUIOverlayStyle(
    const SystemUiOverlayStyle(
      statusBarColor: Colors.transparent,
      statusBarIconBrightness: Brightness.light,
      systemNavigationBarColor: UgiTheme.surface,
      systemNavigationBarIconBrightness: Brightness.light,
    ),
  );

  // Initialize UGI Core & Foundation Services
  await UgiCore().initialize();
  await DeviceControlService().initialize();
  DynamicIslandBridge().initialize();

  runApp(const UgiMobileApp());
}

class _IosScrollBehavior extends ScrollBehavior {
  const _IosScrollBehavior();

  @override
  ScrollPhysics getScrollPhysics(BuildContext context) {
    return const BouncingScrollPhysics(parent: AlwaysScrollableScrollPhysics());
  }
}

class UgiMobileApp extends StatelessWidget {
  const UgiMobileApp({super.key});

  @override
  Widget build(BuildContext context) {
    return MaterialApp(
      navigatorKey: pentherNavigatorKey,
      title: 'PENTHER',
      debugShowCheckedModeBanner: false,
      theme: UgiTheme.darkTheme,
      scrollBehavior: const _IosScrollBehavior(),
      builder: (context, child) {
        // Clamp extreme system font scaling so UI stays crisp & overflow-free across all Android devices
        final mq = MediaQuery.of(context);
        final clampedScale = mq.textScaler.scale(1.0).clamp(0.85, 1.15);
        return MediaQuery(
          data: mq.copyWith(textScaler: TextScaler.linear(clampedScale)),
          child: child ?? const SizedBox.shrink(),
        );
      },
      home: const DashboardScreen(),
    );
  }
}

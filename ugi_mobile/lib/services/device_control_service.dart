import 'dart:async';
import 'dart:convert';
import 'package:flutter/services.dart';
import 'package:flutter_local_notifications/flutter_local_notifications.dart';
import 'package:http/http.dart' as http;
import 'package:permission_handler/permission_handler.dart';
import '../core/models/note_item.dart';
import 'device_intelligence_service.dart';
import 'dynamic_island_service.dart';
import 'notes_service.dart';
import 'pc_connection_service.dart';
import 'security_service.dart';

enum SmartPhoneMode { normal, driving, sleep, meeting }

class DeviceControlService {
  static final DeviceControlService _instance = DeviceControlService._internal();
  factory DeviceControlService() => _instance;
  DeviceControlService._internal();

  static const MethodChannel _channel = MethodChannel('com.ugi.ai.ugi_mobile/device_control');
  static const EventChannel _shakeChannel = EventChannel('com.ugi.ai.ugi_mobile/shake_events');

  final FlutterLocalNotificationsPlugin _notifications = FlutterLocalNotificationsPlugin();
  bool _notificationsInitialized = false;

  final _shakeStreamController = StreamController<void>.broadcast();
  Stream<void> get shakeStream => _shakeStreamController.stream;

  final _modeStreamController = StreamController<SmartPhoneMode>.broadcast();
  Stream<SmartPhoneMode> get modeStream => _modeStreamController.stream;

  SmartPhoneMode _activeMode = SmartPhoneMode.normal;
  SmartPhoneMode get activeMode => _activeMode;

  bool _flashlightOn = false;
  bool get flashlightOn => _flashlightOn;

  bool _shakeEnabled = true;
  bool get shakeEnabled => _shakeEnabled;

  String? _lastContactName;
  String? get lastContactName => _lastContactName;

  Future<String> Function()? _pendingConfirmationAction;
  bool get hasPendingConfirmation => _pendingConfirmationAction != null;

  String? _pendingWhatsAppContact;
  String? _pendingWhatsAppPhone;
  List<Map<String, String>> _pendingContactChoices = [];
  String _pendingChoiceMessage = '';

  final List<String> _searchHistory = [];
  List<String> get searchHistory => List.unmodifiable(_searchHistory);

  StreamSubscription<dynamic>? _shakeSub;

  Future<void> initialize() async {
    if (!_notificationsInitialized) {
      try {
        const androidInit = AndroidInitializationSettings('@mipmap/ic_launcher');
        const initSettings = InitializationSettings(android: androidInit);
        await _notifications.initialize(initSettings);
      } catch (_) {}
      _notificationsInitialized = true;
    }

    _shakeSub ??= _shakeChannel.receiveBroadcastStream().listen((event) {
      if (event == 'shake' && _shakeEnabled) {
        HapticFeedback.heavyImpact();
        _shakeStreamController.add(null);
      }
    }, onError: (_) {});
  }

  Future<void> setShakeEnabled(bool enabled) async {
    _shakeEnabled = enabled;
    try {
      await _channel.invokeMethod('setShakeEnabled', {'enabled': enabled});
    } catch (_) {}
  }

  Future<bool> toggleFlashlight({bool? on}) async {
    final target = on ?? !_flashlightOn;
    try {
      final ok = await _channel.invokeMethod<bool>('toggleFlashlight', {'on': target}) ?? false;
      if (ok) _flashlightOn = target;
      return ok;
    } catch (_) {
      return false;
    }
  }

  Future<bool> setRingerMode(String mode) async {
    try {
      return await _channel.invokeMethod<bool>('setRingerMode', {'mode': mode}) ?? false;
    } catch (_) {
      return false;
    }
  }

  Future<bool> setVolume(int percent) async {
    try {
      return await _channel.invokeMethod<bool>('setVolume', {'percent': percent}) ?? false;
    } catch (_) {
      return false;
    }
  }

  Future<bool> setBrightness(double value) async {
    try {
      return await _channel.invokeMethod<bool>('setBrightness', {'value': value}) ?? false;
    } catch (_) {
      return false;
    }
  }

  Future<String?> openApp(String query) async {
    try {
      return await _channel.invokeMethod<String?>('openApp', {'query': query});
    } catch (_) {
      return null;
    }
  }

  Future<bool> playSiriChime() async {
    try {
      return await _channel.invokeMethod<bool>('playSiriChime') ?? false;
    } catch (_) {
      return false;
    }
  }

  Future<bool> openSystemPanel(String panel) async {
    try {
      return await _channel.invokeMethod<bool>('openSystemPanel', {'panel': panel}) ?? false;
    } catch (_) {
      return false;
    }
  }

  Future<List<Map<String, String>>> findContacts(String target) async {
    await Permission.contacts.request();
    try {
      final res = await _channel.invokeMethod<dynamic>('findContacts', {'target': target});
      if (res is List) {
        return res
            .whereType<Map>()
            .map((e) => Map<String, String>.from(e.map((k, v) => MapEntry(k.toString(), v.toString()))))
            .toList();
      }
      return [];
    } catch (_) {
      return [];
    }
  }

  Future<Map<String, dynamic>> resolveContact(String target) async {
    if (RegExp(r'[a-zA-Z\u0A80-\u0AFF\u0900-\u097F]').hasMatch(target)) {
      await Permission.contacts.request();
    }
    try {
      final res = await _channel.invokeMethod<dynamic>('resolveContact', {'target': target});
      if (res is Map) return Map<String, dynamic>.from(res);
      return {'found': false, 'reason': 'not_found'};
    } catch (_) {
      return {'found': false, 'reason': 'error'};
    }
  }

  Future<Map<String, dynamic>> makeCall(String target) async {
    if (RegExp(r'[a-zA-Z\u0A80-\u0AFF\u0900-\u097F]').hasMatch(target)) {
      await Permission.contacts.request();
    }
    await Permission.phone.request();
    try {
      final res = await _channel.invokeMethod<dynamic>('makeCall', {'target': target});
      if (res is Map) {
        return Map<String, dynamic>.from(res);
      }
      return {'called': res == true, 'contactName': target};
    } catch (_) {
      return {'called': false, 'contactName': ''};
    }
  }

  Future<Map<String, dynamic>> openWhatsApp(String target, String message) async {
    if (target.trim().isNotEmpty && RegExp(r'[a-zA-Z\u0A80-\u0AFF\u0900-\u097F]').hasMatch(target)) {
      await Permission.contacts.request();
    }
    try {
      final res = await _channel.invokeMethod<dynamic>('openWhatsApp', {
        'target': target,
        'message': message,
      });
      if (res is Map) return Map<String, dynamic>.from(res);
      return {'opened': res == true, 'contactName': target, 'hasContact': false};
    } catch (_) {
      return {'opened': false, 'contactName': '', 'hasContact': false};
    }
  }

  Future<bool> playYouTube(String query) async {
    String videoId = '';
    try {
      final searchUri = Uri.https('www.youtube.com', '/results', {'search_query': query});
      final resp = await http.get(
        searchUri,
        headers: const {'User-Agent': 'Mozilla/5.0'},
      ).timeout(const Duration(seconds: 3));
      if (resp.statusCode == 200) {
        final match = RegExp(r'"videoId":"([a-zA-Z0-9_-]{11})"').firstMatch(resp.body);
        if (match != null) {
          videoId = match.group(1) ?? '';
        }
      }
    } catch (_) {}
    try {
      return await _channel.invokeMethod<bool>('playYouTube', {
            'query': query,
            'videoId': videoId,
          }) ??
          false;
    } catch (_) {
      return false;
    }
  }

  Future<bool> navigateMaps(String destination) async {
    try {
      return await _channel.invokeMethod<bool>('navigateMaps', {'destination': destination}) ?? false;
    } catch (_) {
      return false;
    }
  }

  Future<bool> googleSearch(String query) async {
    try {
      return await _channel.invokeMethod<bool>('googleSearch', {'query': query}) ?? false;
    } catch (_) {
      return false;
    }
  }

  Future<bool> mediaControl(String action) async {
    try {
      return await _channel.invokeMethod<bool>('mediaControl', {'action': action}) ?? false;
    } catch (_) {
      return false;
    }
  }

  Future<bool> openCameraApp({bool front = false}) async {
    await Permission.camera.request();
    try {
      return await _channel.invokeMethod<bool>('openCameraApp', {'front': front}) ?? false;
    } catch (_) {
      return false;
    }
  }

  Future<bool> openGallery() async {
    await Permission.photos.request();
    try {
      return await _channel.invokeMethod<bool>('openGallery') ?? false;
    } catch (_) {
      return false;
    }
  }

  Future<Map<String, dynamic>> getCurrentLocation() async {
    await Permission.locationWhenInUse.request();
    try {
      final res = await _channel.invokeMethod<dynamic>('getCurrentLocation');
      if (res is Map) return Map<String, dynamic>.from(res);
      return {'ok': false, 'reason': 'unavailable'};
    } catch (_) {
      return {'ok': false, 'reason': 'error'};
    }
  }

  Future<Map<String, dynamic>> sendLatestScreenshotWhatsApp(String target) async {
    await Permission.photos.request();
    if (target.trim().isNotEmpty) {
      await Permission.contacts.request();
    }
    try {
      final res = await _channel.invokeMethod<dynamic>('sendLatestScreenshotWhatsApp', {'target': target});
      if (res is Map) return Map<String, dynamic>.from(res);
      return {'sent': false, 'contactName': target};
    } catch (_) {
      return {'sent': false, 'contactName': target};
    }
  }

  Future<bool> setAlarm(int hour, int minute, {String label = 'PENTHER Alarm'}) async {
    try {
      return await _channel.invokeMethod<bool>('setAlarm', {
        'hour': hour,
        'minute': minute,
        'label': label,
      }) ?? false;
    } catch (_) {
      return false;
    }
  }

  Future<bool> setTimer(int seconds, {String label = 'PENTHER Timer'}) async {
    DynamicIslandBridge().setLiveActivity(
      status: 'Timer ${(seconds ~/ 60)}m',
      subtitle: label,
      mode: 'timer',
    );
    try {
      return await _channel.invokeMethod<bool>('setTimer', {
        'seconds': seconds,
        'label': label,
      }) ?? false;
    } catch (_) {
      return false;
    }
  }

  Future<bool> scheduleReminder({
    required Duration delay,
    required String message,
  }) async {
    final perm = await Permission.notification.request();
    if (!perm.isGranted) {
      return false;
    }
    if (!_notificationsInitialized) {
      await initialize();
    }
    DynamicIslandBridge().setLiveActivity(
      status: 'Reminder ${delay.inMinutes}m',
      subtitle: message,
      mode: 'timer',
    );
    final triggerAt = DateTime.now().add(delay).millisecondsSinceEpoch;
    final id = (DateTime.now().millisecondsSinceEpoch ~/ 1000) & 0x7FFFFFFF;
    try {
      return await _channel.invokeMethod<bool>('scheduleReminder', {
        'id': id,
        'triggerAtMillis': triggerAt,
        'title': 'PENTHER રિમાઇન્ડર',
        'message': message,
      }) ?? false;
    } catch (_) {
      return false;
    }
  }

  Future<String> applySmartMode(SmartPhoneMode mode, {String lang = 'gu'}) async {
    _activeMode = mode;
    _modeStreamController.add(mode);

    switch (mode) {
      case SmartPhoneMode.driving:
        await setVolume(85);
        await openSystemPanel('bluetooth');
        DynamicIslandBridge().setLiveActivity(
          status: 'Driving Mode',
          subtitle: 'Voice Ready',
          mode: 'driving',
        );
        return lang == 'gu'
            ? 'ડ્રાઇવિંગ મોડ ચાલુ કર્યો છે. વોલ્યુમ 85% સેટ છે અને બ્લૂટૂથ પેનલ ખોલી છે.'
            : lang == 'hi'
                ? 'ड्राइविंग मोड चालू किया गया है। वॉल्यूम 85% पर सेट है।'
                : 'Driving Mode activated. Volume set to 85% and Bluetooth panel opened.';

      case SmartPhoneMode.sleep:
        await setBrightness(0.1);
        await setRingerMode('silent');
        DynamicIslandBridge().setLiveActivity(
          status: 'Sleep Mode',
          subtitle: 'Silent',
          mode: 'sleep',
        );
        return lang == 'gu'
            ? 'સ્લીપ મોડ ચાલુ કર્યો છે. બ્રાઇટનેસ ઓછી અને ફોન સાયલન્ટ કરી દીધો છે.'
            : lang == 'hi'
                ? 'स्लीप मोड चालू किया गया है। ब्राइटनेस कम और फोन साइलेंट है।'
                : 'Sleep Mode activated. Brightness dimmed and phone set to silent.';

      case SmartPhoneMode.meeting:
        await setRingerMode('vibrate');
        DynamicIslandBridge().setLiveActivity(
          status: 'Meeting Mode',
          subtitle: 'Vibrate',
          mode: 'meeting',
        );
        return lang == 'gu'
            ? 'મીટિંગ મોડ ચાલુ કર્યો છે. ફોન વાઇબ્રેટ મોડ પર મૂકી દીધો છે.'
            : lang == 'hi'
                ? 'मीटिंग मोड चालू किया गया है। फोन वाइब्रेट मोड पर है।'
                : 'Meeting Mode activated. Phone switched to vibrate.';

      case SmartPhoneMode.normal:
        await setBrightness(0.65);
        await setRingerMode('normal');
        DynamicIslandBridge().clearLiveActivity();
        return lang == 'gu'
            ? 'નોર્મલ મોડ પાછો ચાલુ કરી દીધો છે.'
            : lang == 'hi'
                ? 'सामान्य मोड वापस चालू कर दिया गया है।'
                : 'Normal Mode restored.';
    }
  }

  Future<String?> captureOrPickImage({required bool fromCamera}) async {
    if (fromCamera) {
      await Permission.camera.request();
    }
    try {
      return await _channel.invokeMethod<String?>('captureOrPickImage', {
        'fromCamera': fromCamera,
      });
    } catch (_) {
      return null;
    }
  }

  Future<bool> hasNotificationAccess() async {
    try {
      return await _channel.invokeMethod<bool>('hasNotificationAccess') ?? false;
    } catch (_) {
      return false;
    }
  }

  Future<void> requestNotificationAccess() async {
    try {
      await _channel.invokeMethod('requestNotificationAccess');
    } catch (_) {}
  }

  Future<List<Map<String, dynamic>>> getRecentNotifications({String? appFilter, int limit = 5}) async {
    try {
      final raw = await _channel.invokeMethod<List<dynamic>>('getRecentNotifications', {
        'appFilter': appFilter,
        'limit': limit,
      });
      if (raw == null) return [];
      return raw.map((e) => Map<String, dynamic>.from(e as Map)).toList();
    } catch (_) {
      return [];
    }
  }

  Future<String> buildNotificationSummary({String? appFilter, String lang = 'gu'}) async {
    final hasAccess = await hasNotificationAccess();
    if (!hasAccess) {
      await requestNotificationAccess();
      return lang == 'gu'
          ? 'મેસેજ અને નોટિફિકેશન વાંચવા માટે કૃપા કરીને સેટિંગ્સમાં "PENTHER Notification Reader" ચાલુ કરો.'
          : lang == 'hi'
              ? 'मैसेज पढ़ने के लिए कृपया सेटिंग्स में "PENTHER Notification Reader" चालू करें।'
              : 'Please enable "PENTHER Notification Reader" in Notification Access settings so I can read your messages.';
    }

    final items = await getRecentNotifications(appFilter: appFilter, limit: 3);
    if (items.isEmpty) {
      final label = appFilter == 'whatsapp' ? 'WhatsApp' : 'ફોન';
      return lang == 'gu'
          ? 'હાલમાં $label પર કોઈ નવો મેસેજ નોટિફિકેશનમાં આવ્યો નથી.'
          : lang == 'hi'
              ? 'अभी $label पर कोई नया मैसेज नहीं आया है।'
              : 'No recent messages found in $label notifications.';
    }

    final buffer = StringBuffer();
    if (lang == 'gu') {
      buffer.write(appFilter == 'whatsapp'
          ? 'વોટ્સએપ પર ${items.length} મેસેજ આવ્યા છે: '
          : 'તમારા છેલ્લા ${items.length} નોટિફિકેશન છે: ');
      for (int i = 0; i < items.length; i++) {
        final sender = items[i]['sender'] ?? 'Unknown';
        final text = items[i]['text'] ?? '';
        buffer.write('${i + 1}. $sender નો મેસેજ છે: "$text". ');
      }
    } else if (lang == 'hi') {
      buffer.write('आपके ${items.length} नए मैसेज हैं: ');
      for (int i = 0; i < items.length; i++) {
        final sender = items[i]['sender'] ?? 'Unknown';
        final text = items[i]['text'] ?? '';
        buffer.write('${i + 1}. $sender का मैसेज है: "$text". ');
      }
    } else {
      buffer.write('You have ${items.length} recent messages: ');
      for (int i = 0; i < items.length; i++) {
        final sender = items[i]['sender'] ?? 'Unknown';
        final text = items[i]['text'] ?? '';
        buffer.write('${i + 1}. From $sender: "$text". ');
      }
    }
    return buffer.toString().trim();
  }

  String _normalizeTypos(String input) {
    var out = input.trim().toLowerCase();
    const replacements = {
      'whstapp': 'whatsapp',
      'whtsapp': 'whatsapp',
      'whatapp': 'whatsapp',
      'watsapp': 'whatsapp',
      'whatsap': 'whatsapp',
      'wtsp': 'whatsapp',
      'youtbe': 'youtube',
      'youtub': 'youtube',
      'utube': 'youtube',
      'gogle': 'google',
      'googl': 'google',
      'scrinshort': 'screenshot',
      'scrinshot': 'screenshot',
      'screnshot': 'screenshot',
      'screenshort': 'screenshot',
      'camero': 'camera',
      'camra': 'camera',
      'kemero': 'camera',
      'selfi': 'selfie',
      'galery': 'gallery',
      'gellery': 'gallery',
      'alram': 'alarm',
      'alaram': 'alarm',
      'blutooth': 'bluetooth',
      'blututh': 'bluetooth',
      'flaslight': 'flashlight',
      'tarch': 'torch',
      'kilomitar': 'kilometer',
      'kilometar': 'kilometer',
      'km': 'kilometer',
      'atyar na': 'current',
      'atyarna': 'current',
    };
    replacements.forEach((k, v) {
      out = out.replaceAll(RegExp('\\b$k\\b'), v);
    });
    return out;
  }

  /// Auto-formats messy Roman Gujarati / Hinglish questions into clean search queries.
  String formatNaturalQuery(String raw) {
    var out = _normalizeTypos(raw);
    const wordMap = {
      'maru gam': '',
      'mara': 'my',
      'maru': 'my',
      'thi': 'from',
      'ketla': 'how many',
      'dur': 'far',
      'che': '',
      'chhe': '',
      'su': 'what',
      'shu': 'what',
      'kya': 'where',
      'kone': 'who',
      'kyare': 'when',
      'kem': 'why',
      'location': 'location',
      'current': 'current',
    };
    wordMap.forEach((k, v) {
      out = out.replaceAll(RegExp('\\b$k\\b', caseSensitive: false), v);
    });
    return out.replaceAll(RegExp(r'\s+'), ' ').trim();
  }

  String? _trySolveMath(String raw, String lang) {
    final s = raw.toLowerCase();
    final nums = RegExp(r'\d+(?:\.\d+)?').allMatches(s).map((m) => double.parse(m.group(0)!)).toList();
    if (nums.length < 2) return null;

    double? ans;
    final a = nums[0];
    final b = nums[1];

    if (s.contains('ગુણ્યા') || s.contains('multiply') || s.contains('into') || s.contains('*') || s.contains('x ')) {
      ans = a * b;
    } else if (s.contains('ભાગ્યા') || s.contains('divide') || s.contains('/')) {
      if (b == 0) return lang == 'gu' ? 'શૂન્ય વડે ભાગાકાર શક્ય નથી.' : 'Cannot divide by zero.';
      ans = a / b;
    } else if (s.contains('ટકા') || s.contains('percent') || s.contains('%')) {
      ans = (a * b) / 100.0;
    } else if (s.contains('ઓછા') || s.contains('બાદ') || s.contains('minus') || s.contains('-')) {
      ans = a - b;
    } else if (s.contains('વત્તા') || s.contains('plus') || s.contains('+')) {
      ans = a + b;
    } else {
      return null;
    }

    final formatted = ans == ans.roundToDouble() ? ans.toInt().toString() : ans.toStringAsFixed(2);
    return lang == 'gu'
        ? 'તેનો જવાબ $formatted થાય છે.'
        : lang == 'hi'
            ? 'इसका जवाब $formatted होता है।'
            : 'The answer is $formatted.';
  }

  Future<String> _prepareWhatsAppSend(String name, String phoneOrTarget, String msg, String lang) async {
    _lastContactName = name;
    if (msg.trim().isEmpty) {
      _pendingWhatsAppContact = name;
      _pendingWhatsAppPhone = phoneOrTarget;
      return lang == 'gu'
          ? '$name ને શું મેસેજ મોકલવો છે?'
          : lang == 'hi'
              ? '$name को क्या संदेश भेजना है?'
              : 'What message would you like to send to $name?';
    }

    _pendingConfirmationAction = () async {
      final res = await openWhatsApp(phoneOrTarget, msg);
      if (res['installed'] == false) {
        return lang == 'gu'
            ? 'આ ફોનમાં WhatsApp કે WhatsApp Business ઇન્સ્ટોલ નથી.'
            : 'WhatsApp is not installed on this device.';
      }
      if (res['opened'] == true) {
        return lang == 'gu'
            ? 'WhatsApp માં $name ને મેસેજ તૈયાર કરીને ખોલ્યો છે.'
            : lang == 'hi'
                ? 'WhatsApp में $name के लिए संदेश तैयार कर दिया है।'
                : 'Opened WhatsApp with your message for $name.';
      }
      return lang == 'gu'
          ? 'WhatsApp ખોલવામાં સમસ્યા આવી છે.'
          : 'Could not open WhatsApp.';
    };

    return lang == 'gu'
        ? 'બરાબર, $name ને મેસેજ મોકલતાં પહેલાં એકવાર confirm કરશો? મેસેજ: "$msg" (હા/ના)'
        : lang == 'hi'
            ? 'ठीक है, $name को यह संदेश भेजने से पहले कन्फर्म करें? "$msg" (हाँ/नहीं)'
            : 'Confirm sending WhatsApp message to $name: "$msg"? (Yes/No)';
  }

  Future<String> _performSmartSearch(String query, String lang) async {
    final clean = query.trim();
    if (clean.isEmpty) {
      return lang == 'gu' ? 'શું શોધવું છે તે જણાવો.' : 'Tell me what you want to search for.';
    }
    if (DeviceIntelligenceService().currentTelemetry.networkType == 'Offline') {
      return lang == 'gu'
          ? 'ઈન્ટરનેટ કનેક્શન નથી. કૃપા કરીને Wi-Fi અથવા મોબાઈલ ડેટા ચાલુ કરો.'
          : 'No internet connection. Please turn on Wi-Fi or mobile data.';
    }

    _searchHistory.remove(clean);
    _searchHistory.insert(0, clean);
    if (_searchHistory.length > 20) _searchHistory.removeLast();

    String? summary;
    String? sourceUrl;
    try {
      final uri = Uri.https('api.duckduckgo.com', '/', {
        'q': clean,
        'format': 'json',
        'no_html': '1',
        'skip_disambig': '1',
      });
      final resp = await http.get(uri).timeout(const Duration(seconds: 4));
      if (resp.statusCode == 200) {
        final data = jsonDecode(resp.body) as Map<String, dynamic>;
        final abs = (data['AbstractText'] as String?)?.trim() ?? '';
        final url = (data['AbstractURL'] as String?)?.trim() ?? '';
        if (abs.isNotEmpty) {
          summary = abs.length > 260 ? '${abs.substring(0, 260)}...' : abs;
          sourceUrl = url;
        }
      }
    } catch (_) {}

    await googleSearch(clean);
    if (summary != null) {
      final linkPart = (sourceUrl != null && sourceUrl.isNotEmpty) ? '\n$sourceUrl' : '';
      return lang == 'gu'
          ? 'Google પર "$clean" ખોલ્યું છે.\nસારાંશ: $summary$linkPart'
          : 'Opened Google for "$clean".\nSummary: $summary$linkPart';
    }
    return lang == 'gu'
        ? 'Google પર "$clean" શોધી રહ્યો છું.'
        : lang == 'hi'
            ? 'Google पर "$clean" खोज रहा हूँ।'
            : 'Searching Google for "$clean".';
  }

  /// Parses Gujarati, Hindi, or English natural voice/text commands for phone control.
  /// Returns a localized confirmation string if executed, or `null` if not a device command.
  Future<String?> tryExecuteDeviceCommand(String rawInput, String lang) async {
    final lower = _normalizeTypos(rawInput);

    // Handle pending contact disambiguation (e.g., "1" or full contact name)
    if (_pendingContactChoices.isNotEmpty) {
      if (lower == 'cancel' || lower == 'ના' || lower == 'રદ' || lower == 'no') {
        _pendingContactChoices = [];
        _pendingChoiceMessage = '';
        return lang == 'gu' ? 'બરાબર, રદ કર્યું.' : 'Okay, cancelled.';
      }
      Map<String, String>? picked;
      final idxMatch = RegExp(r'^(\d+)$').firstMatch(lower.trim());
      if (idxMatch != null) {
        final idx = int.parse(idxMatch.group(1)!) - 1;
        if (idx >= 0 && idx < _pendingContactChoices.length) {
          picked = _pendingContactChoices[idx];
        }
      } else {
        for (final c in _pendingContactChoices) {
          if ((c['name'] ?? '').toLowerCase().contains(lower.trim())) {
            picked = c;
            break;
          }
        }
      }
      if (picked != null) {
        final name = picked['name'] ?? '';
        final phone = picked['phone'] ?? '';
        final savedMsg = _pendingChoiceMessage;
        _pendingContactChoices = [];
        _pendingChoiceMessage = '';
        return await _prepareWhatsAppSend(name, phone, savedMsg, lang);
      }
    }

    // Handle multi-turn WhatsApp message body when assistant asked "What message to send?"
    if (_pendingWhatsAppContact != null) {
      if (lower == 'cancel' || lower == 'ના' || lower == 'રદ' || lower == 'no') {
        _pendingWhatsAppContact = null;
        _pendingWhatsAppPhone = null;
        return lang == 'gu' ? 'બરાબર, મેસેજ રદ કર્યો છે.' : 'Okay, message cancelled.';
      }
      final name = _pendingWhatsAppContact!;
      final phone = _pendingWhatsAppPhone ?? name;
      _pendingWhatsAppContact = null;
      _pendingWhatsAppPhone = null;
      return await _prepareWhatsAppSend(name, phone, rawInput.trim(), lang);
    }

    // Handle pending confirmation (Call / WhatsApp / Delete)
    if (_pendingConfirmationAction != null) {
      if (lower == 'yes' || lower == 'y' || lower == 'confirm' || lower == 'ok' ||
          lower == 'હા' || lower == 'કરો' || lower == 'ha' || lower == 'haan' || lower == 'हाँ') {
        final action = _pendingConfirmationAction!;
        _pendingConfirmationAction = null;
        return await action();
      }
      if (lower == 'no' || lower == 'n' || lower == 'cancel' ||
          lower == 'ના' || lower == 'રદ' || lower == 'na' || lower == 'nahi' || lower == 'नहीं') {
        _pendingConfirmationAction = null;
        return lang == 'gu'
            ? 'બરાબર પાર્થ, એક્શન રદ કરી દીધી છે.'
            : 'Okay Parth, action cancelled.';
      }
      // If user gave a new unrelated command, clear stale confirmation
      _pendingConfirmationAction = null;
    }

    // 0. Wake-Word & Friendly Best-Friend Greetings ("Parth")
    if (lower.contains('hey penther') ||
        lower.contains('hey panther') ||
        lower.contains('hey pentar') ||
        lower.contains('ok penther') ||
        lower.contains('હે પેન્થર') ||
        lower.contains('હેય પેન્થર')) {
      return lang == 'hi'
          ? 'Yes पार्थ! बोलो क्या मदद करूँ?'
          : lang == 'gu'
              ? 'Yes Parth! બોલો, શું મદદ કરું?'
              : 'Yes Parth! How can I help you?';
    }

    if (RegExp(r'^(hey+|hi+|hello+|hii+|helo|bol)\b', caseSensitive: false).hasMatch(lower) ||
        lower == 'હાય' ||
        lower == 'હેલો' ||
        lower == 'નમસ્તે' ||
        lower == 'બોલો' ||
        lower == 'બોલ' ||
        lower.startsWith('હાય ') ||
        lower.startsWith('હેલો ') ||
        lower.contains('કેમ છો') ||
        lower.contains('શું ચાલે છે') ||
        lower.contains('su chale')) {
      return lang == 'hi'
          ? 'हे पार्थ! बोलो भाई, आज क्या काम करना है?'
          : lang == 'gu'
              ? 'બોલો પાર્થ! કેમ છો ભાઈ? હું તૈયાર છું, બોલો આજે શું કરવું છે?'
              : 'Hey Parth! Always ready for you — tell me what we are doing today!';
    }

    if (lower.contains('where am i') ||
        lower.contains('whare i am') ||
        lower.contains('my location') ||
        lower.contains('hu kya chu') ||
        lower.contains('kya chu') ||
        lower.contains('હું ક્યાં છું') ||
        lower.contains('ક્યાં છું') ||
        lower.contains('મારું લોકેશન') ||
        lower.contains('मैं कहाँ हूँ')) {
      final loc = await getCurrentLocation();
      if (loc['ok'] == true) {
        final addr = (loc['address'] as String?)?.trim() ?? '';
        final lat = (loc['lat'] as num?)?.toStringAsFixed(4) ?? '';
        final lon = (loc['lon'] as num?)?.toStringAsFixed(4) ?? '';
        if (addr.isNotEmpty) {
          return lang == 'hi'
              ? 'पार्थ, अभी आप $addr के पास हैं।'
              : lang == 'gu'
                  ? 'પાર્થ, અત્યારે તમે $addr પાસે છો (GPS: $lat, $lon).'
                  : 'Parth, you are currently near $addr (GPS: $lat, $lon).';
        }
        return lang == 'gu'
            ? 'પાર્થ, તમારું હાલનું લોકેશન Lat: $lat, Lon: $lon છે.'
            : 'Parth, your current coordinates are Lat: $lat, Lon: $lon.';
      }
      return lang == 'gu'
          ? 'પાર્થ, લોકેશન મળ્યું નથી — કૃપા કરીને ફોનનું GPS (Location) ચાલુ કરો.'
          : 'Parth, I could not get your GPS location. Please enable Location services.';
    }

    final mathReply = _trySolveMath(lower, lang);
    if (mathReply != null) return mathReply;
    if (lower == 'time' ||
        lower.contains('સમય શું') ||
        lower.contains('કેટલા વાગ્યા') ||
        lower.contains('what time') ||
        lower.contains('samay su')) {
      final now = DateTime.now();
      final hh = now.hour > 12 ? now.hour - 12 : (now.hour == 0 ? 12 : now.hour);
      final mm = now.minute.toString().padLeft(2, '0');
      final ampm = now.hour >= 12 ? 'PM' : 'AM';
      return lang == 'gu' ? 'અત્યારે $hh:$mm $ampm થયા છે.' : 'The time is $hh:$mm $ampm.';
    }
    if (lower == 'date' || lower.contains('તારીખ') || lower.contains('what date') || lower.contains('tarikh')) {
      final now = DateTime.now();
      return lang == 'gu'
          ? 'આજે ${now.day}-${now.month}-${now.year} તારીખ છે.'
          : 'Today is ${now.day}-${now.month}-${now.year}.';
    }
    if (lower.contains('battery') || lower.contains('બેટરી')) {
      final bat = DeviceIntelligenceService().currentTelemetry.batteryLevel;
      return lang == 'gu' ? 'તમારા ફોનની બેટરી હાલ $bat% છે.' : 'Your phone battery is at $bat%.';
    }

    // 0B. Security & Unknown App Scan
    if (lower.contains('security scan') ||
        lower.contains('scan apps') ||
        lower.contains('unknown apps') ||
        lower.contains('ફોન સ્કેન') ||
        lower.contains('અજાણી એપ્સ') ||
        lower.contains('હેકર')) {
      final apps = await SecurityService().scanPhoneAppsForThreats();
      final high = apps.where((a) => a['riskLevel'] == 'HIGH').toList();
      if (apps.isEmpty) {
        return lang == 'gu'
            ? 'ફોન સ્કેન પૂર્ણ: કોઈ શંકાસ્પદ કે અજાણી એપ સંવેદનશીલ પરમિશન વાપરતી નથી.'
            : 'Security scan complete: No suspicious unknown apps detected.';
      }
      final topNames = apps.take(3).map((a) => a['appName']).join(', ');
      return lang == 'gu'
          ? 'ફોન સ્કેન પૂર્ણ: કુલ ${apps.length} એપ્સ સંવેદનશીલ પરમિશન વાપરે છે (${high.length} હાઈ-રિસ્ક): $topNames. વધુ વિગત Security Center માં જુઓ.'
          : 'Security scan found ${apps.length} apps with sensitive permissions (${high.length} high risk): $topNames.';
    }

    // 1. Flashlight / Torch
    if (lower.contains('torch') ||
        lower.contains('flashlight') ||
        lower.contains('ટોર્ચ') ||
        lower.contains('ફ્લેશ') ||
        lower.contains('टॉर्च') ||
        lower.contains('फ्लैश')) {
      final turnOff = lower.contains('off') ||
          lower.contains('બંધ') ||
          lower.contains('बंद');
      final ok = await toggleFlashlight(on: !turnOff);
      if (ok) {
        if (turnOff) {
          return lang == 'gu'
              ? 'ફ્લેશલાઇટ બંધ કરી દીધી છે.'
              : lang == 'hi'
                  ? 'फ्लैशलाइट बंद कर दी गई है।'
                  : 'Flashlight turned off.';
        }
        return lang == 'gu'
            ? 'ફ્લેશલાઇટ ચાલુ કરી દીધી છે.'
            : lang == 'hi'
                ? 'फ्लैशलाइट चालू कर दी गई है।'
                : 'Flashlight turned on.';
      }
      return lang == 'gu'
          ? 'આ ફોનમાં ફ્લેશલાઇટ ઉપલબ્ધ નથી અથવા કેમેરા વ્યસ્ત છે.'
          : 'Flashlight is unavailable on this device.';
    }

    // 2. Smart Modes
    if (lower.contains('driving mode') || lower.contains('ડ્રાઇવિંગ') || lower.contains('ड्राइविंग')) {
      return applySmartMode(SmartPhoneMode.driving, lang: lang);
    }
    if (lower.contains('sleep mode') || lower.contains('night mode') || lower.contains('સ્લીપ') || lower.contains('स्लीप')) {
      return applySmartMode(SmartPhoneMode.sleep, lang: lang);
    }
    if (lower.contains('meeting mode') || lower.contains('મીટિંગ') || lower.contains('मीटिंग')) {
      return applySmartMode(SmartPhoneMode.meeting, lang: lang);
    }
    if (lower.contains('normal mode') || lower.contains('નોર્મલ મોડ') || lower.contains('सामान्य मोड')) {
      return applySmartMode(SmartPhoneMode.normal, lang: lang);
    }

    // 3. Unmute / Silent / Vibrate ringer (check unmute BEFORE mute!)
    if (lower.contains('unmute') || lower.contains('ring mode') || lower.contains('રિંગ ચાલુ')) {
      await setRingerMode('normal');
      return lang == 'gu'
          ? 'ફોન નોર્મલ રિંગ મોડ પર મૂક્યો છે.'
          : 'Phone set to normal ring mode.';
    }
    if (lower.contains('silent') || RegExp(r'\bmute\b').hasMatch(lower) || lower.contains('સાયલન્ટ') || lower.contains('साइलेंट')) {
      await setRingerMode('silent');
      return lang == 'gu'
          ? 'ફોન સાયલન્ટ મોડ પર મૂકી દીધો છે.'
          : lang == 'hi'
              ? 'फोन साइलेंट मोड पर कर दिया गया है।'
              : 'Phone set to silent mode.';
    }
    if (lower.contains('vibrate') || lower.contains('વાઇબ્રેટ') || lower.contains('वाइब्रेट')) {
      await setRingerMode('vibrate');
      return lang == 'gu'
          ? 'ફોન વાઇબ્રેટ મોડ પર મૂકી દીધો છે.'
          : lang == 'hi'
              ? 'फोन वाइब्रेट मोड पर कर दिया गया है।'
              : 'Phone set to vibrate mode.';
    }

    // 4. Volume control
    if (lower.contains('volume') || lower.contains('વોલ્યુમ') || lower.contains('અવાજ') || lower.contains('वॉल्यूम')) {
      final numMatch = RegExp(r'(\d{1,3})').firstMatch(lower);
      int pct = numMatch != null ? int.parse(numMatch.group(1)!) : 50;
      if (numMatch == null) {
        if (lower.contains('full') || lower.contains('max') || lower.contains('વધાર') || lower.contains('ફુલ') || lower.contains('बढ़ा')) {
          pct = 90;
        } else if (lower.contains('low') || lower.contains('down') || lower.contains('ઓછ') || lower.contains('कम')) {
          pct = 25;
        }
      }
      await setVolume(pct);
      return lang == 'gu'
          ? 'ફોનનો વોલ્યુમ $pct% પર સેટ કર્યો છે.'
          : lang == 'hi'
              ? 'फोन का वॉल्यूम $pct% पर सेट किया गया है।'
              : 'Volume set to $pct%.';
    }

    // 5. Brightness control
    if (lower.contains('brightness') || lower.contains('બ્રાઇટનેસ') || lower.contains('ब्राइटनेस')) {
      double val = 0.5;
      if (lower.contains('full') || lower.contains('high') || lower.contains('વધાર') || lower.contains('ફુલ') || lower.contains('तेज')) {
        val = 1.0;
      } else if (lower.contains('low') || lower.contains('dim') || lower.contains('ઓછી') || lower.contains('कम')) {
        val = 0.12;
      }
      await setBrightness(val);
      return lang == 'gu'
          ? 'સ્ક્રીન બ્રાઇટનેસ એડજસ્ટ કરી દીધી છે.'
          : lang == 'hi'
              ? 'स्क्रीन की ब्राइटनेस एडजस्ट कर दी गई है।'
              : 'Screen brightness adjusted.';
    }

    // 6. Wi-Fi / Bluetooth panels
    if (lower.contains('wifi') || lower.contains('wi-fi') || lower.contains('વાઇફાઇ') || lower.contains('वाईफाई')) {
      await openSystemPanel('wifi');
      return lang == 'gu' ? 'Wi-Fi પેનલ ખોલી છે.' : 'Opened Wi-Fi settings panel.';
    }
    if (lower.contains('bluetooth') || lower.contains('બ્લૂટૂથ') || lower.contains('ब्लूटूथ')) {
      await openSystemPanel('bluetooth');
      return lang == 'gu' ? 'બ્લૂટૂથ સેટિંગ્સ ખોલ્યા છે.' : 'Opened Bluetooth settings.';
    }

    // 7. Timer & Reminder
    if (lower.contains('timer') || lower.contains('ટાઇમર') || lower.contains('टाइमर')) {
      final minMatch = RegExp(r'(\d+)\s*(min|minute|મિનિટ|मिनट)').firstMatch(lower);
      final secMatch = RegExp(r'(\d+)\s*(sec|second|સેકન્ડ|सेकंड)').firstMatch(lower);
      int secs = 60;
      if (minMatch != null) {
        secs = int.parse(minMatch.group(1)!) * 60;
      } else if (secMatch != null) {
        secs = int.parse(secMatch.group(1)!);
      } else if (lower.contains('અડધો કલાક') || lower.contains('half hour')) {
        secs = 1800;
      }
      await setTimer(secs, label: 'PENTHER Timer');
      return lang == 'gu'
          ? '${(secs / 60).ceil()} મિનિટનો ટાઇમર સેટ કર્યો છે.'
          : 'Timer set for ${(secs / 60).ceil()} minutes.';
    }

    if (lower.contains('remind') || lower.contains('યાદ કરાવ') || lower.contains('રિમાઇન્ડ') || lower.contains('याद दिला')) {
      int mins = 10;
      final minMatch = RegExp(r'(\d+)\s*(min|minute|મિનિટ|मिनट)').firstMatch(lower);
      if (minMatch != null) {
        mins = int.parse(minMatch.group(1)!);
      } else if (lower.contains('અડધો કલાક') || lower.contains('half hour')) {
        mins = 30;
      }
      final scheduled = await scheduleReminder(delay: Duration(minutes: mins), message: rawInput);
      if (!scheduled) {
        return lang == 'gu'
            ? 'રિમાઇન્ડર સેટ કરવા માટે Notification પરમિશન આપો.'
            : 'Please grant Notification permission to set reminders.';
      }
      return lang == 'gu'
          ? 'બરાબર પાર્થ! $mins મિનિટ પછી (ફોન બંધ/રીસ્ટાર્ટ થાય તો પણ) હું તમને નોટિફિકેશનથી યાદ કરાવી દઈશ.'
          : lang == 'hi'
              ? 'ठीक है पार्थ! $mins मिनट बाद मैं आपको नोटिफिकेशन से याद दिला दूंगा।'
              : 'Got it Parth! I will remind you in $mins minutes.';
    }

    // 8. Alarm
    if (lower.contains('alarm') || lower.contains('એલાર્મ') || lower.contains('अलार्म')) {
      final timeMatch = RegExp(r'(\d{1,2})(?::(\d{2}))?').firstMatch(lower);
      int hour = timeMatch != null ? int.parse(timeMatch.group(1)!) : 7;
      final minute = (timeMatch != null && timeMatch.group(2) != null) ? int.parse(timeMatch.group(2)!) : 0;
      if ((lower.contains('pm') || lower.contains('સાંજ') || lower.contains('રાત')) && hour < 12) {
        hour += 12;
      }
      await setAlarm(hour, minute);
      return lang == 'gu'
          ? '$hour:${minute.toString().padLeft(2, '0')} નું એલાર્મ સેટ કરવા માટે ઘડિયાળ ખોલી છે.'
          : 'Opening alarm setup for $hour:${minute.toString().padLeft(2, '0')}.';
    }

    // 9. Call (resolves contact first, then asks confirmation before placing call)
    if (lower == 'call' ||
        lower.startsWith('call ') ||
        lower.contains(' call ') ||
        lower.contains('કોલ') ||
        lower.contains('ફોન લગાવ') ||
        lower.contains('ફોન કર') ||
        lower.contains('कॉल')) {
      var cleaned = rawInput
          .replaceAll(RegExp(r'\b(call|to|please|kar|karo|lagav|laga)\b', caseSensitive: false), '')
          .replaceAll(RegExp(r'(કોલ લગાવો|કોલ લગાવ|ફોન લગાવો|ફોન લગાવ|ફોન કર|કોલ કર|કરો|લગાવ|ને|कॉल करो|को)'), '')
          .replaceAll(RegExp(r'\s+'), ' ')
          .trim();
      if ((cleaned.toLowerCase() == 'ene' || cleaned == 'એને' || cleaned.toLowerCase() == 'him' || cleaned.toLowerCase() == 'her') &&
          _lastContactName != null) {
        cleaned = _lastContactName!;
      }
      if (cleaned.isEmpty) {
        return lang == 'gu' ? 'કોને કોલ કરવો છે તે નામ અથવા નંબર કહો.' : 'Please say the contact name or number to call.';
      }
      final resolved = await resolveContact(cleaned);
      if (resolved['found'] != true) {
        final reason = resolved['reason'];
        if (reason == 'permission_denied') {
          return lang == 'gu'
              ? 'કોન્ટેક્ટ શોધવા માટે Contacts પરમિશન જરૂરી છે.'
              : 'Contacts permission is required to look up contacts.';
        }
        return lang == 'gu'
            ? '"$cleaned" નામનો કોઈ કોન્ટેક્ટ મળ્યો નથી. કૃપા કરીને સાચું નામ અથવા નંબર લખો.'
            : lang == 'hi'
                ? '"$cleaned" नाम का कोई कॉन्टैक्ट नहीं मिला।'
                : 'No contact found matching "$cleaned". Please check the name or number.';
      }

      final displayTarget = (resolved['contactName'] as String?)?.trim() ?? cleaned;
      final phone = (resolved['phone'] as String?)?.trim() ?? '';
      _lastContactName = displayTarget;

      _pendingConfirmationAction = () async {
        final res = await makeCall(phone.isNotEmpty ? phone : displayTarget);
        if (res['called'] == true) {
          return lang == 'gu'
              ? '$displayTarget ને કોલ લગાવી રહ્યો છું.'
              : lang == 'hi'
                  ? '$displayTarget को कॉल लगा रहा हूँ।'
                  : 'Calling $displayTarget.';
        }
        return lang == 'gu' ? 'કોલ લગાવવામાં નિષ્ફળતા આવી.' : 'Could not place the call.';
      };

      return lang == 'gu'
          ? 'શું હું $displayTarget ($phone) ને કોલ લગાવું? કન્ફર્મ કરવા "હા" અથવા "ના" કહો.'
          : 'Call $displayTarget ($phone)? Say "Yes" to confirm or "No" to cancel.';
    }

    // 10. Read WhatsApp / Notifications + optionally open WhatsApp
    final mentionsWhatsApp = lower.contains('whatsapp') || lower.contains('વોટ્સએપ') || lower.contains('व्हाट्सएप');
    final asksToOpen = lower.contains('open') ||
        lower.contains('khol') ||
        lower.contains('ખોલ') ||
        lower.contains('ઓપન') ||
        lower.contains('खोल');
    final wantsMessageSend = lower.contains('send') ||
        lower.contains('mokal') ||
        lower.contains('mokalvo') ||
        lower.contains('msg') ||
        lower.contains('mes ') ||
        lower.contains('મેસ ') ||
        lower.contains('મોકલ') ||
        lower.contains('भेजो') ||
        lower.contains('message kar') ||
        lower.contains('message kara') ||
        lower.contains('મેસેજ કર') ||
        (mentionsWhatsApp && (lower.contains(' kar') || lower.contains(' karo') || lower.contains(' કર')));

    final asksToReadMsg = !wantsMessageSend &&
        (lower.contains('read') ||
            lower.contains('vanch') ||
            lower.contains('vancho') ||
            lower.contains('aavyo') ||
            lower.contains('aavel') ||
            lower.contains('kono') ||
            lower.contains('kayo') ||
            lower.contains('notification') ||
            lower.contains('નોટિફિકેશન') ||
            lower.contains('શું આવ્યો') ||
            lower.contains('કોનો') ||
            lower.contains('કયો') ||
            lower.contains('વાંચ') ||
            lower.contains('જણાવો') ||
            lower.contains('पढ़ो') ||
            lower.contains('आया'));

    if (asksToReadMsg && (mentionsWhatsApp || lower.contains('notification') || lower.contains('નોટિફિકેશન'))) {
      if (mentionsWhatsApp && asksToOpen) {
        await openApp('whatsapp');
      }
      return buildNotificationSummary(
        appFilter: mentionsWhatsApp ? 'whatsapp' : null,
        lang: lang,
      );
    }

    // 10B. Send latest screenshot to WhatsApp contact
    final mentionsScreenshot = lower.contains('screenshot') ||
        lower.contains('scrinshort') ||
        lower.contains('સ્ક્રીનશોટ') ||
        lower.contains('स्क्रीनशॉट');
    if (mentionsScreenshot && (mentionsWhatsApp || lower.contains('send') || lower.contains('મોકલ') || lower.contains('ભેજ'))) {
      final target = rawInput
          .replaceAll(
            RegExp(
              r'\b(atyare|je|screenshot|scrinshort|padyo|e|whatsapp|whtsapp|ma|save|karyo|che|ene|send|kar|karo|aa|vyakti|ne|pachi|to|number|lava)\b',
              caseSensitive: false,
            ),
            ' ',
          )
          .replaceAll(
            RegExp(r'(અત્યારે|જે|સ્ક્રીનશોટ|પાડ્યો|એ|વોટ્સએપ|માં|સેવ|કર્યો|છે|એને|મોકલ|મોકલો|આ|વ્યક્તિ|ને)'),
            ' ',
          )
          .replaceAll(RegExp(r'\s+'), ' ')
          .trim();
      final res = await sendLatestScreenshotWhatsApp(target);
      if (res['sent'] == true) {
        final name = (res['contactName'] as String?)?.trim();
        final label = (name != null && name.isNotEmpty) ? name : 'WhatsApp';
        return lang == 'gu'
            ? 'તાજેતરનો સ્ક્રીનશોટ $label ને મોકલવા WhatsApp ખોલ્યું છે.'
            : 'Opening WhatsApp to send the latest screenshot to $label.';
      }
      return lang == 'gu'
          ? 'ફોનમાં તાજેતરનો સ્ક્રીનશોટ મળ્યો નથી અથવા પરમિશન બાકી છે.'
          : 'Could not find a recent screenshot or permission was denied.';
    }

    // 11. WhatsApp specific person chat or message (supports compound & multi-turn)
    if ((mentionsWhatsApp &&
            (wantsMessageSend ||
                lower.contains('chat') ||
                lower.contains('ચેટ') ||
                lower.contains('search') ||
                lower.contains('ni ') ||
                lower.contains('nu ') ||
                lower.contains('na ') ||
                lower.contains('no ') ||
                lower.contains('ne ') ||
                lower.contains('ની ') ||
                lower.contains('નું ') ||
                lower.contains('નો ') ||
                lower.contains('ને '))) ||
        (!mentionsWhatsApp &&
            (lower.contains('message mokal') ||
                lower.contains('મેસેજ મોકલ') ||
                lower.contains('send a message') ||
                lower.contains('send message')))) {
      String msg = '';
      String targetRaw = rawInput;

      // Preserve original language for message body after connectors like "ke ", "saying ", "that ", quotes, or "<msg> karne message"
      final quoteMatch = RegExp(r'''['"]([^'"]+)['"]''').firstMatch(rawInput);
      final connectorMatch = RegExp(
        r'\b(?:ke|ki|saying|that)\s+(.+)$|(?:કે)\s+(.+)$',
        caseSensitive: false,
      ).firstMatch(rawInput);
      final preMsgMatch = RegExp(
        r'\b(?:whatsapp|whtsapp|મા|માં|mein|me|ma|par)\s+(.+?)\s+(?:karne|karine|kahi ne|કરીને)\s+(?:message|msg|mes|મેસેજ)\b',
        caseSensitive: false,
      ).firstMatch(rawInput);

      if (quoteMatch != null) {
        msg = quoteMatch.group(1)!.trim();
        targetRaw = rawInput.replaceFirst(quoteMatch.group(0)!, ' ');
      } else if (connectorMatch != null) {
        msg = (connectorMatch.group(1) ?? connectorMatch.group(2) ?? '').trim();
        targetRaw = rawInput.substring(0, connectorMatch.start);
      } else if (preMsgMatch != null) {
        msg = preMsgMatch.group(1)!.trim();
        targetRaw = rawInput.substring(0, preMsgMatch.start);
      }

      var target = targetRaw
          .toLowerCase()
          .replaceAll(
            RegExp(
              r'\b(open|my|whatsapp|ane|and|chat|khol|kholo|send|a|message|msg|mes|to|for|search|ma|mein|me|ni|nu|no|na|ne|vala|wala|on|in|par|kar|karo|karaa|karne|karine|che|chhe|mokal|mokalvo|please)\b',
              caseSensitive: false,
            ),
            ' ',
          )
          .replaceAll(
            RegExp(
              r'(મારું|મારા|મારે|વોટ્સએપ|અને|માં|પર|ની|નું|નો|ના|ને|વાળા|વાળી|ચેટ|ખોલો|ખોલ|મેસેજ|મેસ|મોકલો|મોકલવો|મોકલ|કર|કરો|કરીને|છે|लगाओ|खोलो|खोल|व्हाट्सएप|में|की|का|चैट|भेजो|संदेश)',
            ),
            ' ',
          )
          .replaceAll(RegExp(r'\s+'), ' ')
          .trim();

      if ((target == 'ene' || target == 'aane' || target == 'એને' || target == 'આને' || target == 'him' || target == 'her') && _lastContactName != null) {
        target = _lastContactName!;
      }

      if (target.isEmpty) {
        await openApp('whatsapp');
        return lang == 'gu' ? 'WhatsApp ખોલ્યું છે.' : 'Opened WhatsApp.';
      }

      // Disambiguate if multiple contacts match
      var matches = await findContacts(target);
      if (matches.isEmpty && RegExp(r'(ni|ne|nu|no)$').hasMatch(target) && target.length > 4) {
        final stripped = target.replaceFirst(RegExp(r'(ni|ne|nu|no)$'), '').trim();
        if (stripped.isNotEmpty) {
          matches = await findContacts(stripped);
        }
      }
      if (matches.length > 1) {
        _pendingContactChoices = matches;
        _pendingChoiceMessage = msg;
        final listStr = matches
            .asMap()
            .entries
            .map((e) => '${e.key + 1}. ${e.value['name']}')
            .join('\n');
        return lang == 'gu'
            ? '"$target" નામના એકથી વધુ કોન્ટેક્ટ મળ્યા છે:\n$listStr\nકોને મેસેજ મોકલવો છે? (નંબર કે નામ કહો)'
            : 'Multiple contacts matched "$target":\n$listStr\nWhich one? (Reply with number or name)';
      }

      if (matches.length == 1) {
        final name = matches.first['name'] ?? target;
        final phone = matches.first['phone'] ?? name;
        if (wantsMessageSend) {
          return await _prepareWhatsAppSend(name, phone, msg, lang);
        }
        final res = await openWhatsApp(phone, msg);
        if (res['installed'] == false) {
          return lang == 'gu'
              ? 'આ ફોનમાં WhatsApp ઇન્સ્ટોલ નથી.'
              : 'WhatsApp is not installed on this device.';
        }
        _lastContactName = name;
        return lang == 'gu' ? 'WhatsApp માં $name ની ચેટ ખોલી છે.' : 'Opened WhatsApp chat with $name.';
      }

      // Fallback single-contact check (or permission denied / not found)
      final resolved = await resolveContact(target);
      if (resolved['found'] == true) {
        final name = (resolved['contactName'] as String?) ?? target;
        final phone = (resolved['phone'] as String?) ?? name;
        if (wantsMessageSend) {
          return await _prepareWhatsAppSend(name, phone, msg, lang);
        }
        final res = await openWhatsApp(phone, msg);
        if (res['installed'] == false) {
          return lang == 'gu'
              ? 'આ ફોનમાં WhatsApp ઇન્સ્ટોલ નથી.'
              : 'WhatsApp is not installed on this device.';
        }
        _lastContactName = name;
        return lang == 'gu' ? 'WhatsApp માં $name ની ચેટ ખોલી છે.' : 'Opened WhatsApp chat with $name.';
      }

      if (resolved['reason'] == 'permission_denied') {
        return lang == 'gu'
            ? 'કોન્ટેક્ટ શોધવા માટે Contacts પરમિશન આપો.'
            : 'Please grant Contacts permission to find contacts.';
      }
      return lang == 'gu'
          ? 'માફ કરજો, "$target" નામનો કોઈ કોન્ટેક્ટ મળ્યો નથી.'
          : lang == 'hi'
              ? 'माफ़ कीजिए, "$target" नाम का कोई कॉन्टैक्ट नहीं मिला।'
              : 'Sorry, I could not find a contact named "$target".';
    }

    // 12. PC + Phone Combo Command
    if (lower.contains('on pc') ||
        lower.contains('on laptop') ||
        lower.contains('pc ma ') ||
        lower.contains('laptop ma ') ||
        lower.contains('લેપટોપમાં') ||
        lower.contains('પીસીમાં') ||
        lower.contains('लेपटॉप में')) {
      final appQuery = rawInput
          .replaceAll(RegExp(r'\b(open|launch|on|in|my|pc|laptop|ma|khol|kholo)\b', caseSensitive: false), ' ')
          .replaceAll(RegExp(r'(મારા|લેપટોપમાં|પીસીમાં|લેપટોપ|પીસી|માં|ખોલો|ખોલ|लैपटॉप में|खोलो)'), ' ')
          .replaceAll(RegExp(r'\s+'), ' ')
          .trim();
      final status = PcConnectionService().status;
      if (status == DesktopConnectionStatus.authenticated || status == DesktopConnectionStatus.connected) {
        await PcConnectionService().openDesktopApp(appQuery);
        return lang == 'gu'
            ? 'PC પર "$appQuery" ખોલવાનો કમાન્ડ મોકલી દીધો છે.'
            : 'Sent command to open "$appQuery" on PC.';
      }
      return lang == 'gu'
          ? 'તમારું PC હાલ કનેક્ટેડ (Online) નથી. કૃપા કરીને PC Sync માં જઈને Connect કરો.'
          : 'Your PC is currently offline. Please connect in PC Sync first.';
    }

    // 13. YouTube Song / Video Search & Direct Play
    final mentionsYouTube = lower.contains('youtube') || lower.contains('યુટ્યુબ') || lower.contains('यूट्यूब');
    final asksPlay = lower.contains('play') ||
        lower.contains('song') ||
        lower.contains('video') ||
        lower.contains('vagad') ||
        lower.contains('vagar') ||
        lower.contains('chala') ||
        lower.contains('chalav') ||
        lower.contains('music') ||
        lower.contains('git') ||
        lower.contains('geet') ||
        lower.contains('movie') ||
        lower.contains('muvi') ||
        lower.contains('search') ||
        lower.contains('વગાડ') ||
        lower.contains('ગીત') ||
        lower.contains('વિડિયો') ||
        lower.contains('બતાવ') ||
        lower.contains('चलाओ') ||
        lower.contains('बजाओ') ||
        lower.contains('गाना');
    if (mentionsYouTube && asksPlay) {
      final query = rawInput
          .replaceAll(
            RegExp(
              r'\b(open|khol|kholi|kholo|ne|ane|play|on|in|ma|par|youtube|song|video|vagad|vagar|chala|chalav|git|geet|aa|nu|no|1|please)\b',
              caseSensitive: false,
            ),
            ' ',
          )
          .replaceAll(
            RegExp(
              r'(યુટ્યુબ|ખોલો|ખોલ|ખોલી|ને|માં|પર|ગીત|વિડિયો|વગાડો|વગાડ|ચલાવો|ચલાવ|બતાવ|આ|यूट्यूब|में|पर|गाना|बजाओ|चलाओ)',
            ),
            ' ',
          )
          .replaceAll(RegExp(r'\s+'), ' ')
          .trim();
      if (query.isNotEmpty) {
        await playYouTube(query);
        return lang == 'gu'
            ? 'YouTube માં "$query" સીધું વગાડી રહ્યો છું.'
            : lang == 'hi'
                ? 'YouTube पर "$query" चला रहा हूँ।'
                : 'Playing "$query" on YouTube.';
      }
    }

    // 14. Google Maps Navigation (Gujarati, Romanized Gujarati, Hindi, English)
    if (lower.contains('navigate') ||
        lower.contains('route') ||
        lower.contains('maps') ||
        lower.contains('rasto') ||
        lower.contains('રસ્તો બતાવ') ||
        lower.contains('રસ્તો') ||
        lower.contains('જવાનું છે') ||
        lower.contains('मेप') ||
        lower.contains('रास्ता बताओ')) {
      final dest = rawInput
          .replaceAll(
            RegExp(r'\b(navigate|to|route|google|maps|in|on|show|me|directions|mane|no|na|nu|rasto|batav|bata|batavo)\b', caseSensitive: false),
            ' ',
          )
          .replaceAll(RegExp(r'(મને|નો|ના|નું|રસ્તો બતાવો|રસ્તો બતાવ|રસ્તો|જવાનું છે|ગૂગલ મેપ્સ|માં|રાસ્તા બતાઓ|रास्ता बताओ)'), ' ')
          .replaceAll(RegExp(r'\s+'), ' ')
          .trim();
      if (dest.isNotEmpty) {
        await navigateMaps(dest);
        return lang == 'gu'
            ? 'Google Maps માં $dest નો રસ્તો ચાલુ કર્યો છે.'
            : lang == 'hi'
                ? 'Google Maps में $dest का रास्ता शुरू कर दिया है।'
                : 'Starting navigation to $dest in Google Maps.';
      }
    }

    // 15. Intelligent Web / Information Search & Distance Queries
    final isDistanceQuery = lower.contains('kilometer') ||
        lower.contains('distance') ||
        lower.contains('અંતર') ||
        lower.contains('કિલોમીટર') ||
        lower.contains('ketla dur');
    if (isDistanceQuery) {
      final place = rawInput
          .toLowerCase()
          .replaceAll(
            RegExp(
              r'\b(maru|mara|gam|village|atyar|na|current|location|thi|from|to|ketla|how|many|far|kilomitar|kilometar|kilometer|km|distance|dur|che|chhe|is)\b',
              caseSensitive: false,
            ),
            ' ',
          )
          .replaceAll(RegExp(r'(મારું|ગામ|મારા|અત્યારના|લોકેશન|થી|કેટલા|કિલોમીટર|દૂર|છે)'), ' ')
          .replaceAll(RegExp(r'\s+'), ' ')
          .trim();
      if (place.isNotEmpty) {
        final loc = await getCurrentLocation();
        final origin = (loc['address'] as String?)?.trim();
        final formattedQuery = (origin != null && origin.isNotEmpty)
            ? 'distance from $origin to $place'
            : 'distance to $place';
        await googleSearch(formattedQuery);
        return lang == 'gu'
            ? 'ફોર્મેટ કરેલ પ્રશ્ન: "$formattedQuery"\nGoogle પર અંતર શોધી રહ્યો છું.'
            : 'Formatted query: "$formattedQuery"\nSearching distance on Google.';
      }
    }

    if (lower.contains('google') ||
        lower.startsWith('search ') ||
        lower.startsWith('find ') ||
        lower.contains('શોધ') ||
        lower.contains('સર્ચ') ||
        lower.contains('માહિતી') ||
        lower.contains('સમાચાર') ||
        lower.contains('खोजो')) {
      final q = rawInput
          .replaceAll(RegExp(r'\b(search|find|google|for|on|in|ma|par|kar|karo|sodh|shodh|please)\b', caseSensitive: false), ' ')
          .replaceAll(RegExp(r'(ગૂગલ|પર|માં|વિશે|માહિતી|શોધી આપ|શોધી આપો|શોધો|શોધ|સર્ચ કરો|સર્ચ|गूगल|खोजो)'), ' ')
          .replaceAll(RegExp(r'\s+'), ' ')
          .trim();
      if (q.isNotEmpty) {
        return await _performSmartSearch(formatNaturalQuery(q), lang);
      }
    }

    // 16. Media Playback Controls (Play / Pause / Next / Previous)
    if (lower.contains('play song') || lower.contains('resume music') || lower.contains('ગીત ચલાવ') || lower.contains('गाना चलाओ')) {
      await mediaControl('play');
      return lang == 'gu' ? 'સંગીત ચાલુ કર્યું છે.' : 'Playing music.';
    }
    if (lower.contains('next song') || lower.contains('ગીત બદલ') || lower.contains('આગળનું ગીત') || lower.contains('अगला गाना')) {
      await mediaControl('next');
      return lang == 'gu' ? 'આગળનું ગીત વગાડ્યું છે.' : 'Skipped to next track.';
    }
    if (lower.contains('previous song') || lower.contains('પાછળનું ગીત') || lower.contains('જૂનું ગીત')) {
      await mediaControl('previous');
      return lang == 'gu' ? 'પાછળનું ગીત વગાડ્યું છે.' : 'Playing previous track.';
    }
    if (lower.contains('pause music') || lower.contains('ગીત રોક') || lower.contains('ગીત બંધ') || lower.contains('गाना रोको')) {
      await mediaControl('pause');
      return lang == 'gu' ? 'સંગીત રોકી દીધું છે.' : 'Music paused.';
    }

    // 17. Selfie / Front Camera / Gallery
    final wantsFrontSelfie = lower.contains('selfie') || lower.contains('selfi') || lower.contains('સેલ્ફી');
    if (wantsFrontSelfie ||
        lower.contains('take photo') ||
        lower.contains('camero khol') ||
        lower.contains('ફોટો પાડ') ||
        lower.contains('કેમેરો ખોલ') ||
        lower.contains('फोटो खींचो')) {
      await openCameraApp(front: wantsFrontSelfie);
      return lang == 'gu'
          ? (wantsFrontSelfie ? 'સેલ્ફી કેમેરો ખોલ્યો છે.' : 'ફોટો પાડવા માટે કેમેરો ખોલ્યો છે.')
          : 'Opening camera.';
    }

    if (lower.contains('gallery') || lower.contains('ગેલેરી')) {
      await openGallery();
      return lang == 'gu' ? 'ફોનની ગેલેરી ખોલી છે.' : 'Opened Gallery.';
    }

    // 17B. Expense / Bill Note & Total Calculator
    final isExpenseOrMath = lower.contains('હિસાબ') ||
        lower.contains('ટોટલ') ||
        lower.contains('કુલ') ||
        lower.contains('ખર્ચ') ||
        lower.contains('નોટ') ||
        lower.contains('બિલ') ||
        lower.contains('hisab') ||
        lower.contains('total') ||
        lower.contains('expense') ||
        lower.contains('bill') ||
        lower.contains('calculate') ||
        lower.contains('+') ||
        lower.contains('हिसाब') ||
        lower.contains('टोटल') ||
        lower.contains('खर्च');

    if (isExpenseOrMath) {
      final matches = RegExp(r'\d+(?:\.\d+)?').allMatches(rawInput).toList();
      if (matches.isNotEmpty) {
        double total = 0;
        final parts = <String>[];
        for (final m in matches) {
          final val = double.tryParse(m.group(0)!) ?? 0;
          total += val;
          parts.add(val == val.roundToDouble() ? val.toInt().toString() : val.toStringAsFixed(2));
        }
        final totalStr = total == total.roundToDouble() ? total.toInt().toString() : total.toStringAsFixed(2);
        await NotesService().addNote(
          NoteItem(
            title: 'ખર્ચ હિસાબ: ₹$totalStr',
            content: '$rawInput\n\nગણતરી: ${parts.join(' + ')} = ₹$totalStr',
            summary: 'Total ₹$totalStr (${parts.join(' + ')})',
            category: 'Expense',
            tags: const ['expense', 'hisab', 'penther'],
            isVoiceNote: true,
          ),
        );
        return lang == 'gu'
            ? 'તમારો હિસાબ Smart Notes માં સેવ કરી દીધો છે (${parts.join(' + ')}). ટોટલ હિસાબ: ₹$totalStr થયો છે.'
            : lang == 'hi'
                ? 'आपका हिसाब Smart Notes में सेव कर दिया गया है (${parts.join(' + ')}). कुल टोटल: ₹$totalStr हुआ है।'
                : 'Saved to Smart Notes (${parts.join(' + ')}). Total: ₹$totalStr.';
      } else {
        final notes = await NotesService().getAllNotes();
        final expNotes = notes.where((n) => n.category == 'Expense').toList();
        if (expNotes.isNotEmpty) {
          return lang == 'gu'
              ? 'તમારા Smart Notes માં કુલ ${expNotes.length} ખર્ચની નોટ સેવ છે. છેલ્લી નોટ: ${expNotes.first.title}'
              : 'You have ${expNotes.length} saved expense notes. Latest: ${expNotes.first.title}';
        }
      }
    }

    // 18. Open App
    if (lower.startsWith('open ') ||
        lower.startsWith('launch ') ||
        lower.contains('ખોલ') ||
        lower.contains('ઓપન') ||
        lower.contains('ચલાવ') ||
        lower.contains('खोलो') ||
        lower.contains('चलाओ')) {
      final appQuery = rawInput
          .replaceAll(RegExp(r'(open|launch|please|ખોલો|ખોલ|ઓપન|ચલાવો|ચલાવ|खोलो|चलाओ|એપ|ऐप)', caseSensitive: false), '')
          .trim();
      if (appQuery.isNotEmpty) {
        final launchedName = await openApp(appQuery);
        if (launchedName != null) {
          return lang == 'gu'
              ? '$launchedName ખોલી દીધું છે.'
              : lang == 'hi'
                  ? '$launchedName खोल दिया गया है।'
                  : 'Opened $launchedName.';
        }
      }
    }

    return null;
  }

  void dispose() {
    _shakeSub?.cancel();
    _shakeStreamController.close();
    _modeStreamController.close();
  }
}

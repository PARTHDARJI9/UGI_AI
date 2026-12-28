import 'package:flutter/services.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:ugi_mobile/core/constants/ugi_constants.dart';
import 'package:ugi_mobile/services/device_control_service.dart';
import 'package:ugi_mobile/services/voice_service.dart';

void main() {
  TestWidgetsFlutterBinding.ensureInitialized();

  const deviceChannel = MethodChannel('com.ugi.ai.ugi_mobile/device_control');
  const islandChannel = MethodChannel('com.ugi.ai.ugi_mobile/dynamic_island');
  const permChannel = MethodChannel('flutter.baseflow.com/permissions/methods');

  final List<MethodCall> recordedCalls = [];

  setUp(() {
    recordedCalls.clear();

    TestDefaultBinaryMessengerBinding.instance.defaultBinaryMessenger
        .setMockMethodCallHandler(deviceChannel, (MethodCall call) async {
      recordedCalls.add(call);
      switch (call.method) {
        case 'resolveContact':
          return {'found': true, 'contactName': call.arguments['target'], 'phone': '9876543210'};
        case 'findContacts':
          final q = (call.arguments['target'] as String? ?? '').trim();
          return [
            {'name': q, 'phone': '9876543210'},
          ];
        case 'makeCall':
          return {'called': true, 'contactName': call.arguments['target'], 'phone': '9876543210'};
        case 'scheduleReminder':
          return true;
        case 'openWhatsApp':
          return {'opened': true, 'installed': true, 'contactName': call.arguments['target'], 'hasContact': true};
        case 'sendLatestScreenshotWhatsApp':
          return {'sent': true, 'contactName': call.arguments['target'], 'hasContact': true};
        case 'openApp':
          return call.arguments['query'];
        case 'getCurrentLocation':
          return {'ok': true, 'lat': 23.0225, 'lon': 72.5714, 'address': 'Navrangpura, Ahmedabad, Gujarat'};
        default:
          return true;
      }
    });

    TestDefaultBinaryMessengerBinding.instance.defaultBinaryMessenger
        .setMockMethodCallHandler(islandChannel, (MethodCall call) async => true);

    TestDefaultBinaryMessengerBinding.instance.defaultBinaryMessenger
        .setMockMethodCallHandler(permChannel, (MethodCall call) async {
      if (call.method == 'requestPermissions') {
        final list = (call.arguments as List?) ?? [];
        return {for (final p in list) p: 1}; // PermissionStatus.granted = 1
      }
      return 1;
    });
  });

  test('1. Google Search in Gujarati script', () async {
    final res = await DeviceControlService().tryExecuteDeviceCommand('Google પર આજનું હવામાન શોધ', 'gu');
    expect(res, isNotNull);
    expect(res, contains('આજનું હવામાન'));
    expect(recordedCalls.any((c) => c.method == 'googleSearch'), isTrue);
  });

  test('2. Google Maps Navigation in Romanized Gujarati', () async {
    final res = await DeviceControlService().tryExecuteDeviceCommand('mane ahemdavad no rasto batav', 'gu');
    expect(res, isNotNull);
    expect(res, contains('Google Maps'));
    expect(recordedCalls.any((c) => c.method == 'navigateMaps' && c.arguments['destination'] == 'ahemdavad'), isTrue);
  });

  test('3. Google Maps Navigation in Gujarati script', () async {
    final res = await DeviceControlService().tryExecuteDeviceCommand('મને સુરત નો રસ્તો બતાવ', 'gu');
    expect(res, isNotNull);
    expect(recordedCalls.any((c) => c.method == 'navigateMaps'), isTrue);
  });

  test('4. Send latest screenshot to WhatsApp contact', () async {
    final res = await DeviceControlService().tryExecuteDeviceCommand(
      'atyare je scrinshort padyo e whtsapp ma world and heart ne send kar',
      'gu',
    );
    expect(res, isNotNull);
    expect(res, contains('world and heart'));
    expect(
      recordedCalls.any((c) => c.method == 'sendLatestScreenshotWhatsApp' && c.arguments['target'] == 'world and heart'),
      isTrue,
    );
  });

  test('5. Front selfie camera command', () async {
    final res = await DeviceControlService().tryExecuteDeviceCommand('selfi camero khol', 'gu');
    expect(res, isNotNull);
    expect(recordedCalls.any((c) => c.method == 'openCameraApp' && c.arguments['front'] == true), isTrue);
  });

  test('6. Gallery open command', () async {
    final res = await DeviceControlService().tryExecuteDeviceCommand('gallery ma chasma valo photo kadh', 'gu');
    expect(res, isNotNull);
    expect(recordedCalls.any((c) => c.method == 'openGallery'), isTrue);
  });

  test('7. YouTube song playback in Gujarati', () async {
    final res = await DeviceControlService().tryExecuteDeviceCommand('YouTube માં કેસરિયા ગીત વગાડ', 'gu');
    expect(res, isNotNull);
    expect(recordedCalls.any((c) => c.method == 'playYouTube'), isTrue);
  });

  test('8. Direct phone call asks confirmation then places call', () async {
    final promptRes = await DeviceControlService().tryExecuteDeviceCommand('Call to Niket Darji', 'en');
    expect(promptRes, contains('Niket Darji'));
    expect(DeviceControlService().hasPendingConfirmation, isTrue);
    expect(recordedCalls.any((c) => c.method == 'makeCall'), isFalse);

    final confirmRes = await DeviceControlService().tryExecuteDeviceCommand('yes', 'en');
    expect(confirmRes, contains('Calling'));
    expect(recordedCalls.any((c) => c.method == 'makeCall'), isTrue);
  });

  test('9. WhatsApp specific contact chat', () async {
    final res = await DeviceControlService().tryExecuteDeviceCommand('WhatsApp માં Niket ની ચેટ ખોલ', 'gu');
    expect(res, isNotNull);
    expect(recordedCalls.any((c) => c.method == 'openWhatsApp'), isTrue);
  });

  test('10. Flashlight, Media Next, Timer, Smart Mode', () async {
    final r1 = await DeviceControlService().tryExecuteDeviceCommand('ટોર્ચ ચાલુ કર', 'gu');
    final r2 = await DeviceControlService().tryExecuteDeviceCommand('ગીત બદલ', 'gu');
    final r3 = await DeviceControlService().tryExecuteDeviceCommand('5 મિનિટનો ટાઇમર લગાવ', 'gu');
    final r4 = await DeviceControlService().tryExecuteDeviceCommand('ડ્રાઇવિંગ મોડ ચાલુ કર', 'gu');

    expect(r1, isNotNull);
    expect(r2, isNotNull);
    expect(r3, isNotNull);
    expect(r4, isNotNull);
    expect(recordedCalls.any((c) => c.method == 'toggleFlashlight'), isTrue);
    expect(recordedCalls.any((c) => c.method == 'mediaControl'), isTrue);
    expect(recordedCalls.any((c) => c.method == 'setTimer'), isTrue);
  });

  test('11. Typo-tolerant WhatsApp chat ("whstapp ma you vala nu chat khol")', () async {
    final res = await DeviceControlService().tryExecuteDeviceCommand('whstapp ma you vala nu chat khol', 'gu');
    expect(res, isNotNull);
    expect(res, contains('you'));
    expect(recordedCalls.any((c) => c.method == 'openWhatsApp' && c.arguments['target'] == 'you'), isTrue);
  });

  test('12. Quick Jarvis queries (time, date, battery)', () async {
    final rTime = await DeviceControlService().tryExecuteDeviceCommand('સમય શું થયો?', 'gu');
    final rDate = await DeviceControlService().tryExecuteDeviceCommand('તારીખ શું છે?', 'gu');
    final rBat = await DeviceControlService().tryExecuteDeviceCommand('બેટરી કેટલી છે?', 'gu');

    expect(rTime, contains('થયા છે'));
    expect(rDate, contains('તારીખ છે'));
    expect(rBat, contains('%'));
  });

  test('13. Math & Percentage solver in Gujarati', () async {
    final r1 = await DeviceControlService().tryExecuteDeviceCommand('100 ગુણ્યા 18', 'gu');
    final r2 = await DeviceControlService().tryExecuteDeviceCommand('1000 ના 18 ટકા', 'gu');

    expect(r1, contains('1800'));
    expect(r2, contains('180'));
  });

  test('14. Jarvis follow-up pronoun context ("ene" remembers last contact + confirmation)', () async {
    await DeviceControlService().tryExecuteDeviceCommand('Call to Niket Darji', 'gu');
    await DeviceControlService().tryExecuteDeviceCommand('ના', 'gu'); // Cancel call, contact still remembered
    final rConfirm = await DeviceControlService().tryExecuteDeviceCommand(
      "ene whatsapp ma 'હું આવું છું' મોકલ",
      'gu',
    );
    expect(rConfirm, contains('Niket Darji'));
    expect(rConfirm, contains('confirm'));
    final rSent = await DeviceControlService().tryExecuteDeviceCommand('હા', 'gu');
    expect(rSent, contains('Niket Darji'));
    expect(
      recordedCalls.any((c) => c.method == 'openWhatsApp' && c.arguments['message'] == 'હું આવું છું'),
      isTrue,
    );
  });

  test('15. Friendly "Parth" greeting on hey/hi', () async {
    final r1 = await DeviceControlService().tryExecuteDeviceCommand('hey', 'en');
    final r2 = await DeviceControlService().tryExecuteDeviceCommand('હેલો', 'gu');
    expect(r1, contains('Parth'));
    expect(r2, contains('પાર્થ'));
  });

  test('16. Real location command ("hu kya chu" / "where am i")', () async {
    final r1 = await DeviceControlService().tryExecuteDeviceCommand('hu kya chu', 'gu');
    final r2 = await DeviceControlService().tryExecuteDeviceCommand('whare i am', 'en');
    expect(r1, contains('Ahmedabad'));
    expect(r1, contains('પાર્થ'));
    expect(r2, contains('Parth'));
    expect(recordedCalls.any((c) => c.method == 'getCurrentLocation'), isTrue);
  });

  test('17. Web search without "google" + Play song', () async {
    final rSearch = await DeviceControlService().tryExecuteDeviceCommand('Search aaj na samachar', 'en');
    final rPlay = await DeviceControlService().tryExecuteDeviceCommand('play song', 'en');
    expect(rSearch, contains('aaj na samachar'));
    expect(rPlay, contains('Playing music'));
    expect(recordedCalls.any((c) => c.method == 'googleSearch'), isTrue);
    expect(recordedCalls.any((c) => c.method == 'mediaControl' && c.arguments['action'] == 'play'), isTrue);
  });

  test('18. Compound Roman Gujarati WhatsApp command + confirmation', () async {
    final rAsk = await DeviceControlService().tryExecuteDeviceCommand(
      'WhatsApp kholo ane Rahul ne message mokal ke hu thodi vaar ma avu chu',
      'gu',
    );
    expect(rAsk, contains('rahul'));
    expect(rAsk, contains('hu thodi vaar ma avu chu'));
    expect(rAsk, contains('confirm'));

    final rDone = await DeviceControlService().tryExecuteDeviceCommand('હા', 'gu');
    expect(rDone, contains('WhatsApp'));
    expect(
      recordedCalls.any((c) => c.method == 'openWhatsApp' && c.arguments['message'] == 'hu thodi vaar ma avu chu'),
      isTrue,
    );
  });

  test('19. Multi-turn Siri-like WhatsApp message flow', () async {
    final r1 = await DeviceControlService().tryExecuteDeviceCommand('Rahul ne message mokal', 'gu');
    expect(r1, contains('શું મેસેજ મોકલવો છે'));

    final r2 = await DeviceControlService().tryExecuteDeviceCommand('Hu 10 minute ma avu chu', 'gu');
    expect(r2, contains('confirm'));
    expect(r2, contains('Hu 10 minute ma avu chu'));

    final r3 = await DeviceControlService().tryExecuteDeviceCommand('yes', 'gu');
    expect(r3, contains('WhatsApp'));
  });

  test('20. Multilingual VoiceService normalization & Roman Gujarati detection', () {
    final vs = VoiceService();
    expect(vs.normalizeTranscript('watsapp kholo ane utube par song vagad'), 'WhatsApp kholo ane YouTube par song vagad');
    expect(vs.detectLanguage('WhatsApp kholo ane Rahul ne message mokal'), AssistantLanguage.gujarati);
    expect(vs.detectLanguage('Open YouTube and search Flutter'), AssistantLanguage.english);
  });
}

import 'dart:async';
import 'package:flutter_tts/flutter_tts.dart';
import 'package:speech_to_text/speech_to_text.dart' as stt;
import '../core/constants/ugi_constants.dart';

class VoiceService {
  static final VoiceService _instance = VoiceService._internal();
  factory VoiceService() => _instance;
  VoiceService._internal();

  final stt.SpeechToText _speech = stt.SpeechToText();
  final FlutterTts _tts = FlutterTts();

  VoiceState _state = VoiceState.idle;
  VoiceState get state => _state;

  AssistantLanguage _currentLanguage = AssistantLanguage.gujarati;
  AssistantLanguage get currentLanguage => _currentLanguage;

  double _soundLevel = 0.0;
  double get soundLevel => _soundLevel;

  final _stateStreamController = StreamController<VoiceState>.broadcast();
  Stream<VoiceState> get stateStream => _stateStreamController.stream;

  final _soundLevelStreamController = StreamController<double>.broadcast();
  Stream<double> get soundLevelStream => _soundLevelStreamController.stream;

  final _transcriptStreamController = StreamController<String>.broadcast();
  Stream<String> get transcriptStream => _transcriptStreamController.stream;

  bool _isSpeechInitialized = false;

  Future<void> initialize() async {
    try {
      _isSpeechInitialized = await _speech.initialize(
        onError: (val) {
          _updateState(VoiceState.idle);
        },
        onStatus: (status) {
          if (status == 'done' || status == 'notListening') {
            if (_state == VoiceState.listening) {
              _updateState(VoiceState.idle);
            }
          }
        },
      );

      await _tts.setPitch(1.0);
      await _tts.setSpeechRate(0.5);
      await _tts.setVolume(1.0);
      await _applyTtsLanguage(_currentLanguage);

      _tts.setStartHandler(() {
        _updateState(VoiceState.speaking);
      });

      _tts.setCompletionHandler(() {
        _updateState(VoiceState.idle);
      });

      _tts.setErrorHandler((msg) {
        _updateState(VoiceState.idle);
      });
    } catch (_) {}
  }

  void setLanguage(AssistantLanguage lang) {
    _currentLanguage = lang;
    _applyTtsLanguage(lang);
  }

  Future<void> _applyTtsLanguage(AssistantLanguage lang) async {
    try {
      await _tts.setLanguage(lang.code);
    } catch (_) {}
  }

  void _updateState(VoiceState newState) {
    _state = newState;
    _stateStreamController.add(newState);
  }

  Future<void> startListening({
    required Function(String text, bool isFinal) onResult,
  }) async {
    if (!_isSpeechInitialized) {
      await initialize();
    }

    _updateState(VoiceState.listening);

    try {
      await _speech.listen(
        localeId: _currentLanguage.code,
        onResult: (result) {
          _soundLevel = (_speech.lastSoundLevel * 2).clamp(0.0, 1.0);
          _soundLevelStreamController.add(_soundLevel);
          _transcriptStreamController.add(result.recognizedWords);

          onResult(result.recognizedWords, result.finalResult);
        },
        listenOptions: stt.SpeechListenOptions(
          listenMode: stt.ListenMode.confirmation,
        ),
        onSoundLevelChange: (level) {
          _soundLevel = (level / 10).clamp(0.0, 1.0);
          _soundLevelStreamController.add(_soundLevel);
        },
      );
    } catch (_) {
      _updateState(VoiceState.idle);
    }
  }

  Future<void> stopListening() async {
    try {
      await _speech.stop();
    } catch (_) {}
    _updateState(VoiceState.idle);
  }

  Future<void> speak(String text, {AssistantLanguage? lang}) async {
    if (text.trim().isEmpty) return;

    final targetLang = lang ?? detectLanguage(text);
    _applyTtsLanguage(targetLang);

    _updateState(VoiceState.speaking);
    try {
      await _tts.speak(text);
    } catch (_) {
      _updateState(VoiceState.idle);
    }
  }

  Future<void> stopSpeaking() async {
    try {
      await _tts.stop();
    } catch (_) {}
    _updateState(VoiceState.idle);
  }

  void setThinking() {
    _updateState(VoiceState.thinking);
  }

  void setIdle() {
    _updateState(VoiceState.idle);
  }

  bool _startupGreeted = false;

  Future<void> speakStartupGreeting() async {
    if (_startupGreeted) return;
    _startupGreeted = true;
    final hour = DateTime.now().hour;
    final String greeting;
    if (hour >= 5 && hour < 12) {
      greeting = 'શુભ સવાર! હું પેન્થર છું. બોલો બોસ, આજે શું મદદ કરું?';
    } else if (hour >= 12 && hour < 17) {
      greeting = 'શુભ બપોર! હું પેન્થર છું. બોલો બોસ, શું કામ છે?';
    } else if (hour >= 17 && hour < 21) {
      greeting = 'શુભ સાંજ! હું પેન્થર છું. બોલો બોસ, આજે શું કરવું છે?';
    } else {
      greeting = 'શુભ રાત્રિ! હું પેન્થર છું. બોલો બોસ, શું મદદ કરું?';
    }
    setLanguage(AssistantLanguage.gujarati);
    await speak(greeting, lang: AssistantLanguage.gujarati);
  }

  AssistantLanguage detectLanguage(String text) {
    final gujaratiRegex = RegExp(r'[\u0A80-\u0AFF]');
    final hindiRegex = RegExp(r'[\u0900-\u097F]');

    if (gujaratiRegex.hasMatch(text)) {
      return AssistantLanguage.gujarati;
    }
    if (hindiRegex.hasMatch(text)) {
      return AssistantLanguage.hindi;
    }

    final lower = ' ${text.toLowerCase()} ';
    const romanGujarati = [
      ' kem ', ' cho ', ' chho ', ' su ', ' shu ', ' ketla ', ' vagya ',
      ' kholo ', ' bandh ', ' maru ', ' tamaro ', ' aapo ', ' karo ',
      ' samjavo ', ' gujarati ', ' tame ', ' hu ', ' nathi ', ' che ',
    ];
    for (final w in romanGujarati) {
      if (lower.contains(w)) return AssistantLanguage.gujarati;
    }

    const romanHindi = [
      ' kya ', ' kaise ', ' hai ', ' batao ', ' mera ', ' tumhara ',
      ' hindi ', ' kitne ', ' baje ', ' theek ', ' achha ', ' kardo ',
    ];
    for (final w in romanHindi) {
      if (lower.contains(w)) return AssistantLanguage.hindi;
    }

    if (RegExp(r'[a-zA-Z]').hasMatch(text)) {
      return AssistantLanguage.english;
    }
    return _currentLanguage;
  }

  void dispose() {
    _stateStreamController.close();
    _soundLevelStreamController.close();
    _transcriptStreamController.close();
  }
}

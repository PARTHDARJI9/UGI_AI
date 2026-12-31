import 'dart:async';
import 'package:flutter/services.dart';
import 'package:flutter_secure_storage/flutter_secure_storage.dart';
import 'package:flutter_tts/flutter_tts.dart';
import 'package:permission_handler/permission_handler.dart';
import 'package:speech_to_text/speech_to_text.dart' as stt;
import '../core/constants/ugi_constants.dart';
import 'dynamic_island_service.dart';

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

  double _speechRate = 0.48;
  double get speechRate => _speechRate;
  double _pitch = 1.02;
  double get pitch => _pitch;

  double _lastConfidence = 1.0;
  double get lastConfidence => _lastConfidence;

  bool get isSpeechAvailable => _isSpeechInitialized;

  final _stateStreamController = StreamController<VoiceState>.broadcast();
  Stream<VoiceState> get stateStream => _stateStreamController.stream;

  final _soundLevelStreamController = StreamController<double>.broadcast();
  Stream<double> get soundLevelStream => _soundLevelStreamController.stream;

  final _transcriptStreamController = StreamController<String>.broadcast();
  Stream<String> get transcriptStream => _transcriptStreamController.stream;

  bool _isSpeechInitialized = false;
  List<stt.LocaleName> _availableLocales = [];

  final _storage = const FlutterSecureStorage();
  bool _wakeWordEnabled = false;
  bool get wakeWordEnabled => _wakeWordEnabled;
  bool _isWakeListening = false;
  VoidCallback? onWakeWordDetected;

  Future<void> initialize() async {
    try {
      final savedWake = await _storage.read(key: 'penther_wake_word');
      _wakeWordEnabled = savedWake == 'true';
    } catch (_) {}
    try {
      _isSpeechInitialized = await _speech.initialize(
        onError: (val) {
          _isWakeListening = false;
          _updateState(VoiceState.idle);
          if (_wakeWordEnabled && !_manualListeningActive) {
            Future.delayed(const Duration(milliseconds: 300), () {
              if (_wakeWordEnabled && !_manualListeningActive && _state == VoiceState.idle) {
                _startWakeCycle();
              }
            });
          }
        },
        onStatus: (status) {
          if (status == 'done' || status == 'notListening') {
            _isWakeListening = false;
            if (_state == VoiceState.listening) {
              _updateState(VoiceState.idle);
            }
            if (_wakeWordEnabled && !_manualListeningActive && _state == VoiceState.idle) {
              Future.delayed(const Duration(milliseconds: 150), () {
                if (_wakeWordEnabled && !_manualListeningActive && _state == VoiceState.idle) {
                  _startWakeCycle();
                }
              });
            }
          }
        },
      );
      if (_isSpeechInitialized) {
        _availableLocales = await _speech.locales();
      }

      await _tts.setPitch(1.02);
      await _tts.setSpeechRate(0.48);
      await _tts.setVolume(1.0);
      await _tts.awaitSpeakCompletion(true);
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

      if (_wakeWordEnabled) {
        Future.delayed(const Duration(seconds: 2), () {
          if (_wakeWordEnabled && _state == VoiceState.idle) {
            DynamicIslandBridge().prepareBackgroundWake();
            _startWakeCycle();
          }
        });
      }
    } catch (_) {}
  }

  Future<void> setVoiceTuning({double? rate, double? pitch}) async {
    if (rate != null) {
      _speechRate = rate.clamp(0.25, 0.9);
      await _tts.setSpeechRate(_speechRate);
    }
    if (pitch != null) {
      _pitch = pitch.clamp(0.6, 1.5);
      await _tts.setPitch(_pitch);
    }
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

  bool _manualListeningActive = false;

  bool isWakeWord(String text) {
    final lower = text.toLowerCase().trim();
    return lower.contains('hey penther') ||
        lower.contains('hey panther') ||
        lower.contains('hey panthar') ||
        lower.contains('hey panter') ||
        lower.contains('hey pentar') ||
        lower.contains('hey penter') ||
        lower.contains('hey pentha') ||
        lower.contains('hey painter') ||
        lower.contains('hey banther') ||
        lower.contains('hey panda') ||
        lower.contains('he panther') ||
        lower.contains('he penther') ||
        lower.contains('a panther') ||
        lower.contains('ok penther') ||
        lower.contains('ok panther') ||
        lower == 'penther' ||
        lower == 'panther' ||
        lower == 'panthar' ||
        lower.contains('હે પેન્થર') ||
        lower.contains('હેય પેન્થર') ||
        lower.contains('હે પેંથર') ||
        lower.contains('પેન્થર') ||
        lower.contains('પેંથર');
  }

  Future<void> setWakeWordEnabled(bool enabled) async {
    if (enabled) {
      final micStatus = await Permission.microphone.request();
      if (!micStatus.isGranted) {
        _wakeWordEnabled = false;
        return;
      }
      _isSpeechInitialized = false; // Re-init speech after mic permission
    }
    _wakeWordEnabled = enabled;
    try {
      await _storage.write(key: 'penther_wake_word', value: enabled.toString());
    } catch (_) {}
    if (enabled) {
      await DynamicIslandBridge().prepareBackgroundWake();
      await _startWakeCycle();
    } else {
      await stopWakeWordListening();
    }
  }

  Future<void> stopWakeWordListening() async {
    _isWakeListening = false;
    try {
      if (_speech.isListening) await _speech.stop();
    } catch (_) {}
    _updateState(VoiceState.idle);
  }

  Future<void> _startWakeCycle() async {
    if (!_wakeWordEnabled || _isWakeListening || _state == VoiceState.speaking) return;
    if (!_isSpeechInitialized) {
      await initialize();
    }
    if (!_isSpeechInitialized || !_wakeWordEnabled) return;

    _isWakeListening = true;
    try {
      if (_speech.isListening) await _speech.stop();
      await _speech.listen(
        onResult: (result) async {
          if (!_wakeWordEnabled || !_isWakeListening) return;
          if (isWakeWord(result.recognizedWords)) {
            _isWakeListening = false;
            try {
              await _speech.stop();
            } catch (_) {}
            HapticFeedback.heavyImpact();
            onWakeWordDetected?.call();
          } else if (result.finalResult && _wakeWordEnabled) {
            _isWakeListening = false;
            Future.delayed(const Duration(milliseconds: 500), () {
              if (_wakeWordEnabled && _state == VoiceState.idle) {
                _startWakeCycle();
              }
            });
          }
        },
        listenOptions: stt.SpeechListenOptions(
          localeId: 'en_IN',
          listenFor: const Duration(seconds: 60),
          pauseFor: const Duration(seconds: 5),
          listenMode: stt.ListenMode.confirmation,
          partialResults: true,
          cancelOnError: false,
        ),
      );
    } catch (_) {
      _isWakeListening = false;
      if (_wakeWordEnabled) {
        Future.delayed(const Duration(seconds: 2), () {
          if (_wakeWordEnabled && _state == VoiceState.idle) {
            DynamicIslandBridge().prepareBackgroundWake();
            _startWakeCycle();
          }
        });
      }
    }
  }

  Future<void> startListening({
    required Function(String text, bool isFinal) onResult,
    Function(String errorMessage)? onError,
  }) async {
    _isWakeListening = false;
    _manualListeningActive = true;
    await stopSpeaking();

    if (!_isSpeechInitialized) {
      await initialize();
    }

    if (!_isSpeechInitialized) {
      _updateState(VoiceState.idle);
      onError?.call(
        _currentLanguage == AssistantLanguage.gujarati
            ? 'માઇક્રોફોન અથવા સ્પીચ રેકગ્નિશન ઉપલબ્ધ નથી. કૃપા કરીને Mic પરમિશન આપો.'
            : 'Microphone or speech recognition is unavailable. Please grant Mic permission.',
      );
      return;
    }

    if (_speech.isListening) {
      await _speech.stop();
    }

    _updateState(VoiceState.listening);

    // Pick best supported locale so STT never fails silently on unsupported locale
    String chosenLocale = _currentLanguage.code;
    if (_availableLocales.isNotEmpty) {
      final hasExact = _availableLocales.any(
        (l) => l.localeId.toLowerCase() == chosenLocale.toLowerCase(),
      );
      if (!hasExact) {
        final langPrefix = chosenLocale.split(RegExp(r'[-_]')).first.toLowerCase();
        final prefixMatch = _availableLocales.where(
          (l) => l.localeId.toLowerCase().startsWith(langPrefix),
        );
        if (prefixMatch.isNotEmpty) {
          chosenLocale = prefixMatch.first.localeId;
        } else {
          final enIn = _availableLocales.where(
            (l) => l.localeId.toLowerCase().startsWith('en'),
          );
          if (enIn.isNotEmpty) {
            chosenLocale = enIn.first.localeId;
          }
        }
      }
    }

    try {
      await _speech.listen(
        onResult: (result) {
          _soundLevel = (_speech.lastSoundLevel * 2).clamp(0.0, 1.0);
          _soundLevelStreamController.add(_soundLevel);
          if (result.hasConfidenceRating && result.confidence > 0) {
            _lastConfidence = result.confidence;
          }
          final normalized = normalizeTranscript(result.recognizedWords);
          _transcriptStreamController.add(normalized);

          onResult(normalized, result.finalResult);
        },
        listenOptions: stt.SpeechListenOptions(
          localeId: chosenLocale,
          listenFor: const Duration(seconds: 30),
          pauseFor: const Duration(seconds: 4),
          listenMode: stt.ListenMode.dictation,
          partialResults: true,
          cancelOnError: false,
        ),
        onSoundLevelChange: (level) {
          _soundLevel = (level / 10).clamp(0.0, 1.0);
          _soundLevelStreamController.add(_soundLevel);
        },
      );
    } catch (_) {
      // Fallback to en_IN if device does not support selected locale
      try {
        await _speech.listen(
          listenOptions: stt.SpeechListenOptions(
            localeId: 'en_IN',
            listenFor: const Duration(seconds: 30),
            pauseFor: const Duration(seconds: 4),
          ),
          onResult: (result) {
            final normalized = normalizeTranscript(result.recognizedWords);
            _transcriptStreamController.add(normalized);
            onResult(normalized, result.finalResult);
          },
        );
      } catch (e) {
        _updateState(VoiceState.idle);
        onError?.call('Voice recognition error: $e');
      }
    }
  }

  Future<void> stopListening() async {
    _manualListeningActive = false;
    try {
      await _speech.stop();
    } catch (_) {}
    _updateState(VoiceState.idle);
  }

  void resumeWakeWordIfEnabled() {
    _manualListeningActive = false;
    if (_wakeWordEnabled && _state == VoiceState.idle) {
      Future.delayed(const Duration(milliseconds: 700), () {
        if (_wakeWordEnabled && !_manualListeningActive && _state == VoiceState.idle) {
          _startWakeCycle();
        }
      });
    }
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
      greeting = 'શુભ સવાર!';
    } else if (hour >= 12 && hour < 17) {
      greeting = 'શુભ બપોર!';
    } else if (hour >= 17 && hour < 21) {
      greeting = 'શુભ સાંજ!';
    } else {
      greeting = 'શુભ રાત્રિ!';
    }
    setLanguage(AssistantLanguage.gujarati);
    await speak(greeting, lang: AssistantLanguage.gujarati);
  }

  /// Fixes common speech-to-text misrecognitions across Gujarati, Hindi, and English.
  String normalizeTranscript(String raw) {
    var out = raw.trim();
    if (out.isEmpty) return out;
    const fixes = {
      'watsapp': 'WhatsApp',
      'whatapp': 'WhatsApp',
      'votsapp': 'WhatsApp',
      'whats up': 'WhatsApp',
      "what's app": 'WhatsApp',
      'youtub': 'YouTube',
      'utube': 'YouTube',
      'gogle': 'Google',
      'crome': 'Chrome',
      'instgram': 'Instagram',
      'blutooth': 'Bluetooth',
      'blututh': 'Bluetooth',
      'flaslight': 'flashlight',
    };
    fixes.forEach((wrong, right) {
      out = out.replaceAll(RegExp('\\b$wrong\\b', caseSensitive: false), right);
    });
    return out;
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
      ' kem ', ' cho ', ' chho ', ' su ', ' shu ', ' ketla ', ' vagya ', ' vagye ',
      ' kholo ', ' khol ', ' bandh ', ' maru ', ' mara ', ' mari ', ' tamaro ',
      ' aapo ', ' karo ', ' kar ', ' samjavo ', ' gujarati ', ' tame ', ' hu ',
      ' nathi ', ' che ', ' chhe ', ' ane ', ' mokal ', ' mokalvo ', ' vaar ',
      ' thodi ', ' avu ', ' mane ', ' rasto ', ' batav ', ' sodh ', ' shodh ',
      ' kale ', ' aaje ', ' savare ', ' vagar ', ' vagad ', ' hisab ',
    ];
    for (final w in romanGujarati) {
      if (lower.contains(w)) return AssistantLanguage.gujarati;
    }

    const romanHindi = [
      ' kya ', ' kaise ', ' hai ', ' batao ', ' mera ', ' tumhara ',
      ' hindi ', ' kitne ', ' baje ', ' theek ', ' achha ', ' kardo ',
      ' bhejo ', ' kholo ', ' chalao ', ' bajao ', ' khojo ', ' mujhe ',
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

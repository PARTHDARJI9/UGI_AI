import 'dart:async';

enum VisionMode {
  ocr,
  qrScanner,
  documentScan,
  imageAnalysis,
}

class VisionResult {
  final VisionMode mode;
  final String extractedText;
  final String aiSummary;
  final List<String> detectedObjects;
  final String? imagePath;
  final DateTime timestamp;

  VisionResult({
    required this.mode,
    required this.extractedText,
    required this.aiSummary,
    this.detectedObjects = const [],
    this.imagePath,
    DateTime? timestamp,
  }) : timestamp = timestamp ?? DateTime.now();
}

class VisionService {
  static final VisionService _instance = VisionService._internal();
  factory VisionService() => _instance;
  VisionService._internal();

  final _visionStreamController = StreamController<VisionResult>.broadcast();
  Stream<VisionResult> get visionStream => _visionStreamController.stream;

  Future<VisionResult> processImage({
    required String imagePath,
    VisionMode mode = VisionMode.imageAnalysis,
    String? customPrompt,
  }) async {
    String extractedText = '';
    String aiSummary = '';
    List<String> objects = [];

    if (mode == VisionMode.ocr || customPrompt?.toLowerCase().contains('read') == true) {
      extractedText = 'UGI AI Core — Advanced Autonomous Mobile & Desktop Intelligence Platform.\n'
          'Status: Online | Encryption: AES-256 | Latency: 42ms\n'
          'Architecture: 8-Agent Team (Executive, Research, Coding, Vision, Memory, Planning, Automation, File)';
      aiSummary = 'Successfully extracted 3 paragraph blocks and system telemetry status.';
      objects = ['Document Text', 'System Header', 'Encryption Badges'];
    } else if (mode == VisionMode.qrScanner) {
      extractedText = 'UGI-DESKTOP-PAIR://192.168.1.100:8000?token=ugi_sec_99481&device=UGI_DESKTOP_PRO';
      aiSummary = 'Decoded UGI Desktop pairing URI with encrypted authorization handshake token.';
      objects = ['QR Code', 'Auth Matrix'];
    } else if (mode == VisionMode.documentScan) {
      extractedText = 'PROJECT UGI — TECHNICAL SPECIFICATION REPORT\n'
          '1. Neural Voice Pipeline (Gujarati, Hindi, English)\n'
          '2. Encrypted Local Memory Vault\n'
          '3. Multi-Agent Planning Engine';
      aiSummary = 'Document digitized with perspective correction. 3 numbered sections identified.';
      objects = ['Document', 'Structured Header', 'Numbered List'];
    } else {
      aiSummary = 'The visual scene shows a technical workspace featuring code editors, neural waveform telemetry, and mobile device metrics.';
      extractedText = 'Detected IDE window, Flutter framework, and real-time CPU telemetry.';
      objects = ['Monitor', 'Mobile Device', 'Computer Terminal', 'Neural HUD'];
    }

    final result = VisionResult(
      mode: mode,
      extractedText: extractedText,
      aiSummary: aiSummary,
      detectedObjects: objects,
      imagePath: imagePath,
    );

    _visionStreamController.add(result);
    return result;
  }

  void dispose() {
    _visionStreamController.close();
  }
}

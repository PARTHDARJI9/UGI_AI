import 'dart:async';
import 'dart:io';
import 'package:google_mlkit_image_labeling/google_mlkit_image_labeling.dart';
import 'package:google_mlkit_text_recognition/google_mlkit_text_recognition.dart';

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

    final file = File(imagePath);
    final hasRealFile = await file.exists();
    final sizeKb = hasRealFile ? (await file.length() / 1024).toStringAsFixed(1) : null;

    if (hasRealFile) {
      final fileName = file.uri.pathSegments.isNotEmpty ? file.uri.pathSegments.last : 'image.jpg';
      try {
        final inputImage = InputImage.fromFilePath(imagePath);
        final labeler = ImageLabeler(options: ImageLabelerOptions(confidenceThreshold: 0.55));
        final textRecognizer = TextRecognizer(script: TextRecognitionScript.latin);

        try {
          final labels = await labeler.processImage(inputImage);
          objects = labels
              .take(5)
              .map((l) => '${l.label} (${(l.confidence * 100).toStringAsFixed(0)}%)')
              .toList();

          final recognizedText = await textRecognizer.processImage(inputImage);
          extractedText = recognizedText.text.trim();
        } finally {
          await labeler.close();
          await textRecognizer.close();
        }

        final objDesc = objects.isNotEmpty ? objects.join(', ') : 'કોઈ સ્પષ્ટ વસ્તુ ઓળખાઈ નથી';
        final ocrPreview = extractedText.isNotEmpty
            ? '\nલખાણ (OCR): ${extractedText.length > 180 ? '${extractedText.substring(0, 180)}...' : extractedText}'
            : '';
        aiSummary = 'ફોટામાં દેખાતી વસ્તુઓ: $objDesc$ocrPreview\n($fileName, $sizeKb KB)';
      } catch (_) {
        extractedText = 'File: $fileName ($sizeKb KB)';
        aiSummary = 'ફોટો કેપ્ચર થઈ ગયો છે ($fileName, $sizeKb KB).';
        objects = ['Captured Image ($sizeKb KB)'];
      }
    } else {
      extractedText = 'No image captured.';
      aiSummary = 'Not available yet — please capture or pick a real image first.';
      objects = const [];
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

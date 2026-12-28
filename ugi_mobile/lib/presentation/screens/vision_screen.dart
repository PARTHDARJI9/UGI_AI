import 'dart:io';
import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:google_fonts/google_fonts.dart';
import '../../core/theme/ugi_theme.dart';
import '../../services/device_control_service.dart';
import '../../services/vision_service.dart';
import '../../services/voice_service.dart';
import '../widgets/glass_card.dart';
import '../widgets/hud_widgets.dart';

class VisionScreen extends StatefulWidget {
  const VisionScreen({super.key});

  @override
  State<VisionScreen> createState() => _VisionScreenState();
}

class _VisionScreenState extends State<VisionScreen> {
  VisionMode _selectedMode = VisionMode.imageAnalysis;
  VisionResult? _lastResult;
  bool _isProcessing = false;
  String? _capturedImagePath;

  Future<void> _captureAndAnalyze({required bool fromCamera}) async {
    final path = await DeviceControlService().captureOrPickImage(fromCamera: fromCamera);
    if (!mounted || path == null) return;
    setState(() {
      _capturedImagePath = path;
    });
    _runVisionAnalysis(imagePathOverride: path);
  }

  void _runVisionAnalysis({String? customCommand, String? imagePathOverride}) async {
    setState(() {
      _isProcessing = true;
    });

    final res = await VisionService().processImage(
      imagePath: imagePathOverride ?? _capturedImagePath ?? 'camera_frame.jpg',
      mode: _selectedMode,
      customPrompt: customCommand,
    );

    if (!mounted) return;
    setState(() {
      _lastResult = res;
      _isProcessing = false;
    });

    if (res.aiSummary.isNotEmpty) {
      VoiceService().speak(res.aiSummary);
    }
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      backgroundColor: UgiTheme.background,
      appBar: AppBar(
        title: Text('VISION CENTER', style: GoogleFonts.orbitron(fontSize: 16, fontWeight: FontWeight.bold)),
      ),
      body: HudBackground(
        child: SingleChildScrollView(
        padding: const EdgeInsets.all(16),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            // 1. Camera AI Viewfinder Container
            GlassCard(
              padding: EdgeInsets.zero,
              borderColor: UgiTheme.cyan.withValues(alpha: 0.4),
              hasGlow: true,
              child: Container(
                height: 220,
                width: double.infinity,
                decoration: BoxDecoration(
                  borderRadius: BorderRadius.circular(16),
                  gradient: const LinearGradient(
                    colors: [Color(0xFF0F172A), Color(0xFF04060C)],
                    begin: Alignment.topCenter,
                    end: Alignment.bottomCenter,
                  ),
                ),
                child: Stack(
                  alignment: Alignment.center,
                  children: [
                    if (_capturedImagePath != null && File(_capturedImagePath!).existsSync())
                      Positioned.fill(
                        child: ClipRRect(
                          borderRadius: BorderRadius.circular(16),
                          child: Image.file(
                            File(_capturedImagePath!),
                            fit: BoxFit.cover,
                          ),
                        ),
                      ),
                    // Grid targeting HUD
                    Positioned.fill(
                      child: CustomPaint(
                        painter: _ViewfinderGridPainter(),
                      ),
                    ),

                    // Central Target Box
                    Container(
                      width: 140,
                      height: 140,
                      decoration: BoxDecoration(
                        border: Border.all(color: UgiTheme.cyan.withValues(alpha: 0.6), width: 1.5),
                        borderRadius: BorderRadius.circular(12),
                      ),
                      child: Center(
                        child: Icon(
                          _selectedMode == VisionMode.qrScanner
                              ? Icons.qr_code_scanner
                              : _selectedMode == VisionMode.ocr
                                  ? Icons.document_scanner
                                  : Icons.center_focus_strong,
                          size: 40,
                          color: UgiTheme.cyan.withValues(alpha: 0.7),
                        ),
                      ),
                    ),

                    if (_isProcessing)
                      Container(
                        color: Colors.black54,
                        child: const Center(
                          child: CircularProgressIndicator(color: UgiTheme.cyan),
                        ),
                      ),

                    // Viewfinder Mode Badge
                    Positioned(
                      top: 12,
                      left: 12,
                      child: Container(
                        padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 4),
                        decoration: BoxDecoration(
                          color: Colors.black.withValues(alpha: 0.6),
                          borderRadius: BorderRadius.circular(6),
                          border: Border.all(color: UgiTheme.cyan, width: 0.8),
                        ),
                        child: Text(
                          'LIVE OPTICAL SENSOR // ${_selectedMode.name.toUpperCase()}',
                          style: GoogleFonts.orbitron(fontSize: 9, fontWeight: FontWeight.bold, color: UgiTheme.cyan),
                        ),
                      ),
                    ),
                  ],
                ),
              ),
            ),

            const SizedBox(height: 12),

            Row(
              children: [
                Expanded(
                  child: ElevatedButton.icon(
                    icon: const Icon(Icons.camera_alt_rounded, size: 18),
                    label: const Text('Capture Camera'),
                    onPressed: () => _captureAndAnalyze(fromCamera: true),
                  ),
                ),
                const SizedBox(width: 10),
                Expanded(
                  child: OutlinedButton.icon(
                    icon: const Icon(Icons.photo_library_rounded, size: 18),
                    label: const Text('Pick Image'),
                    onPressed: () => _captureAndAnalyze(fromCamera: false),
                  ),
                ),
              ],
            ),

            const SizedBox(height: 16),

            // 2. Mode Selector Tabs
            Row(
              children: [
                _buildModeButton('Image AI', VisionMode.imageAnalysis, Icons.image_search),
                const SizedBox(width: 8),
                _buildModeButton('OCR Text', VisionMode.ocr, Icons.text_snippet),
                const SizedBox(width: 8),
                _buildModeButton('QR Scan', VisionMode.qrScanner, Icons.qr_code),
                const SizedBox(width: 8),
                _buildModeButton('Doc Scan', VisionMode.documentScan, Icons.document_scanner),
              ],
            ),

            const SizedBox(height: 16),

            // 3. Quick Natural Voice Command Buttons
            Text(
              'QUICK VISION COMMANDS',
              style: GoogleFonts.orbitron(fontSize: 11, fontWeight: FontWeight.bold, color: UgiTheme.textSecondary),
            ),
            const SizedBox(height: 8),
            Wrap(
              spacing: 8,
              runSpacing: 8,
              children: [
                ActionChip(
                  avatar: const Icon(Icons.record_voice_over, size: 14, color: UgiTheme.cyan),
                  label: const Text('"UGI, read this"'),
                  backgroundColor: UgiTheme.surfaceLight,
                  onPressed: () {
                    setState(() => _selectedMode = VisionMode.ocr);
                    _runVisionAnalysis(customCommand: 'read this');
                  },
                ),
                ActionChip(
                  avatar: const Icon(Icons.psychology, size: 14, color: UgiTheme.amber),
                  label: const Text('"UGI, explain image"'),
                  backgroundColor: UgiTheme.surfaceLight,
                  onPressed: () {
                    setState(() => _selectedMode = VisionMode.imageAnalysis);
                    _runVisionAnalysis(customCommand: 'explain this image');
                  },
                ),
                ActionChip(
                  avatar: const Icon(Icons.document_scanner, size: 14, color: UgiTheme.emerald),
                  label: const Text('"UGI, scan document"'),
                  backgroundColor: UgiTheme.surfaceLight,
                  onPressed: () {
                    setState(() => _selectedMode = VisionMode.documentScan);
                    _runVisionAnalysis(customCommand: 'scan this document');
                  },
                ),
              ],
            ),

            const SizedBox(height: 16),

            // 4. Capture / Analyze Trigger Button
            SizedBox(
              width: double.infinity,
              child: ElevatedButton.icon(
                icon: const Icon(Icons.camera),
                label: Text('ANALYZE OPTICAL FRAME', style: GoogleFonts.orbitron(fontSize: 13, fontWeight: FontWeight.bold)),
                onPressed: () => _runVisionAnalysis(),
              ),
            ),

            const SizedBox(height: 16),

            // 5. Vision Output Card
            if (_lastResult != null) ...[
              Text(
                'VISION INTELLIGENCE REPORT',
                style: GoogleFonts.orbitron(fontSize: 11, fontWeight: FontWeight.bold, color: UgiTheme.textSecondary),
              ),
              const SizedBox(height: 8),
              GlassCard(
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Row(
                      mainAxisAlignment: MainAxisAlignment.spaceBetween,
                      children: [
                        Text('AI Summary', style: GoogleFonts.orbitron(fontSize: 12, fontWeight: FontWeight.bold, color: UgiTheme.cyan)),
                        IconButton(
                          icon: const Icon(Icons.volume_up, size: 18, color: UgiTheme.cyan),
                          onPressed: () => VoiceService().speak(_lastResult!.aiSummary),
                        ),
                      ],
                    ),
                    Text(_lastResult!.aiSummary, style: const TextStyle(fontSize: 12, height: 1.4)),
                    const Divider(color: UgiTheme.surfaceBorder, height: 20),
                    Row(
                      mainAxisAlignment: MainAxisAlignment.spaceBetween,
                      children: [
                        Text('Extracted Content / OCR', style: GoogleFonts.orbitron(fontSize: 12, fontWeight: FontWeight.bold, color: UgiTheme.amber)),
                        IconButton(
                          icon: const Icon(Icons.copy, size: 18, color: UgiTheme.amber),
                          onPressed: () {
                            Clipboard.setData(ClipboardData(text: _lastResult!.extractedText));
                            ScaffoldMessenger.of(context).showSnackBar(const SnackBar(content: Text('Copied text to clipboard!')));
                          },
                        ),
                      ],
                    ),
                    Text(_lastResult!.extractedText, style: const TextStyle(fontSize: 11, fontFamily: 'monospace', color: UgiTheme.textSecondary)),
                  ],
                ),
              ),
            ],
          ],
        ),
      ),
    ),
    );
  }

  Widget _buildModeButton(String label, VisionMode mode, IconData icon) {
    final isSelected = _selectedMode == mode;
    return Expanded(
      child: InkWell(
        onTap: () => setState(() => _selectedMode = mode),
        borderRadius: BorderRadius.circular(10),
        child: Container(
          padding: const EdgeInsets.symmetric(vertical: 8),
          decoration: BoxDecoration(
            color: isSelected ? UgiTheme.cyan.withValues(alpha: 0.15) : UgiTheme.surfaceLight,
            borderRadius: BorderRadius.circular(10),
            border: Border.all(color: isSelected ? UgiTheme.cyan : UgiTheme.surfaceBorder),
          ),
          child: Column(
            children: [
              Icon(icon, size: 18, color: isSelected ? UgiTheme.cyan : UgiTheme.textMuted),
              const SizedBox(height: 4),
              Text(
                label,
                style: TextStyle(
                  fontSize: 10,
                  fontWeight: FontWeight.bold,
                  color: isSelected ? UgiTheme.cyan : UgiTheme.textMuted,
                ),
              ),
            ],
          ),
        ),
      ),
    );
  }
}

class _ViewfinderGridPainter extends CustomPainter {
  @override
  void paint(Canvas canvas, Size size) {
    final paint = Paint()
      ..color = UgiTheme.cyan.withValues(alpha: 0.08)
      ..strokeWidth = 1.0;

    for (double x = 0; x < size.width; x += 24) {
      canvas.drawLine(Offset(x, 0), Offset(x, size.height), paint);
    }
    for (double y = 0; y < size.height; y += 24) {
      canvas.drawLine(Offset(0, y), Offset(size.width, y), paint);
    }
  }

  @override
  bool shouldRepaint(covariant CustomPainter oldDelegate) => false;
}

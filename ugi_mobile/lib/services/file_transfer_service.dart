import 'dart:async';
import 'dart:io';
import 'package:crypto/crypto.dart';

enum TransferStatus {
  idle,
  transferring,
  completed,
  failed,
  cancelled,
}

class FileTransferRecord {
  final String id;
  final String fileName;
  final int fileSizeBytes;
  final String checksumSha256;
  final String destinationDevice;
  final TransferStatus status;
  final double progress;
  final DateTime timestamp;
  final bool isIncoming;

  FileTransferRecord({
    required this.id,
    required this.fileName,
    required this.fileSizeBytes,
    required this.checksumSha256,
    required this.destinationDevice,
    required this.status,
    required this.progress,
    DateTime? timestamp,
    this.isIncoming = false,
  }) : timestamp = timestamp ?? DateTime.now();

  FileTransferRecord copyWith({
    TransferStatus? status,
    double? progress,
  }) {
    return FileTransferRecord(
      id: id,
      fileName: fileName,
      fileSizeBytes: fileSizeBytes,
      checksumSha256: checksumSha256,
      destinationDevice: destinationDevice,
      status: status ?? this.status,
      progress: progress ?? this.progress,
      timestamp: timestamp,
      isIncoming: isIncoming,
    );
  }
}

class FileTransferService {
  static final FileTransferService _instance = FileTransferService._internal();
  factory FileTransferService() => _instance;
  FileTransferService._internal();

  final List<FileTransferRecord> _history = [];
  List<FileTransferRecord> get history => List.unmodifiable(_history);

  final _transferStreamController = StreamController<List<FileTransferRecord>>.broadcast();
  Stream<List<FileTransferRecord>> get transferStream => _transferStreamController.stream;

  FileTransferRecord? _activeTransfer;
  FileTransferRecord? get activeTransfer => _activeTransfer;

  Future<String> calculateSha256(File file) async {
    final bytes = await file.readAsBytes();
    return sha256.convert(bytes).toString();
  }

  Future<void> sendFileToDesktop({
    required String filePath,
    required String targetDevice,
  }) async {
    final file = File(filePath);
    if (!await file.exists()) return;

    final fileName = file.path.split(Platform.pathSeparator).last;
    final fileSizeBytes = await file.length();
    final checksum = await calculateSha256(file);

    final record = FileTransferRecord(
      id: 'tx_${DateTime.now().millisecondsSinceEpoch}',
      fileName: fileName,
      fileSizeBytes: fileSizeBytes,
      checksumSha256: checksum,
      destinationDevice: targetDevice,
      status: TransferStatus.transferring,
      progress: 0.0,
    );

    _activeTransfer = record;
    _history.insert(0, record);
    _transferStreamController.add(_history);

    // Simulate chunked upload with progress
    for (int i = 1; i <= 10; i++) {
      if (_activeTransfer?.status == TransferStatus.cancelled) break;
      await Future.delayed(const Duration(milliseconds: 200));
      _activeTransfer = _activeTransfer?.copyWith(
        progress: i / 10.0,
        status: i == 10 ? TransferStatus.completed : TransferStatus.transferring,
      );
      _updateHistoryRecord(_activeTransfer!);
    }
  }

  void cancelActiveTransfer() {
    if (_activeTransfer != null) {
      _activeTransfer = _activeTransfer!.copyWith(status: TransferStatus.cancelled);
      _updateHistoryRecord(_activeTransfer!);
    }
  }

  void _updateHistoryRecord(FileTransferRecord updated) {
    final index = _history.indexWhere((r) => r.id == updated.id);
    if (index != -1) {
      _history[index] = updated;
      _transferStreamController.add(_history);
    }
  }

  void dispose() {
    _transferStreamController.close();
  }
}

import 'dart:async';
import 'package:flutter/services.dart';
import 'package:sqflite/sqflite.dart';
import 'package:path/path.dart';
import '../core/models/memory_item.dart';
import '../core/constants/ugi_constants.dart';

class MemoryVaultService {
  static final MemoryVaultService _instance = MemoryVaultService._internal();
  factory MemoryVaultService() => _instance;
  MemoryVaultService._internal();

  static const MethodChannel _cryptoChannel = MethodChannel('com.ugi.ai.ugi_mobile/device_control');

  Future<String> _encrypt(String text) async {
    if (text.isEmpty) return text;
    try {
      return await _cryptoChannel.invokeMethod<String>('vaultEncrypt', {'text': text}) ?? text;
    } catch (_) {
      return text;
    }
  }

  Future<String> _decrypt(String text) async {
    if (!text.startsWith('ENC_GCM:')) return text;
    try {
      return await _cryptoChannel.invokeMethod<String>('vaultDecrypt', {'text': text}) ?? text;
    } catch (_) {
      return text;
    }
  }

  Database? _db;
  final _memoriesStreamController = StreamController<List<MemoryItem>>.broadcast();
  Stream<List<MemoryItem>> get memoriesStream => _memoriesStreamController.stream;

  Future<Database> get database async {
    if (_db != null) return _db!;
    _db = await _initDatabase();
    return _db!;
  }

  Future<Database> _initDatabase() async {
    final dbPath = await getDatabasesPath();
    final path = join(dbPath, 'ugi_memory_vault.db');

    return await openDatabase(
      path,
      version: 1,
      onCreate: (db, version) async {
        await db.execute('''
          CREATE TABLE memory_vault (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            content TEXT NOT NULL,
            category TEXT NOT NULL,
            importance TEXT NOT NULL,
            tags TEXT,
            created_at TEXT NOT NULL,
            updated_at TEXT NOT NULL,
            is_pinned INTEGER NOT NULL DEFAULT 0
          )
        ''');

        await _seedDefaultMemories(db);
      },
    );
  }

  Future<void> _seedDefaultMemories(Database db) async {
    final now = DateTime.now().toIso8601String();
    final initialMemories = [
      {
        'title': 'User Preferred Language',
        'content': 'Primary: Gujarati (ગુજરાતી) and English. Secondary: Hindi.',
        'category': MemoryCategory.preference.name,
        'importance': ImportanceLevel.critical.name,
        'tags': 'language,preferences,voice',
        'created_at': now,
        'updated_at': now,
        'is_pinned': 1,
      },
      {
        'title': 'UGI Operating Paradigm',
        'content': 'Act as an autonomous, high-intelligence Jarvis AI assistant for mobile and desktop.',
        'category': MemoryCategory.context.name,
        'importance': ImportanceLevel.high.name,
        'tags': 'system,philosophy,core',
        'created_at': now,
        'updated_at': now,
        'is_pinned': 1,
      },
      {
        'title': 'UGI Architecture Goal',
        'content': 'Full-stack AI assistant with multi-agent orchestration, offline memory, and vision.',
        'category': MemoryCategory.project.name,
        'importance': ImportanceLevel.high.name,
        'tags': 'project,roadmap,flutter',
        'created_at': now,
        'updated_at': now,
        'is_pinned': 0,
      },
    ];

    for (var m in initialMemories) {
      await db.insert('memory_vault', m);
    }
  }

  Future<List<MemoryItem>> getAllMemories({
    MemoryCategory? category,
    ImportanceLevel? importance,
    String? query,
  }) async {
    final db = await database;
    String whereClause = '';
    List<dynamic> whereArgs = [];

    if (category != null) {
      whereClause += 'category = ? ';
      whereArgs.add(category.name);
    }

    if (importance != null) {
      if (whereClause.isNotEmpty) whereClause += 'AND ';
      whereClause += 'importance = ? ';
      whereArgs.add(importance.name);
    }

    if (query != null && query.trim().isNotEmpty) {
      if (whereClause.isNotEmpty) whereClause += 'AND ';
      whereClause += '(title LIKE ? OR content LIKE ? OR tags LIKE ?) ';
      final q = '%${query.trim()}%';
      whereArgs.addAll([q, q, q]);
    }

    final result = await db.query(
      'memory_vault',
      where: whereClause.isNotEmpty ? whereClause : null,
      whereArgs: whereArgs.isNotEmpty ? whereArgs : null,
      orderBy: 'is_pinned DESC, updated_at DESC',
    );

    final rawList = result.map((m) => MemoryItem.fromMap(m)).toList();
    final list = <MemoryItem>[];
    for (final item in rawList) {
      list.add(item.copyWith(
        title: await _decrypt(item.title),
        content: await _decrypt(item.content),
      ));
    }
    _memoriesStreamController.add(list);
    return list;
  }

  Future<int> addMemory(MemoryItem item) async {
    final db = await database;
    final map = Map<String, dynamic>.from(item.toMap());
    map['title'] = await _encrypt(item.title);
    map['content'] = await _encrypt(item.content);
    final id = await db.insert('memory_vault', map);
    await getAllMemories();
    return id;
  }

  Future<int> updateMemory(MemoryItem item) async {
    if (item.id == null) return 0;
    final db = await database;
    final count = await db.update(
      'memory_vault',
      item.toMap(),
      where: 'id = ?',
      whereArgs: [item.id],
    );
    await getAllMemories();
    return count;
  }

  Future<int> deleteMemory(int id) async {
    final db = await database;
    final count = await db.delete(
      'memory_vault',
      where: 'id = ?',
      whereArgs: [id],
    );
    await getAllMemories();
    return count;
  }

  Future<void> clearAllMemories() async {
    final db = await database;
    await db.delete('memory_vault');
    await getAllMemories();
  }

  Future<int> getMemoryCount() async {
    final db = await database;
    final count = Sqflite.firstIntValue(await db.rawQuery('SELECT COUNT(*) FROM memory_vault')) ?? 0;
    return count;
  }

  Future<List<MemoryItem>> getRelevantMemories(String contextQuery, {int limit = 5}) async {
    final all = await getAllMemories();
    if (contextQuery.isEmpty) return all.take(limit).toList();
    final lower = contextQuery.toLowerCase();

    final scored = all.map((m) {
      int score = 0;
      if (m.title.toLowerCase().contains(lower)) score += 5;
      if (m.content.toLowerCase().contains(lower)) score += 3;
      for (var t in m.tags) {
        if (lower.contains(t.toLowerCase())) score += 4;
      }
      if (m.importance == ImportanceLevel.critical) score += 2;
      return MapEntry(m, score);
    }).where((entry) => entry.value > 0).toList();

    scored.sort((a, b) => b.value.compareTo(a.value));
    if (scored.isEmpty) return all.take(limit).toList();
    return scored.take(limit).map((e) => e.key).toList();
  }

  void dispose() {
    _memoriesStreamController.close();
  }
}

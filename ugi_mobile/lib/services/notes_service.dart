import 'dart:async';
import 'package:sqflite/sqflite.dart';
import 'package:path/path.dart';
import '../core/models/note_item.dart';
import '../core/models/task_item.dart';
import 'task_reminder_service.dart';

class NotesService {
  static final NotesService _instance = NotesService._internal();
  factory NotesService() => _instance;
  NotesService._internal();

  Database? _db;
  final _notesStreamController = StreamController<List<NoteItem>>.broadcast();
  Stream<List<NoteItem>> get notesStream => _notesStreamController.stream;

  Future<Database> get database async {
    if (_db != null) return _db!;
    _db = await _initDatabase();
    return _db!;
  }

  Future<Database> _initDatabase() async {
    final dbPath = await getDatabasesPath();
    final path = join(dbPath, 'ugi_notes.db');

    return await openDatabase(
      path,
      version: 1,
      onCreate: (db, version) async {
        await db.execute('''
          CREATE TABLE notes (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            content TEXT NOT NULL,
            summary TEXT,
            category TEXT NOT NULL,
            tags TEXT,
            created_at TEXT NOT NULL,
            updated_at TEXT NOT NULL,
            is_voice_note INTEGER NOT NULL DEFAULT 0
          )
        ''');

        final now = DateTime.now().toIso8601String();
        await db.insert('notes', {
          'title': 'UGI System Vision & Capabilities',
          'content': 'UGI is the flagship offline-first Android Personal AI Operating Assistant. Integrated with 8 specialists, encrypted memory, and neural multilingual speech.',
          'summary': 'UGI Android AI Assistant overview and core architectural pillars.',
          'category': 'Architecture',
          'tags': 'ai,system,vision',
          'created_at': now,
          'updated_at': now,
          'is_voice_note': 0,
        });
      },
    );
  }

  Future<List<NoteItem>> getAllNotes({String? category, String? query}) async {
    final db = await database;
    String whereClause = '';
    List<dynamic> whereArgs = [];

    if (category != null && category != 'All') {
      whereClause += 'category = ? ';
      whereArgs.add(category);
    }

    if (query != null && query.trim().isNotEmpty) {
      if (whereClause.isNotEmpty) whereClause += 'AND ';
      whereClause += '(title LIKE ? OR content LIKE ? OR summary LIKE ?) ';
      final q = '%${query.trim()}%';
      whereArgs.addAll([q, q, q]);
    }

    final result = await db.query(
      'notes',
      where: whereClause.isNotEmpty ? whereClause : null,
      whereArgs: whereArgs.isNotEmpty ? whereArgs : null,
      orderBy: 'updated_at DESC',
    );

    final list = result.map((m) => NoteItem.fromMap(m)).toList();
    _notesStreamController.add(list);
    return list;
  }

  Future<int> addNote(NoteItem note) async {
    final db = await database;
    final id = await db.insert('notes', note.toMap());
    await getAllNotes();
    return id;
  }

  Future<int> updateNote(NoteItem note) async {
    if (note.id == null) return 0;
    final db = await database;
    final count = await db.update(
      'notes',
      note.toMap(),
      where: 'id = ?',
      whereArgs: [note.id],
    );
    await getAllNotes();
    return count;
  }

  Future<int> deleteNote(int id) async {
    final db = await database;
    final count = await db.delete('notes', where: 'id = ?', whereArgs: [id]);
    await getAllNotes();
    return count;
  }

  Future<String> summarizeNoteContent(String content) async {
    if (content.length < 50) return content;
    final sentences = content.split(RegExp(r'(?<=[.?!])\s+'));
    if (sentences.length <= 2) return content;
    return 'Summary: ${sentences.take(2).join(' ')}';
  }

  Future<TaskItem> convertNoteToTask(NoteItem note) async {
    final task = TaskItem(
      title: note.title,
      description: note.summary ?? note.content,
      priority: TaskPriority.medium,
      hasReminder: true,
      dueDate: DateTime.now().add(const Duration(days: 1)),
      projectTag: note.category,
    );

    await TaskReminderService().addTask(task);
    return task;
  }

  void dispose() {
    _notesStreamController.close();
  }
}

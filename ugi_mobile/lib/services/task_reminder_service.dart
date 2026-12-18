import 'dart:async';
import 'package:sqflite/sqflite.dart';
import 'package:path/path.dart';
import '../core/models/task_item.dart';

class TaskReminderService {
  static final TaskReminderService _instance = TaskReminderService._internal();
  factory TaskReminderService() => _instance;
  TaskReminderService._internal();

  Database? _db;
  final _tasksStreamController = StreamController<List<TaskItem>>.broadcast();
  Stream<List<TaskItem>> get tasksStream => _tasksStreamController.stream;

  Future<Database> get database async {
    if (_db != null) return _db!;
    _db = await _initDatabase();
    return _db!;
  }

  Future<Database> _initDatabase() async {
    final dbPath = await getDatabasesPath();
    final path = join(dbPath, 'ugi_tasks_reminders.db');

    return await openDatabase(
      path,
      version: 1,
      onCreate: (db, version) async {
        await db.execute('''
          CREATE TABLE tasks (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            description TEXT,
            is_completed INTEGER NOT NULL DEFAULT 0,
            due_date TEXT,
            priority TEXT NOT NULL,
            recurrence TEXT NOT NULL,
            has_reminder INTEGER NOT NULL DEFAULT 0,
            created_at TEXT NOT NULL,
            project_tag TEXT
          )
        ''');

        final now = DateTime.now();
        await db.insert('tasks', {
          'title': 'Verify UGI Mobile Architecture',
          'description': 'Test Neural Voice, Vision Center, and Memory Vault.',
          'is_completed': 0,
          'due_date': now.add(const Duration(hours: 4)).toIso8601String(),
          'priority': TaskPriority.urgent.name,
          'recurrence': RecurrencePattern.none.name,
          'has_reminder': 1,
          'created_at': now.toIso8601String(),
          'project_tag': 'UGI System',
        });
        await db.insert('tasks', {
          'title': 'Review Daily Assistant Briefing',
          'description': 'Listen to morning routine update in Gujarati/English.',
          'is_completed': 1,
          'due_date': now.toIso8601String(),
          'priority': TaskPriority.medium.name,
          'recurrence': RecurrencePattern.daily.name,
          'has_reminder': 1,
          'created_at': now.toIso8601String(),
          'project_tag': 'Daily AI',
        });
      },
    );
  }

  Future<List<TaskItem>> getAllTasks({bool? isCompleted, TaskPriority? priority}) async {
    final db = await database;
    String whereClause = '';
    List<dynamic> whereArgs = [];

    if (isCompleted != null) {
      whereClause += 'is_completed = ? ';
      whereArgs.add(isCompleted ? 1 : 0);
    }

    if (priority != null) {
      if (whereClause.isNotEmpty) whereClause += 'AND ';
      whereClause += 'priority = ? ';
      whereArgs.add(priority.name);
    }

    final result = await db.query(
      'tasks',
      where: whereClause.isNotEmpty ? whereClause : null,
      whereArgs: whereArgs.isNotEmpty ? whereArgs : null,
      orderBy: 'is_completed ASC, due_date ASC, created_at DESC',
    );

    final list = result.map((m) => TaskItem.fromMap(m)).toList();
    _tasksStreamController.add(list);
    return list;
  }

  Future<int> addTask(TaskItem task) async {
    final db = await database;
    final id = await db.insert('tasks', task.toMap());
    await getAllTasks();
    return id;
  }

  Future<int> updateTask(TaskItem task) async {
    if (task.id == null) return 0;
    final db = await database;
    final count = await db.update(
      'tasks',
      task.toMap(),
      where: 'id = ?',
      whereArgs: [task.id],
    );
    await getAllTasks();
    return count;
  }

  Future<int> toggleTaskCompletion(int id, bool currentStatus) async {
    final db = await database;
    final count = await db.update(
      'tasks',
      {'is_completed': currentStatus ? 0 : 1},
      where: 'id = ?',
      whereArgs: [id],
    );
    await getAllTasks();
    return count;
  }

  Future<int> deleteTask(int id) async {
    final db = await database;
    final count = await db.delete('tasks', where: 'id = ?', whereArgs: [id]);
    await getAllTasks();
    return count;
  }

  Future<int> getPendingTaskCount() async {
    final db = await database;
    final count = Sqflite.firstIntValue(
      await db.rawQuery('SELECT COUNT(*) FROM tasks WHERE is_completed = 0'),
    ) ?? 0;
    return count;
  }

  TaskItem parseNaturalLanguageTask(String input) {
    String clean = input.trim();
    DateTime dueDate = DateTime.now().add(const Duration(hours: 1));
    TaskPriority priority = TaskPriority.medium;

    final lower = clean.toLowerCase();

    if (lower.contains('urgent') || lower.contains('immediately') || lower.contains('emergency') || lower.contains('તરત જ')) {
      priority = TaskPriority.urgent;
    } else if (lower.contains('important') || lower.contains('high') || lower.contains('મહત્વપૂર્ણ')) {
      priority = TaskPriority.high;
    }

    if (lower.contains('tomorrow') || lower.contains('કાલે') || lower.contains('कल')) {
      dueDate = DateTime.now().add(const Duration(days: 1));
      if (lower.contains('morning') || lower.contains('9 am') || lower.contains('સવારે')) {
        dueDate = DateTime(dueDate.year, dueDate.month, dueDate.day, 9, 0);
      } else if (lower.contains('evening') || lower.contains('6 pm') || lower.contains('સાંજે')) {
        dueDate = DateTime(dueDate.year, dueDate.month, dueDate.day, 18, 0);
      }
    } else if (lower.contains('tonight') || lower.contains('આજે રાત્રે')) {
      final now = DateTime.now();
      dueDate = DateTime(now.year, now.month, now.day, 21, 0);
    }

    String title = clean;
    final prefixes = [
      'remind me to ',
      'remind me ',
      'set a task to ',
      'create task ',
      'મને યાદ અપાવજો કે ',
      'ટાસ્ક ઉમેરો ',
      'याद दिलाना कि '
    ];
    for (var p in prefixes) {
      if (title.toLowerCase().startsWith(p)) {
        title = title.substring(p.length);
        break;
      }
    }

    return TaskItem(
      title: title.isEmpty ? 'Untitled Task' : title,
      description: 'Created via Natural Voice Assistant',
      dueDate: dueDate,
      priority: priority,
      hasReminder: true,
    );
  }

  void dispose() {
    _tasksStreamController.close();
  }
}

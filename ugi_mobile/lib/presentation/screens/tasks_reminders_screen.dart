import 'package:flutter/material.dart';
import 'package:google_fonts/google_fonts.dart';
import 'package:intl/intl.dart';
import '../../core/models/task_item.dart';
import '../../core/theme/ugi_theme.dart';
import '../../services/task_reminder_service.dart';
import '../widgets/glass_card.dart';
import '../widgets/hud_widgets.dart';

class TasksRemindersScreen extends StatefulWidget {
  const TasksRemindersScreen({super.key});

  @override
  State<TasksRemindersScreen> createState() => _TasksRemindersScreenState();
}

class _TasksRemindersScreenState extends State<TasksRemindersScreen> {
  final TextEditingController _taskInputCtrl = TextEditingController();
  TaskPriority? _selectedPriority;
  bool _showCompleted = false;

  void _createTask() async {
    final text = _taskInputCtrl.text.trim();
    if (text.isEmpty) return;
    _taskInputCtrl.clear();

    final task = TaskReminderService().parseNaturalLanguageTask(text);
    await TaskReminderService().addTask(task);
    setState(() {});
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      backgroundColor: UgiTheme.background,
      appBar: AppBar(
        title: Text('TASKS & REMINDERS', style: GoogleFonts.orbitron(fontSize: 16, fontWeight: FontWeight.bold)),
      ),
      body: HudBackground(
        child: Column(
        children: [
          // 1. Natural Language Task Creator
          Padding(
            padding: const EdgeInsets.all(16),
            child: GlassCard(
              padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 8),
              borderColor: UgiTheme.emerald.withValues(alpha: 0.4),
              child: Row(
                children: [
                  const Icon(Icons.add_task, color: UgiTheme.emerald, size: 22),
                  const SizedBox(width: 10),
                  Expanded(
                    child: TextField(
                      controller: _taskInputCtrl,
                      onSubmitted: (_) => _createTask(),
                      decoration: const InputDecoration(
                        hintText: 'e.g. "Remind me tomorrow at 9 AM to check server"',
                        border: InputBorder.none,
                        enabledBorder: InputBorder.none,
                        focusedBorder: InputBorder.none,
                        fillColor: Colors.transparent,
                      ),
                    ),
                  ),
                  IconButton(
                    icon: const Icon(Icons.send, color: UgiTheme.emerald),
                    onPressed: _createTask,
                  ),
                ],
              ),
            ),
          ),

          // 2. Filter Bar
          Padding(
            padding: const EdgeInsets.symmetric(horizontal: 16),
            child: Row(
              mainAxisAlignment: MainAxisAlignment.spaceBetween,
              children: [
                Row(
                  children: [
                    ChoiceChip(
                      label: const Text('Pending', style: TextStyle(fontSize: 11)),
                      selected: !_showCompleted,
                      selectedColor: UgiTheme.emerald,
                      backgroundColor: UgiTheme.surfaceLight,
                      onSelected: (_) => setState(() => _showCompleted = false),
                    ),
                    const SizedBox(width: 8),
                    ChoiceChip(
                      label: const Text('Completed', style: TextStyle(fontSize: 11)),
                      selected: _showCompleted,
                      selectedColor: UgiTheme.cyan,
                      backgroundColor: UgiTheme.surfaceLight,
                      onSelected: (_) => setState(() => _showCompleted = true),
                    ),
                  ],
                ),
              ],
            ),
          ),

          const SizedBox(height: 8),

          // 3. Task List
          Expanded(
            child: StreamBuilder<List<TaskItem>>(
              stream: TaskReminderService().tasksStream,
              builder: (context, snapshot) {
                return FutureBuilder<List<TaskItem>>(
                  future: TaskReminderService().getAllTasks(
                    isCompleted: _showCompleted ? true : false,
                    priority: _selectedPriority,
                  ),
                  builder: (context, snap) {
                    final tasks = snap.data ?? [];
                    if (tasks.isEmpty) {
                      return Center(
                        child: Column(
                          mainAxisAlignment: MainAxisAlignment.center,
                          children: [
                            Icon(
                              _showCompleted ? Icons.done_all : Icons.checklist,
                              size: 48,
                              color: UgiTheme.textMuted,
                            ),
                            const SizedBox(height: 12),
                            Text(
                              _showCompleted ? 'No completed tasks yet.' : 'No pending tasks.',
                              style: const TextStyle(color: UgiTheme.textMuted),
                            ),
                          ],
                        ),
                      );
                    }

                    return ListView.builder(
                      padding: const EdgeInsets.all(16),
                      itemCount: tasks.length,
                      itemBuilder: (context, index) {
                        final task = tasks[index];
                        Color priorityColor = UgiTheme.cyan;
                        if (task.priority == TaskPriority.urgent) priorityColor = UgiTheme.rose;
                        if (task.priority == TaskPriority.high) priorityColor = UgiTheme.amber;

                        return Dismissible(
                          key: Key(task.id.toString()),
                          direction: DismissDirection.endToStart,
                          background: Container(
                            alignment: Alignment.centerRight,
                            padding: const EdgeInsets.only(right: 20),
                            color: UgiTheme.rose.withValues(alpha: 0.2),
                            child: const Icon(Icons.delete, color: UgiTheme.rose),
                          ),
                          onDismissed: (_) {
                            if (task.id != null) TaskReminderService().deleteTask(task.id!);
                          },
                          child: GlassCard(
                            margin: const EdgeInsets.only(bottom: 10),
                            padding: const EdgeInsets.all(12),
                            child: Row(
                              children: [
                                Checkbox(
                                  value: task.isCompleted,
                                  activeColor: UgiTheme.emerald,
                                  onChanged: (_) async {
                                    if (task.id != null) {
                                      await TaskReminderService().toggleTaskCompletion(task.id!, task.isCompleted);
                                      setState(() {});
                                    }
                                  },
                                ),
                                const SizedBox(width: 8),
                                Expanded(
                                  child: Column(
                                    crossAxisAlignment: CrossAxisAlignment.start,
                                    children: [
                                      Text(
                                        task.title,
                                        style: TextStyle(
                                          fontSize: 13,
                                          fontWeight: FontWeight.bold,
                                          decoration: task.isCompleted ? TextDecoration.lineThrough : null,
                                          color: task.isCompleted ? UgiTheme.textMuted : UgiTheme.textPrimary,
                                        ),
                                      ),
                                      if (task.dueDate != null) ...[
                                        const SizedBox(height: 2),
                                        Row(
                                          children: [
                                            const Icon(Icons.access_time, size: 11, color: UgiTheme.textMuted),
                                            const SizedBox(width: 4),
                                            Text(
                                              DateFormat('MMM d, h:mm a').format(task.dueDate!),
                                              style: const TextStyle(fontSize: 10, color: UgiTheme.textMuted),
                                            ),
                                          ],
                                        ),
                                      ],
                                    ],
                                  ),
                                ),
                                Container(
                                  padding: const EdgeInsets.symmetric(horizontal: 6, vertical: 2),
                                  decoration: BoxDecoration(
                                    color: priorityColor.withValues(alpha: 0.15),
                                    borderRadius: BorderRadius.circular(4),
                                    border: Border.all(color: priorityColor.withValues(alpha: 0.4), width: 0.8),
                                  ),
                                  child: Text(
                                    task.priority.label,
                                    style: TextStyle(fontSize: 9, fontWeight: FontWeight.bold, color: priorityColor),
                                  ),
                                ),
                              ],
                            ),
                          ),
                        );
                      },
                    );
                  },
                );
              },
            ),
          ),
        ],
      ),
    ),
    );
  }
}

import 'package:flutter/material.dart';
import 'package:google_fonts/google_fonts.dart';
import 'package:intl/intl.dart';
import '../../core/models/note_item.dart';
import '../../core/theme/ugi_theme.dart';
import '../../services/notes_service.dart';
import '../widgets/glass_card.dart';
import '../widgets/hud_widgets.dart';

class SmartNotesScreen extends StatefulWidget {
  const SmartNotesScreen({super.key});

  @override
  State<SmartNotesScreen> createState() => _SmartNotesScreenState();
}

class _SmartNotesScreenState extends State<SmartNotesScreen> {
  final TextEditingController _searchCtrl = TextEditingController();
  List<NoteItem> _notes = [];
  bool _isLoading = true;

  @override
  void initState() {
    super.initState();
    _loadNotes();
  }

  Future<void> _loadNotes() async {
    setState(() => _isLoading = true);
    final list = await NotesService().getAllNotes(query: _searchCtrl.text);
    if (!mounted) return;
    setState(() {
      _notes = list;
      _isLoading = false;
    });
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      backgroundColor: UgiTheme.background,
      appBar: AppBar(
        title: Text('SMART NOTES & DIGESTS', style: GoogleFonts.orbitron(fontSize: 16, fontWeight: FontWeight.bold)),
        actions: [
          IconButton(
            icon: const Icon(Icons.add, color: UgiTheme.cyan),
            onPressed: _showCreateNoteDialog,
          ),
        ],
      ),
      body: HudBackground(
        child: Column(
        children: [
          Padding(
            padding: const EdgeInsets.all(16),
            child: TextField(
              controller: _searchCtrl,
              onChanged: (_) => _loadNotes(),
              decoration: InputDecoration(
                hintText: 'Search AI notes & summaries...',
                prefixIcon: const Icon(Icons.search, color: UgiTheme.cyan),
                suffixIcon: _searchCtrl.text.isNotEmpty
                    ? IconButton(
                        icon: const Icon(Icons.clear),
                        onPressed: () {
                          _searchCtrl.clear();
                          _loadNotes();
                        },
                      )
                    : null,
              ),
            ),
          ),
          Expanded(
            child: _isLoading
                ? const Center(child: CircularProgressIndicator(color: UgiTheme.cyan))
                : _notes.isEmpty
                    ? const Center(child: Text('No notes created yet.', style: TextStyle(color: UgiTheme.textMuted)))
                    : ListView.builder(
                        padding: const EdgeInsets.all(16),
                        itemCount: _notes.length,
                        itemBuilder: (context, index) {
                          final note = _notes[index];

                          return GlassCard(
                            margin: const EdgeInsets.only(bottom: 12),
                            child: Column(
                              crossAxisAlignment: CrossAxisAlignment.start,
                              children: [
                                Row(
                                  mainAxisAlignment: MainAxisAlignment.spaceBetween,
                                  children: [
                                    Expanded(
                                      child: Text(
                                        note.title,
                                        style: const TextStyle(fontSize: 15, fontWeight: FontWeight.bold),
                                      ),
                                    ),
                                    Text(
                                      DateFormat('MMM d, h:mm a').format(note.updatedAt),
                                      style: const TextStyle(fontSize: 9, color: UgiTheme.textMuted),
                                    ),
                                  ],
                                ),
                                const SizedBox(height: 6),
                                Text(
                                  note.content,
                                  maxLines: 4,
                                  overflow: TextOverflow.ellipsis,
                                  style: const TextStyle(fontSize: 12, color: UgiTheme.textSecondary),
                                ),
                                if (note.summary != null) ...[
                                  const SizedBox(height: 8),
                                  Container(
                                    padding: const EdgeInsets.all(8),
                                    decoration: BoxDecoration(
                                      color: UgiTheme.amber.withValues(alpha: 0.1),
                                      borderRadius: BorderRadius.circular(8),
                                      border: Border.all(color: UgiTheme.amber.withValues(alpha: 0.3)),
                                    ),
                                    child: Row(
                                      crossAxisAlignment: CrossAxisAlignment.start,
                                      children: [
                                        const Icon(Icons.auto_awesome, size: 14, color: UgiTheme.amber),
                                        const SizedBox(width: 6),
                                        Expanded(
                                          child: Text(
                                            note.summary!,
                                            style: const TextStyle(fontSize: 10, color: UgiTheme.amber, fontStyle: FontStyle.italic),
                                          ),
                                        ),
                                      ],
                                    ),
                                  ),
                                ],
                                const SizedBox(height: 10),
                                Row(
                                  mainAxisAlignment: MainAxisAlignment.spaceBetween,
                                  children: [
                                    Container(
                                      padding: const EdgeInsets.symmetric(horizontal: 6, vertical: 2),
                                      decoration: BoxDecoration(
                                        color: UgiTheme.cyan.withValues(alpha: 0.15),
                                        borderRadius: BorderRadius.circular(4),
                                      ),
                                      child: Text(note.category, style: const TextStyle(fontSize: 9, color: UgiTheme.cyan)),
                                    ),
                                    Row(
                                      children: [
                                        IconButton(
                                          icon: const Icon(Icons.checklist, size: 18, color: UgiTheme.emerald),
                                          tooltip: 'Convert to Task',
                                          onPressed: () async {
                                            await NotesService().convertNoteToTask(note);
                                            if (!context.mounted) return;
                                            ScaffoldMessenger.of(context).showSnackBar(
                                              SnackBar(content: Text('Converted "${note.title}" to active task!')),
                                            );
                                          },
                                        ),
                                        IconButton(
                                          icon: const Icon(Icons.auto_awesome, size: 18, color: UgiTheme.amber),
                                          tooltip: 'AI Summarize',
                                          onPressed: () async {
                                            final sum = await NotesService().summarizeNoteContent(note.content);
                                            await NotesService().updateNote(note.copyWith(summary: sum));
                                            _loadNotes();
                                          },
                                        ),
                                        IconButton(
                                          icon: const Icon(Icons.delete_outline, size: 18, color: UgiTheme.rose),
                                          onPressed: () async {
                                            if (note.id != null) {
                                              await NotesService().deleteNote(note.id!);
                                              _loadNotes();
                                            }
                                          },
                                        ),
                                      ],
                                    ),
                                  ],
                                ),
                              ],
                            ),
                          );
                        },
                      ),
          ),
        ],
      ),
    ),
    );
  }

  void _showCreateNoteDialog() {
    final titleCtrl = TextEditingController();
    final contentCtrl = TextEditingController();
    String category = 'General';

    showDialog(
      context: context,
      builder: (context) {
        return AlertDialog(
          backgroundColor: UgiTheme.surface,
          title: Text('Create Smart Note', style: GoogleFonts.orbitron(fontSize: 14, color: UgiTheme.cyan)),
          content: Column(
            mainAxisSize: MainAxisSize.min,
            children: [
              TextField(controller: titleCtrl, decoration: const InputDecoration(labelText: 'Title')),
              const SizedBox(height: 8),
              TextField(controller: contentCtrl, maxLines: 4, decoration: const InputDecoration(labelText: 'Content')),
            ],
          ),
          actions: [
            TextButton(onPressed: () => Navigator.pop(context), child: const Text('Cancel')),
            ElevatedButton(
              onPressed: () async {
                if (titleCtrl.text.isNotEmpty && contentCtrl.text.isNotEmpty) {
                  final note = NoteItem(
                    title: titleCtrl.text,
                    content: contentCtrl.text,
                    category: category,
                  );
                  await NotesService().addNote(note);
                  if (!context.mounted) return;
                  Navigator.pop(context);
                  _loadNotes();
                }
              },
              child: const Text('Save Note'),
            ),
          ],
        );
      },
    );
  }
}

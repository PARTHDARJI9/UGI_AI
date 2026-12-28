import 'package:flutter/material.dart';
import 'package:google_fonts/google_fonts.dart';
import '../../core/theme/ugi_theme.dart';
import '../../services/knowledge_service.dart';
import '../widgets/glass_card.dart';
import '../widgets/hud_widgets.dart';

class KnowledgeHubScreen extends StatefulWidget {
  const KnowledgeHubScreen({super.key});

  @override
  State<KnowledgeHubScreen> createState() => _KnowledgeHubScreenState();
}

class _KnowledgeHubScreenState extends State<KnowledgeHubScreen> {
  final TextEditingController _searchCtrl = TextEditingController();

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      backgroundColor: UgiTheme.background,
      appBar: AppBar(
        title: Text('KNOWLEDGE & DOCS', style: GoogleFonts.orbitron(fontSize: 16, fontWeight: FontWeight.bold)),
        actions: [
          IconButton(
            icon: const Icon(Icons.post_add, color: UgiTheme.cyan),
            onPressed: _showAddDocModal,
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
              onChanged: (_) => setState(() {}),
              decoration: const InputDecoration(
                hintText: 'Search indexed documents & research papers...',
                prefixIcon: Icon(Icons.search, color: UgiTheme.cyan),
              ),
            ),
          ),
          Expanded(
            child: StreamBuilder<List<KnowledgeDoc>>(
              stream: KnowledgeService().docsStream,
              initialData: KnowledgeService().docs,
              builder: (context, snap) {
                final docs = KnowledgeService().searchKnowledge(_searchCtrl.text);

                if (docs.isEmpty) {
                  return const Center(
                    child: Text('No indexed documents found.', style: TextStyle(color: UgiTheme.textMuted)),
                  );
                }

                return ListView.builder(
                  padding: const EdgeInsets.symmetric(horizontal: 16),
                  itemCount: docs.length,
                  itemBuilder: (context, index) {
                    final doc = docs[index];

                    return GlassCard(
                      margin: const EdgeInsets.only(bottom: 12),
                      child: Column(
                        crossAxisAlignment: CrossAxisAlignment.start,
                        children: [
                          Row(
                            mainAxisAlignment: MainAxisAlignment.spaceBetween,
                            children: [
                              Row(
                                children: [
                                  Container(
                                    padding: const EdgeInsets.symmetric(horizontal: 6, vertical: 2),
                                    decoration: BoxDecoration(
                                      color: UgiTheme.cyan.withValues(alpha: 0.15),
                                      borderRadius: BorderRadius.circular(4),
                                    ),
                                    child: Text(
                                      doc.docType.toUpperCase(),
                                      style: GoogleFonts.orbitron(fontSize: 8, fontWeight: FontWeight.bold, color: UgiTheme.cyan),
                                    ),
                                  ),
                                  const SizedBox(width: 8),
                                  Text('${doc.tokenCount} Tokens', style: const TextStyle(fontSize: 10, color: UgiTheme.textMuted)),
                                ],
                              ),
                              IconButton(
                                icon: const Icon(Icons.delete_outline, size: 16, color: UgiTheme.rose),
                                onPressed: () {
                                  KnowledgeService().removeDocument(doc.id);
                                },
                              ),
                            ],
                          ),
                          const SizedBox(height: 4),
                          Text(doc.title, style: const TextStyle(fontSize: 14, fontWeight: FontWeight.bold)),
                          const SizedBox(height: 6),
                          Text(doc.snippet, style: const TextStyle(fontSize: 11, color: UgiTheme.textSecondary, height: 1.4)),
                          const SizedBox(height: 8),
                          Wrap(
                            spacing: 4,
                            children: doc.tags.map((t) {
                              return Container(
                                padding: const EdgeInsets.symmetric(horizontal: 6, vertical: 2),
                                decoration: BoxDecoration(
                                  color: UgiTheme.surfaceLight,
                                  borderRadius: BorderRadius.circular(4),
                                ),
                                child: Text('#$t', style: const TextStyle(fontSize: 9, color: UgiTheme.amber)),
                              );
                            }).toList(),
                          ),
                        ],
                      ),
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

  void _showAddDocModal() {
    final titleCtrl = TextEditingController();
    final snippetCtrl = TextEditingController();
    final tagCtrl = TextEditingController();

    showDialog(
      context: context,
      builder: (context) {
        return AlertDialog(
          backgroundColor: UgiTheme.surface,
          title: Text('Index New Knowledge Doc', style: GoogleFonts.orbitron(fontSize: 14, color: UgiTheme.cyan)),
          content: Column(
            mainAxisSize: MainAxisSize.min,
            children: [
              TextField(controller: titleCtrl, decoration: const InputDecoration(labelText: 'Document Title')),
              const SizedBox(height: 8),
              TextField(controller: snippetCtrl, maxLines: 3, decoration: const InputDecoration(labelText: 'Snippet / Content')),
              const SizedBox(height: 8),
              TextField(controller: tagCtrl, decoration: const InputDecoration(labelText: 'Tags (comma separated)')),
            ],
          ),
          actions: [
            TextButton(onPressed: () => Navigator.pop(context), child: const Text('Cancel')),
            ElevatedButton(
              onPressed: () {
                if (titleCtrl.text.isNotEmpty && snippetCtrl.text.isNotEmpty) {
                  final doc = KnowledgeDoc(
                    id: 'doc_${DateTime.now().millisecondsSinceEpoch}',
                    title: titleCtrl.text,
                    docType: 'Manual',
                    snippet: snippetCtrl.text,
                    tokenCount: snippetCtrl.text.length * 2,
                    tags: tagCtrl.text.split(',').map((s) => s.trim()).where((s) => s.isNotEmpty).toList(),
                  );
                  KnowledgeService().addDocument(doc);
                  Navigator.pop(context);
                }
              },
              child: const Text('Index Doc'),
            ),
          ],
        );
      },
    );
  }
}

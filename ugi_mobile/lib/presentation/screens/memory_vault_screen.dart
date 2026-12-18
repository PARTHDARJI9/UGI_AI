import 'package:flutter/material.dart';
import 'package:google_fonts/google_fonts.dart';
import '../../core/constants/ugi_constants.dart';
import '../../core/models/memory_item.dart';
import '../../core/theme/ugi_theme.dart';
import '../../services/memory_vault_service.dart';
import '../widgets/glass_card.dart';

class MemoryVaultScreen extends StatefulWidget {
  const MemoryVaultScreen({super.key});

  @override
  State<MemoryVaultScreen> createState() => _MemoryVaultScreenState();
}

class _MemoryVaultScreenState extends State<MemoryVaultScreen> {
  final TextEditingController _searchController = TextEditingController();
  MemoryCategory? _selectedCategory;
  final ImportanceLevel? _selectedImportance = null;
  List<MemoryItem> _memories = [];
  bool _isLoading = true;

  @override
  void initState() {
    super.initState();
    _loadMemories();
  }

  Future<void> _loadMemories() async {
    setState(() {
      _isLoading = true;
    });
    final list = await MemoryVaultService().getAllMemories(
      category: _selectedCategory,
      importance: _selectedImportance,
      query: _searchController.text,
    );
    if (!mounted) return;
    setState(() {
      _memories = list;
      _isLoading = false;
    });
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      backgroundColor: UgiTheme.background,
      appBar: AppBar(
        title: Text('MEMORY VAULT', style: GoogleFonts.orbitron(fontSize: 16, fontWeight: FontWeight.bold)),
        actions: [
          IconButton(
            icon: const Icon(Icons.add, color: UgiTheme.cyan),
            onPressed: () => _showAddMemoryDialog(),
          ),
          PopupMenuButton<String>(
            icon: const Icon(Icons.more_vert, color: UgiTheme.textMuted),
            onSelected: (val) async {
              if (val == 'clear') {
                await MemoryVaultService().clearAllMemories();
                _loadMemories();
              }
            },
            itemBuilder: (_) => [
              const PopupMenuItem(value: 'clear', child: Text('Clear All Memories', style: TextStyle(color: UgiTheme.rose))),
            ],
          ),
        ],
      ),
      body: Column(
        children: [
          Padding(
            padding: const EdgeInsets.all(16),
            child: TextField(
              controller: _searchController,
              onChanged: (_) => _loadMemories(),
              decoration: InputDecoration(
                hintText: 'Search encrypted memories, tags, facts...',
                prefixIcon: const Icon(Icons.search, color: UgiTheme.cyan),
                suffixIcon: _searchController.text.isNotEmpty
                    ? IconButton(
                        icon: const Icon(Icons.clear),
                        onPressed: () {
                          _searchController.clear();
                          _loadMemories();
                        },
                      )
                    : null,
              ),
            ),
          ),
          SizedBox(
            height: 38,
            child: ListView(
              scrollDirection: Axis.horizontal,
              padding: const EdgeInsets.symmetric(horizontal: 16),
              children: [
                _buildFilterChip('All', _selectedCategory == null, () {
                  setState(() => _selectedCategory = null);
                  _loadMemories();
                }),
                ...MemoryCategory.values.map((cat) {
                  return _buildFilterChip(cat.label, _selectedCategory == cat, () {
                    setState(() => _selectedCategory = cat);
                    _loadMemories();
                  });
                }),
              ],
            ),
          ),
          const SizedBox(height: 8),
          Expanded(
            child: _isLoading
                ? const Center(child: CircularProgressIndicator(color: UgiTheme.cyan))
                : _memories.isEmpty
                    ? Center(
                        child: Column(
                          mainAxisAlignment: MainAxisAlignment.center,
                          children: [
                            const Icon(Icons.lock_clock, size: 48, color: UgiTheme.textMuted),
                            const SizedBox(height: 12),
                            const Text('No Memories Recorded in Vault', style: TextStyle(color: UgiTheme.textMuted)),
                          ],
                        ),
                      )
                    : ListView.builder(
                        padding: const EdgeInsets.all(16),
                        itemCount: _memories.length,
                        itemBuilder: (context, index) {
                          final mem = _memories[index];
                          Color badgeColor = UgiTheme.cyan;
                          if (mem.importance == ImportanceLevel.critical) badgeColor = UgiTheme.rose;
                          if (mem.importance == ImportanceLevel.high) badgeColor = UgiTheme.amber;

                          return Dismissible(
                            key: Key(mem.id.toString()),
                            direction: DismissDirection.endToStart,
                            background: Container(
                              alignment: Alignment.centerRight,
                              padding: const EdgeInsets.only(right: 20),
                              color: UgiTheme.rose.withValues(alpha: 0.2),
                              child: const Icon(Icons.delete, color: UgiTheme.rose),
                            ),
                            onDismissed: (_) {
                              if (mem.id != null) MemoryVaultService().deleteMemory(mem.id!);
                            },
                            child: GlassCard(
                              margin: const EdgeInsets.only(bottom: 12),
                              borderColor: mem.isPinned ? UgiTheme.amber.withValues(alpha: 0.6) : UgiTheme.surfaceBorder,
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
                                              color: badgeColor.withValues(alpha: 0.15),
                                              borderRadius: BorderRadius.circular(4),
                                              border: Border.all(color: badgeColor.withValues(alpha: 0.4), width: 0.8),
                                            ),
                                            child: Text(
                                              mem.category.label.toUpperCase(),
                                              style: GoogleFonts.orbitron(fontSize: 8, fontWeight: FontWeight.bold, color: badgeColor),
                                            ),
                                          ),
                                          if (mem.isPinned) ...[
                                            const SizedBox(width: 6),
                                            const Icon(Icons.push_pin, size: 12, color: UgiTheme.amber),
                                          ],
                                        ],
                                      ),
                                      Text(
                                        mem.importance.label,
                                        style: TextStyle(fontSize: 9, fontWeight: FontWeight.bold, color: badgeColor),
                                      ),
                                    ],
                                  ),
                                  const SizedBox(height: 6),
                                  Text(mem.title, style: const TextStyle(fontSize: 14, fontWeight: FontWeight.bold)),
                                  const SizedBox(height: 4),
                                  Text(mem.content, style: const TextStyle(fontSize: 12, color: UgiTheme.textSecondary)),
                                  if (mem.tags.isNotEmpty) ...[
                                    const SizedBox(height: 8),
                                    Wrap(
                                      spacing: 4,
                                      runSpacing: 4,
                                      children: mem.tags.map((t) {
                                        return Container(
                                          padding: const EdgeInsets.symmetric(horizontal: 6, vertical: 2),
                                          decoration: BoxDecoration(
                                            color: UgiTheme.surfaceLight,
                                            borderRadius: BorderRadius.circular(4),
                                          ),
                                          child: Text('#$t', style: const TextStyle(fontSize: 9, color: UgiTheme.cyan)),
                                        );
                                      }).toList(),
                                    ),
                                  ],
                                ],
                              ),
                            ),
                          );
                        },
                      ),
          ),
        ],
      ),
    );
  }

  Widget _buildFilterChip(String label, bool isSelected, VoidCallback onTap) {
    return Padding(
      padding: const EdgeInsets.only(right: 6),
      child: ChoiceChip(
        label: Text(label, style: TextStyle(fontSize: 11, color: isSelected ? Colors.black : UgiTheme.textPrimary)),
        selected: isSelected,
        selectedColor: UgiTheme.cyan,
        backgroundColor: UgiTheme.surfaceLight,
        onSelected: (_) => onTap(),
      ),
    );
  }

  void _showAddMemoryDialog() {
    final titleCtrl = TextEditingController();
    final contentCtrl = TextEditingController();
    final tagsCtrl = TextEditingController();
    MemoryCategory category = MemoryCategory.fact;
    ImportanceLevel importance = ImportanceLevel.medium;

    showDialog(
      context: context,
      builder: (context) {
        return StatefulBuilder(
          builder: (context, setDlgState) {
            return AlertDialog(
              backgroundColor: UgiTheme.surface,
              title: Text('Add to Memory Vault', style: GoogleFonts.orbitron(fontSize: 14, color: UgiTheme.cyan)),
              content: SingleChildScrollView(
                child: Column(
                  mainAxisSize: MainAxisSize.min,
                  children: [
                    TextField(controller: titleCtrl, decoration: const InputDecoration(labelText: 'Title / Subject')),
                    const SizedBox(height: 8),
                    TextField(controller: contentCtrl, maxLines: 3, decoration: const InputDecoration(labelText: 'Memory / Fact Content')),
                    const SizedBox(height: 8),
                    TextField(controller: tagsCtrl, decoration: const InputDecoration(labelText: 'Tags (comma separated)')),
                    const SizedBox(height: 12),
                    DropdownButtonFormField<MemoryCategory>(
                      initialValue: category,
                      decoration: const InputDecoration(labelText: 'Category'),
                      items: MemoryCategory.values.map((c) => DropdownMenuItem(value: c, child: Text(c.label))).toList(),
                      onChanged: (v) => setDlgState(() => category = v!),
                    ),
                    const SizedBox(height: 8),
                    DropdownButtonFormField<ImportanceLevel>(
                      initialValue: importance,
                      decoration: const InputDecoration(labelText: 'Importance'),
                      items: ImportanceLevel.values.map((i) => DropdownMenuItem(value: i, child: Text(i.label))).toList(),
                      onChanged: (v) => setDlgState(() => importance = v!),
                    ),
                  ],
                ),
              ),
              actions: [
                TextButton(onPressed: () => Navigator.pop(context), child: const Text('Cancel')),
                ElevatedButton(
                  onPressed: () async {
                    if (titleCtrl.text.isNotEmpty && contentCtrl.text.isNotEmpty) {
                      final item = MemoryItem(
                        title: titleCtrl.text,
                        content: contentCtrl.text,
                        category: category,
                        importance: importance,
                        tags: tagsCtrl.text.split(',').map((s) => s.trim()).where((s) => s.isNotEmpty).toList(),
                      );
                      await MemoryVaultService().addMemory(item);
                      if (context.mounted) {
                        Navigator.pop(context);
                      }
                      _loadMemories();
                    }
                  },
                  child: const Text('Save Fact'),
                ),
              ],
            );
          },
        );
      },
    );
  }
}

import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import '../../core/constants/ugi_constants.dart';
import '../../core/models/memory_item.dart';
import '../../core/models/note_item.dart';
import '../../core/theme/ugi_theme.dart';
import '../../services/device_control_service.dart';
import '../../services/memory_vault_service.dart';
import '../../services/notes_service.dart';
import '../widgets/hud_widgets.dart';
import 'vault_lock_screen.dart';

class MemoryVaultScreen extends StatefulWidget {
  const MemoryVaultScreen({super.key});

  @override
  State<MemoryVaultScreen> createState() => _MemoryVaultScreenState();
}

class _MemoryVaultScreenState extends State<MemoryVaultScreen> with WidgetsBindingObserver {
  final PageController _pageCtrl = PageController(viewportFraction: 0.82);
  List<MemoryItem> _memories = [];
  List<NoteItem> _notes = [];
  bool _isLoading = true;
  double _currentPage = 0.0;

  @override
  void initState() {
    super.initState();
    WidgetsBinding.instance.addObserver(this);
    _pageCtrl.addListener(() {
      if (mounted) {
        setState(() => _currentPage = _pageCtrl.page ?? 0.0);
      }
    });
    _loadVault();
  }

  @override
  void dispose() {
    WidgetsBinding.instance.removeObserver(this);
    _pageCtrl.dispose();
    super.dispose();
  }

  /// Auto-lock the Vault whenever the app goes to background.
  @override
  void didChangeAppLifecycleState(AppLifecycleState state) {
    if (state == AppLifecycleState.paused || state == AppLifecycleState.hidden) {
      if (mounted) {
        Navigator.pushReplacement(
          context,
          MaterialPageRoute(builder: (_) => const VaultLockScreen()),
        );
      }
    }
  }

  Future<void> _loadVault() async {
    setState(() => _isLoading = true);
    final mems = await MemoryVaultService().getAllMemories();
    final notes = await NotesService().getAllNotes();
    if (!mounted) return;
    setState(() {
      _memories = mems;
      _notes = notes;
      _isLoading = false;
    });
  }

  void _lockNow() {
    HapticFeedback.mediumImpact();
    Navigator.pushReplacement(
      context,
      MaterialPageRoute(builder: (_) => const VaultLockScreen()),
    );
  }

  Future<void> _createNewNote() async {
    final titleCtrl = TextEditingController();
    final bodyCtrl = TextEditingController();
    final saved = await showDialog<bool>(
      context: context,
      builder: (ctx) => AlertDialog(
        backgroundColor: UgiTheme.surface,
        title: Text('NEW VAULT NOTE', style: UgiTheme.headingStyle(size: 13)),
        content: Column(
          mainAxisSize: MainAxisSize.min,
          children: [
            TextField(
              controller: titleCtrl,
              decoration: const InputDecoration(hintText: 'Title'),
            ),
            const SizedBox(height: 10),
            TextField(
              controller: bodyCtrl,
              maxLines: 3,
              decoration: const InputDecoration(hintText: 'Content'),
            ),
          ],
        ),
        actions: [
          TextButton(onPressed: () => Navigator.pop(ctx, false), child: const Text('CANCEL')),
          TextButton(onPressed: () => Navigator.pop(ctx, true), child: const Text('SAVE')),
        ],
      ),
    );
    if (saved == true && titleCtrl.text.trim().isNotEmpty) {
      await NotesService().addNote(
        NoteItem(
          title: titleCtrl.text.trim(),
          content: bodyCtrl.text.trim(),
          category: 'Vault',
        ),
      );
      await MemoryVaultService().addMemory(
        MemoryItem(
          title: titleCtrl.text.trim(),
          content: bodyCtrl.text.trim(),
          category: MemoryCategory.fact,
          importance: ImportanceLevel.high,
          isPinned: true,
          tags: const ['vault'],
        ),
      );
      await _loadVault();
    }
  }

  Future<void> _addPhotoOrFile() async {
    final path = await DeviceControlService().captureOrPickImage(fromCamera: false);
    if (path == null || !mounted) return;
    final name = path.split(RegExp(r'[/\\]')).last;
    await MemoryVaultService().addMemory(
      MemoryItem(
        title: 'FILE: $name',
        content: path,
        category: MemoryCategory.project,
        importance: ImportanceLevel.high,
        isPinned: true,
        tags: const ['file', 'vault'],
      ),
    );
    await _loadVault();
  }

  @override
  Widget build(BuildContext context) {
    final sealedCount = _memories.where((m) => m.isPinned).length;
    final fileCount = _memories.where((m) => m.tags.contains('file')).length;
    final slotCount = _memories.length + 1; // +1 for EMPTY SLOT at the end

    return Scaffold(
      backgroundColor: UgiTheme.background,
      appBar: AppBar(
        title: Text('MEMORY VAULT', style: UgiTheme.headingStyle(size: 14)),
        actions: [
          IconButton(
            tooltip: 'Change Pattern',
            icon: const Icon(Icons.grid_on_rounded, color: UgiTheme.cyan, size: 20),
            onPressed: () {
              Navigator.push(
                context,
                MaterialPageRoute(builder: (_) => const VaultLockScreen(isChangeMode: true)),
              );
            },
          ),
          IconButton(
            tooltip: 'Lock Vault',
            icon: const Icon(Icons.lock_outline_rounded, color: UgiTheme.rose, size: 20),
            onPressed: _lockNow,
          ),
        ],
      ),
      body: HudBackground(
        child: SafeArea(
          child: Padding(
            padding: const EdgeInsets.fromLTRB(14, 10, 14, 14),
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.stretch,
              children: [
                // Stats Row
                Row(
                  children: [
                    Expanded(child: _statBox('SEALED', '$sealedCount', UgiTheme.cyan)),
                    const SizedBox(width: 6),
                    Expanded(child: _statBox('NOTES', '${_notes.length}', UgiTheme.emerald)),
                    const SizedBox(width: 6),
                    Expanded(child: _statBox('FILES', '$fileCount', UgiTheme.amber)),
                    const SizedBox(width: 6),
                    Expanded(child: _statBox('STORAGE', 'AES-GCM', UgiTheme.emerald)),
                  ],
                ),

                const SizedBox(height: 12),

                // Action Buttons: NEW NOTE, ADD PHOTO/FILE, LOCK
                Row(
                  children: [
                    Expanded(
                      child: HudButton(
                        label: 'NEW NOTE',
                        icon: Icons.note_add_outlined,
                        onPressed: _createNewNote,
                      ),
                    ),
                    const SizedBox(width: 8),
                    Expanded(
                      child: HudButton(
                        label: 'ADD FILE',
                        icon: Icons.add_photo_alternate_outlined,
                        onPressed: _addPhotoOrFile,
                      ),
                    ),
                    const SizedBox(width: 8),
                    HudButton(
                      label: 'LOCK',
                      icon: Icons.lock_rounded,
                      isAlert: true,
                      filled: true,
                      onPressed: _lockNow,
                    ),
                  ],
                ),

                const SizedBox(height: 14),
                HudHeader(
                  title: 'SEALED ARCHIVE CAROUSEL',
                  code: '${_memories.length} ITEMS • LOCAL DB',
                ),
                const SizedBox(height: 10),

                // Swipeable 3D Card Carousel
                Expanded(
                  child: _isLoading
                      ? const Center(child: CircularProgressIndicator(color: UgiTheme.cyan))
                      : PageView.builder(
                          controller: _pageCtrl,
                          itemCount: slotCount,
                          itemBuilder: (context, index) {
                            final delta = index - _currentPage;
                            final scale = (1.0 - delta.abs() * 0.12).clamp(0.84, 1.0);
                            final rotY = delta.clamp(-1.0, 1.0) * 0.28;

                            final card = index < _memories.length
                                ? _buildMemory3dCard(_memories[index])
                                : _buildEmptySlotCard();

                            return Transform(
                              alignment: Alignment.center,
                              transform: Matrix4.identity()
                                ..setEntry(3, 2, 0.0012)
                                ..rotateY(rotY)
                                ..multiply(Matrix4.diagonal3Values(scale, scale, 1.0)),
                              child: Padding(
                                padding: const EdgeInsets.symmetric(horizontal: 6, vertical: 10),
                                child: card,
                              ),
                            );
                          },
                        ),
                ),
              ],
            ),
          ),
        ),
      ),
    );
  }

  Widget _statBox(String label, String val, Color accent) {
    return HudPanel(
      padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 8),
      borderColor: accent,
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Text(label, style: UgiTheme.monoStyle(size: 8.5, color: UgiTheme.textMuted)),
          const SizedBox(height: 2),
          Text(
            val,
            maxLines: 1,
            overflow: TextOverflow.ellipsis,
            style: UgiTheme.monoStyle(size: 13, weight: FontWeight.w700, color: accent),
          ),
        ],
      ),
    );
  }

  Widget _buildMemory3dCard(MemoryItem mem) {
    final accent = mem.isPinned ? UgiTheme.cyan : UgiTheme.emerald;
    return HudPanel(
      borderColor: accent,
      hasGlow: true,
      padding: const EdgeInsets.all(16),
      child: Stack(
        children: [
          Positioned(
            right: -18,
            bottom: -18,
            child: Container(
              width: 110,
              height: 110,
              decoration: BoxDecoration(
                shape: BoxShape.circle,
                border: Border.all(color: accent.withValues(alpha: 0.22), width: 1.5),
              ),
              child: Center(
                child: Container(
                  width: 68,
                  height: 68,
                  decoration: BoxDecoration(
                    shape: BoxShape.circle,
                    border: Border.all(color: accent.withValues(alpha: 0.35), width: 1.0),
                  ),
                ),
              ),
            ),
          ),
          Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Row(
                mainAxisAlignment: MainAxisAlignment.spaceBetween,
                children: [
                  Container(
                    padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 3),
                    decoration: BoxDecoration(
                      color: accent.withValues(alpha: 0.14),
                      border: Border.all(color: accent.withValues(alpha: 0.5)),
                      borderRadius: BorderRadius.circular(3),
                    ),
                    child: Text(
                      mem.category.label.toUpperCase(),
                      style: UgiTheme.monoStyle(size: 9.5, weight: FontWeight.w700, color: accent),
                    ),
                  ),
                  if (mem.id != null)
                    IconButton(
                      icon: const Icon(Icons.delete_outline, size: 18, color: UgiTheme.rose),
                      onPressed: () async {
                        await MemoryVaultService().deleteMemory(mem.id!);
                        await _loadVault();
                      },
                    ),
                ],
              ),
              const SizedBox(height: 12),
              Text(
                mem.title,
                maxLines: 2,
                overflow: TextOverflow.ellipsis,
                style: UgiTheme.headingStyle(size: 15, color: UgiTheme.textPrimary),
              ),
              const SizedBox(height: 10),
              Expanded(
                child: SingleChildScrollView(
                  child: Text(
                    mem.content,
                    style: UgiTheme.monoStyle(size: 12, color: UgiTheme.textSecondary),
                  ),
                ),
              ),
              const SizedBox(height: 8),
              Text(
                'AES-256-GCM KEYSTORE // ${mem.isPinned ? "SEALED" : "STANDARD"}',
                style: UgiTheme.monoStyle(size: 9.5, color: UgiTheme.textMuted),
              ),
            ],
          ),
        ],
      ),
    );
  }

  Widget _buildEmptySlotCard() {
    return HudPanel(
      borderColor: UgiTheme.textMuted,
      onTap: _createNewNote,
      child: Center(
        child: Column(
          mainAxisAlignment: MainAxisAlignment.center,
          children: [
            Container(
              width: 84,
              height: 84,
              decoration: BoxDecoration(
                shape: BoxShape.circle,
                border: Border.all(color: UgiTheme.cyan.withValues(alpha: 0.45), width: 1.5),
                boxShadow: [BoxShadow(color: UgiTheme.cyan.withValues(alpha: 0.15), blurRadius: 18)],
              ),
              child: const Icon(Icons.add_rounded, size: 36, color: UgiTheme.cyan),
            ),
            const SizedBox(height: 16),
            Text(
              'EMPTY SLOT',
              style: UgiTheme.headingStyle(size: 15, color: UgiTheme.cyan),
            ),
            const SizedBox(height: 6),
            Text(
              'TAP TO SEAL A NEW NOTE OR FILE',
              style: UgiTheme.monoStyle(size: 10.5, color: UgiTheme.textMuted),
            ),
          ],
        ),
      ),
    );
  }
}

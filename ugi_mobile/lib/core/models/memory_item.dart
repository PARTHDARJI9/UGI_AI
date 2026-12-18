import '../constants/ugi_constants.dart';

class MemoryItem {
  final int? id;
  final String title;
  final String content;
  final MemoryCategory category;
  final ImportanceLevel importance;
  final List<String> tags;
  final DateTime createdAt;
  final DateTime updatedAt;
  final bool isPinned;

  MemoryItem({
    this.id,
    required this.title,
    required this.content,
    required this.category,
    this.importance = ImportanceLevel.medium,
    this.tags = const [],
    DateTime? createdAt,
    DateTime? updatedAt,
    this.isPinned = false,
  })  : createdAt = createdAt ?? DateTime.now(),
        updatedAt = updatedAt ?? DateTime.now();

  Map<String, dynamic> toMap() {
    return {
      'id': id,
      'title': title,
      'content': content,
      'category': category.name,
      'importance': importance.name,
      'tags': tags.join(','),
      'created_at': createdAt.toIso8601String(),
      'updated_at': updatedAt.toIso8601String(),
      'is_pinned': isPinned ? 1 : 0,
    };
  }

  factory MemoryItem.fromMap(Map<String, dynamic> map) {
    return MemoryItem(
      id: map['id'] as int?,
      title: map['title'] as String? ?? 'Untitled Fact',
      content: map['content'] as String? ?? '',
      category: MemoryCategory.values.firstWhere(
        (c) => c.name == map['category'],
        orElse: () => MemoryCategory.fact,
      ),
      importance: ImportanceLevel.values.firstWhere(
        (i) => i.name == map['importance'],
        orElse: () => ImportanceLevel.medium,
      ),
      tags: (map['tags'] as String?)?.split(',').where((t) => t.isNotEmpty).toList() ?? [],
      createdAt: DateTime.tryParse(map['created_at'] ?? '') ?? DateTime.now(),
      updatedAt: DateTime.tryParse(map['updated_at'] ?? '') ?? DateTime.now(),
      isPinned: (map['is_pinned'] as int?) == 1,
    );
  }

  MemoryItem copyWith({
    int? id,
    String? title,
    String? content,
    MemoryCategory? category,
    ImportanceLevel? importance,
    List<String>? tags,
    DateTime? updatedAt,
    bool? isPinned,
  }) {
    return MemoryItem(
      id: id ?? this.id,
      title: title ?? this.title,
      content: content ?? this.content,
      category: category ?? this.category,
      importance: importance ?? this.importance,
      tags: tags ?? this.tags,
      createdAt: createdAt,
      updatedAt: updatedAt ?? DateTime.now(),
      isPinned: isPinned ?? this.isPinned,
    );
  }
}

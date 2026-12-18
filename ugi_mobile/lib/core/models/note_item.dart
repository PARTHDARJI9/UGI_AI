class NoteItem {
  final int? id;
  final String title;
  final String content;
  final String? summary;
  final String category;
  final List<String> tags;
  final DateTime createdAt;
  final DateTime updatedAt;
  final bool isVoiceNote;

  NoteItem({
    this.id,
    required this.title,
    required this.content,
    this.summary,
    this.category = 'General',
    this.tags = const [],
    DateTime? createdAt,
    DateTime? updatedAt,
    this.isVoiceNote = false,
  })  : createdAt = createdAt ?? DateTime.now(),
        updatedAt = updatedAt ?? DateTime.now();

  Map<String, dynamic> toMap() {
    return {
      'id': id,
      'title': title,
      'content': content,
      'summary': summary,
      'category': category,
      'tags': tags.join(','),
      'created_at': createdAt.toIso8601String(),
      'updated_at': updatedAt.toIso8601String(),
      'is_voice_note': isVoiceNote ? 1 : 0,
    };
  }

  factory NoteItem.fromMap(Map<String, dynamic> map) {
    return NoteItem(
      id: map['id'] as int?,
      title: map['title'] as String? ?? 'Untitled Note',
      content: map['content'] as String? ?? '',
      summary: map['summary'] as String?,
      category: map['category'] as String? ?? 'General',
      tags: (map['tags'] as String?)?.split(',').where((t) => t.isNotEmpty).toList() ?? [],
      createdAt: DateTime.tryParse(map['created_at'] ?? '') ?? DateTime.now(),
      updatedAt: DateTime.tryParse(map['updated_at'] ?? '') ?? DateTime.now(),
      isVoiceNote: (map['is_voice_note'] as int?) == 1,
    );
  }

  NoteItem copyWith({
    int? id,
    String? title,
    String? content,
    String? summary,
    String? category,
    List<String>? tags,
    DateTime? updatedAt,
    bool? isVoiceNote,
  }) {
    return NoteItem(
      id: id ?? this.id,
      title: title ?? this.title,
      content: content ?? this.content,
      summary: summary ?? this.summary,
      category: category ?? this.category,
      tags: tags ?? this.tags,
      createdAt: createdAt,
      updatedAt: updatedAt ?? DateTime.now(),
      isVoiceNote: isVoiceNote ?? this.isVoiceNote,
    );
  }
}

import 'dart:async';

class KnowledgeDoc {
  final String id;
  final String title;
  final String docType;
  final String snippet;
  final int tokenCount;
  final List<String> tags;
  final DateTime addedAt;

  KnowledgeDoc({
    required this.id,
    required this.title,
    required this.docType,
    required this.snippet,
    required this.tokenCount,
    required this.tags,
    DateTime? addedAt,
  }) : addedAt = addedAt ?? DateTime.now();
}

class KnowledgeService {
  static final KnowledgeService _instance = KnowledgeService._internal();
  factory KnowledgeService() => _instance;
  KnowledgeService._internal();

  final List<KnowledgeDoc> _docs = [];
  List<KnowledgeDoc> get docs => List.unmodifiable(_docs);

  final _docsStreamController = StreamController<List<KnowledgeDoc>>.broadcast();
  Stream<List<KnowledgeDoc>> get docsStream => _docsStreamController.stream;

  void initialize() {
    if (_docs.isEmpty) {
      _docs.addAll([
        KnowledgeDoc(
          id: 'doc_1',
          title: 'UGI System Architectural Manual.pdf',
          docType: 'PDF',
          snippet: 'Comprehensive specification of UGI Neural Voice, ChromaDB RAG embeddings, and PySide6/Flutter communication layers.',
          tokenCount: 4250,
          tags: ['architecture', 'manual', 'core'],
        ),
        KnowledgeDoc(
          id: 'doc_2',
          title: 'ERA OS Feature Inspiration & Synthesis.md',
          docType: 'Markdown',
          snippet: 'Functional blueprints covering 35 neural capabilities adapted for mobile Android environment with zero root requirements.',
          tokenCount: 3100,
          tags: ['era', 'features', 'research'],
        ),
        KnowledgeDoc(
          id: 'doc_3',
          title: 'Multilingual Gujarati-Hindi-English Prompt Index.txt',
          docType: 'Text',
          snippet: 'Structured dialect vocabulary mappings and grammar rules for low-latency voice responses in Gujarati.',
          tokenCount: 1800,
          tags: ['language', 'gujarati', 'prompts'],
        ),
      ]);
      _docsStreamController.add(_docs);
    }
  }

  void addDocument(KnowledgeDoc doc) {
    _docs.insert(0, doc);
    _docsStreamController.add(_docs);
  }

  void removeDocument(String id) {
    _docs.removeWhere((d) => d.id == id);
    _docsStreamController.add(_docs);
  }

  List<KnowledgeDoc> searchKnowledge(String query) {
    if (query.trim().isEmpty) return _docs;
    final q = query.toLowerCase();
    return _docs.where((d) {
      return d.title.toLowerCase().contains(q) ||
          d.snippet.toLowerCase().contains(q) ||
          d.tags.any((t) => t.toLowerCase().contains(q));
    }).toList();
  }

  void dispose() {
    _docsStreamController.close();
  }
}
